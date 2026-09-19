from dataclasses import dataclass
import logging
from pathlib import Path
import re
from typing import Dict, List, Tuple

import networkx as nx


_NAME_RE = re.compile(r'[a-zA-Z_]\w*')
_STATE_RE = re.compile(r'([a-zA-Z_]\w*)(\*)?')
_EDGE_RE = re.compile(r'([a-zA-Z_]\w*)(?:\[([\w,]+)])?(?:\{(\d+)})?')


@dataclass
class _State(object):
    name: str
    observed: bool = False

    def __hash__(self):
        return self.name.__hash__()


@dataclass
class _Rate(object):
    name: str
    plates: Tuple[str] = ()
    repeats: int = 1

    def __hash__(self):
        return self.name.__hash__()


class RxGraph(nx.DiGraph):
    def __init__(self):
        super().__init__()
        self.states: Dict[str, _State] = {}
        self.rates: Dict[str, _Rate] = {}
        # Properties we want to cache
        self._state_names = []
        self._rate_names = []
        self._obs_names = []
        self._obs_idxs = []
        self._plate_names = []
        self._properties_synced = True

    def add_state(self, node_for_adding: _State, **attr):
        self.states[node_for_adding.name] = node_for_adding
        super().add_node(node_for_adding, **attr)
        self._properties_synced = False

    def add_rate(self, rate: _Rate):
        self.rates[rate.name] = rate
        self._properties_synced = False

    def add_edge(self, u_name, v_name, **attr):
        assert 'rate_name' in attr
        attr['rate'] = self.rates[attr['rate_name']]
        super().add_edge(self.states[u_name], self.states[v_name], **attr)

    def _sync_properties(self):
        self._state_names = list(self.states.keys())
        self._rate_names = list(self.rates.keys())
        self._obs_names = []
        self._obs_idxs = []
        for i, k in enumerate(self._state_names):
            if self.states[k].observed:
                self._obs_names.append(k)
                self._obs_idxs.append(i)
        self._plate_names = set()
        for k in self._rate_names:
            self._plate_names.update(self.rates[k].plates)
        self._plate_names = list(self._plate_names)
        self._properties_synced = True

    @property
    def state_names(self) -> List[str]:
        if not self._properties_synced:
            self._sync_properties()
        return self._state_names

    @property
    def rate_names(self) -> List[str]:
        if not self._properties_synced:
            self._sync_properties()
        return self._rate_names

    @property
    def obs_names(self) -> List[str]:
        if not self._properties_synced:
            self._sync_properties()
        return self._obs_names

    @property
    def obs_idxs(self) -> List[str]:
        if not self._properties_synced:
            self._sync_properties()
        return self._obs_idxs

    @property
    def plate_names(self) -> List[str]:
        if not self._properties_synced:
            self._sync_properties()
        return self._plate_names

    def dump(self, fname: str):
        logging.info(f'Writing graph to rx file {fname}')
        with open(fname, 'w+') as f:
            for u_name in self.state_names:
                u = self.states[u_name]
                u_obs = '*' if u.observed else ''
                for v in self[u]:
                    v_name = v.name
                    v_obs = '*' if v.observed else ''
                    rate = self.edges[u, v]['rate']
                    plates = ','.join(rate.plates)
                    plates = f'[{plates}]' if plates else ''
                    f.write(f'{u_name}{u_obs} {rate.name}{plates} {v_name}{v_obs}\n')


def read_rxfile(p: Path) -> RxGraph:
    fname = str(p)
    assert p.is_file(), f'{fname} does not exist'
    logging.info(f'Parsing RX file {fname}...')
    states = {}
    rates = {}
    with p.open('r') as f:
        lines = f.readlines()
    lines = [(i, line.strip()) for i, line in enumerate(lines, 1)]
    lines = [(i, line) for i, line in lines if line]
    lines = [(i, [x for x in line.split(' ') if x]) for i, line in lines]
    for i, line in lines:
        assert len(line) == 3, f'Input error on line {i} of {fname} ({i - 1} != 2 spaces found)'
        states[line[0]] = None
        rates[line[1]] = None
        states[line[2]] = None
    logging.info(f'Found {len(states)} states and {len(rates)} rates')
    logging.info(f'Validating RX file {fname} syntax...')
    g = RxGraph()
    # Validate and add states to graph
    _names = set()  # Ensure no conflicts between observed/unobserved
    logging.info(f'States found:')
    for state in states:
        match = _STATE_RE.fullmatch(state)
        assert match, f'Invalid state format: {state}'
        name, observed = match.group(1), bool(match.group(2))
        assert name not in _names, f'Conflicting state: {name} is duplicated (did you forget a *?)'
        _names.add(name)
        states[state] = name
        g.add_state(_State(name, observed))
        logging.info('  ' + state)
    # Validate and add rates to graph
    _names = set()  # Ensure no conflicts between plates/repeats
    logging.info(f'Rates found:')
    for rate in rates:
        match = _EDGE_RE.fullmatch(rate)
        assert match, f'Invalid rate format: {rate}'
        name, plates, repeats = match.group(1), match.group(2), match.group(3)
        plates = plates.split(',') if plates else []
        repeats = int(repeats) if repeats else 1
        for plate in plates:
            assert _NAME_RE.fullmatch(plate), 'Plate names must match Python variable conventions'\
                                              f'({plate} is invalid)'
        plates = tuple(plates)
        assert repeats > 0, f'Must have more than 0 repeats for each edge ({name} failed)'
        assert name not in _names, f'Conflicting rate: {name} is duplicated (plates/repeats match?)'
        _names.add(name)
        rates[rate] = name
        g.add_rate(_Rate(name, plates, repeats))
        logging.info('  ' + rate)
    logging.info(f'Successfully validated {fname}! Assigning edges...')
    for i, line in lines:
        u_name = states[line[0]]
        rate_name = rates[line[1]]
        v_name = states[line[2]]
        logging.info(f'{u_name} --{rate_name}--> {v_name}')
        g.add_edge(u_name, v_name, rate_name=rate_name)
    return g
