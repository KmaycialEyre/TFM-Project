from typing import Callable, Dict

from jax import jit
from jax.lax import select
import jax.numpy as jnp
from jax.scipy.linalg import expm
from flax.core.frozen_dict import FrozenDict
import flax.linen as nn

from .rx_graph import RxGraph


def _make_repeat_filler(a_idx: int, b_idx: int, offset: int, repeat_n: int):
    def fill_repeats(g: jnp.ndarray, r: float, k: int):
        k = jnp.minimum(k, repeat_n)
        g = g.at[a_idx, b_idx ].set(select(k == 1, r, 0.))
        g = g.at[a_idx, offset].set(select(k > 1, r, 0.))
        for i in range(0, repeat_n - 2):
            i_idx = offset + i
            g = g.at[i_idx, b_idx    ].set(select(i + 2 == k, r, 0.))
            g = g.at[i_idx, i_idx + 1].set(select(i + 2 < k, r, 0.))
        last_idx = offset + repeat_n - 2
        g = g.at[last_idx, b_idx].set(select(k == repeat_n, r, 0.))
        return g
    return fill_repeats

def _make_gmatrix_factory(graph: RxGraph) -> Callable:
    n_states = len(graph.states)
    edges = []
    repeated = []
    for i, u_name in enumerate(graph.state_names):
        u = graph.states[u_name]
        for v in graph[u]:
            j = graph.state_names.index(v.name)
            rate = graph.edges[u, v]['rate']
            if rate.repeats == 1:
                edges.append((rate.name, i, j))
            else:
                repeated.append((rate.name, _make_repeat_filler(a_idx=i, b_idx=j, offset=n_states,
                                                                repeat_n=rate.repeats)))
                n_states += rate.repeats - 1

    def gmatrix(rates: Dict[str, float], repeat_lens: Dict[str, int]) -> jnp.ndarray:
        g = jnp.zeros((n_states, n_states))
        for rate_name, idx_u, idx_v in edges:
            g = g.at[idx_u, idx_v].set(rates[rate_name])
        for rate_name, repeat_filler in repeated:
            g = repeat_filler(g=g, r=rates[rate_name], k=repeat_lens[rate_name])
        for idx in range(n_states):
            g = g.at[idx, idx].set(-g[idx, :].sum())
        return g

    return jit(gmatrix)


# noinspection PyAttributeOutsideInit
class RxModule(nn.Module):
    rx_graph: RxGraph
    param_sizes: Dict[str, int]
    init_name: str
    num_groups: int = 1

    def setup(self):
        self.generator = _make_gmatrix_factory(self.rx_graph)
        self.log_rates = {k: self.param(k, lambda _, x: jnp.zeros(x), v)
                          for k, v in self.param_sizes.items()}
        self.group_factors = {k: self.param(f'{k}_factor', lambda _: jnp.zeros(self.num_groups))
                              for k in self.rx_graph.rate_names}
        self.init_idx = self.rx_graph.state_names.index(self.init_name)
        self.obs_idxs = jnp.array(self.rx_graph.obs_idxs)
        self.init_obs_idx = self.rx_graph.obs_names.index(self.init_name)

    def __call__(self, rate_idxs: Dict[str, int], frozen_rates: Dict[str, float],
                 repeat_lens: Dict[str, int] = None, group_idx: int = 0, time: float = 1.0) \
            -> jnp.ndarray:
        rates = FrozenDict({k: v[rate_idxs[k]] for k, v in self.log_rates.items()})
        rates = rates.copy(frozen_rates)
        rates = FrozenDict({k: jnp.exp(v + self.group_factors[k][group_idx])
                            for k, v in rates.items()})
        repeat_lens = FrozenDict(repeat_lens) if repeat_lens is not None else FrozenDict({})
        g = self.generator(rates, repeat_lens)
        self.sow('intermediates', 'g', g)
        p = expm(time * g, max_squarings=64)[self.init_idx, :]
        p = p / p.sum()
        obs_preds = jnp.take(p, self.obs_idxs)
        obs_preds = obs_preds / obs_preds.sum()
        return obs_preds
