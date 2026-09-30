from collections import defaultdict
from functools import cache, partial
from itertools import product
import json
from multiprocessing import set_start_method
from pathlib import Path
import re
import tempfile
from typing import Any, Dict, List, Optional, Tuple

import jax
import jax.numpy as jnp
from jax.random import PRNGKey
import numpy as np
import pandas as pd
from rs3.seq import predict_seq as rs3_predict

from reaction.models import FlaxRateModel, LinearRateModel, SharedFlaxRateModel
from reaction.rx_dataset import RxDataset
from reaction.rx_graph import read_rxfile
from reaction.rx_input import RxInput
from reaction.rx_module import RxModule
from reaction.rx_model import RxModel
from reaction.utils import get_param_sizes, get_param_idxs

from scripts.utils import deterministic_hash, dna_to_rna, revcomp_dna
from scripts.pe.pe_constants import PS20_OFFSET
from scripts.pe.models import EditModel, PegRNAMLP, SynModel
from scripts.pe.pe_inputs import PE_ON_INPUTS, SYN_INPUTS, EDIT_INPUTS, MMR_INPUTS, \
    RuleSet3Score as OldRS3, UneditedEncoding, EditedEncoding, HetBPP
from scripts.pe.pe_utils import split_edit, format_pe_df


# Verbose types
_EMAP_T = List[Dict[str | None, str]]  # Edit mapping type
_RP_T = Tuple[int, int]  # RTT/PBS pair
_RESULT_T = Dict[str, Dict[_RP_T, List[float]]]  # edit -> (rtt, pbs) -> [scores]
# Inputs for PegRNAWorker

@RxInput.decorator
class CachedRS3(RxInput):
    def update(self, df: pd.DataFrame, cache: Dict[str, Any], value: float):
        cache[self.name] = np.full(len(df), value)

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        pass  # Put in the value in using "update" in each worker


_PE_ON_INPUTS = PE_ON_INPUTS.copy()
_PE_ON_INPUTS[PE_ON_INPUTS.index(OldRS3)] = CachedRS3

RATE_INPUTS = {'pe_on': PE_ON_INPUTS,
               'syn': SYN_INPUTS,
               'muts_off': EDIT_INPUTS,
               'rep_u': EDIT_INPUTS,
               'rep_e': EDIT_INPUTS,
               'mmr': MMR_INPUTS}
ALL_INPUTS = PE_ON_INPUTS + SYN_INPUTS + EDIT_INPUTS + MMR_INPUTS
# Misc. constants
ROUND_2 = 256
ROUND_3 = 64


######################
###  RANDOM UTILS  ###
######################
def expand_edit_options(edit_segments: List[List[str]]) -> Tuple[List[str], _EMAP_T]:
    def generate_combos(lst):
        if len(lst) == 0:
            return ['PE']
        elif len(lst) == 1:
            return lst[0]
        else:
            return [x0 + x1 for x0 in lst[0] for x1 in generate_combos(lst[1:])]

    combos = []
    edit_mapping = []
    for seg_opts in edit_segments:
        n = len(seg_opts)
        if n <= 1:
            edit_mapping.append({None: seg_opts[0]})
        elif n <= 26:
            combos.append([chr(i + 65) for i in range(n)])
            edit_mapping.append({chr(i + 65): opt for i, opt in enumerate(seg_opts)})
        else:
            k = 1  # Number of letters in combination code
            while n > 26**k:
                k += 1
            combo = generate_combos([[chr(i + 65) for i in range(26)]] +
                                    [[chr(i + 97) for i in range(26)] for _ in range(k - 1)])
            combo = combo[:n]
            combos.append(combo)
            edit_mapping.append({c: opt for c, opt in zip(combo, seg_opts)})
    edits = generate_combos(combos)
    return edits, edit_mapping


MAP_RE = re.compile('[A-Z][a-z]*')
def decode_edit(edit_mapping: _EMAP_T, edit_name: str) -> str:
    result = ''
    split_name = MAP_RE.findall(edit_name)
    e_i = 0
    for mapping in edit_mapping:
        if None in mapping:
            result = result + mapping[None]
        else:
            result = result + mapping[split_name[e_i]]
            e_i += 1
    return result


def make_spacer(unedited_seq: str, pol3: bool = True) -> str:
    if not pol3:
        return unedited_seq[PS20_OFFSET:PS20_OFFSET + 20]
    if unedited_seq[PS20_OFFSET] == 'G':
        spacer = unedited_seq[PS20_OFFSET:PS20_OFFSET + 20]
    elif unedited_seq[PS20_OFFSET - 1] == 'G':
        spacer = unedited_seq[PS20_OFFSET - 1:PS20_OFFSET + 20]
    else:
        spacer = 'g' + unedited_seq[PS20_OFFSET + 1:PS20_OFFSET + 20]
    return dna_to_rna(spacer)


@cache
def make_rtt(edited_seq: str, length: int) -> str:
    trimmed = edited_seq[PS20_OFFSET + 17:]
    assert len(trimmed) > length, 'edited_seq too short (remember to have the extra post-hom base)'
    return dna_to_rna(revcomp_dna(trimmed[0:length]))


@cache
def make_pbs(edited_seq: str, length: int) -> str:
    trimmed = edited_seq[PS20_OFFSET:PS20_OFFSET + 17]
    return dna_to_rna(revcomp_dna(trimmed[17 - length:]))


def valid_rtt_lens(unedited_seq: str, edited_seq: str, rtt_lens: List[int]) -> List[int]:
    pre_hom, min_edit, post_hom = split_edit({'full_unedited': unedited_seq,
                                              'full_edited': edited_seq})
    min_u, min_e = min_edit.split(':')
    hom0_rtt_len = len(pre_hom) + len(min_e) - (PS20_OFFSET + 17)
    return [x for x in rtt_lens if x >= hom0_rtt_len + 8]


def run_single(run: Dict[str, Any], weight_dirs: List[str], graph_rx: str, batch_size: int) \
        -> Tuple[List[str], _EMAP_T, _RESULT_T]:
    unedited_seq = run.get('unedited')
    edit_segments = run.get('edit_segments')
    edits, edit_mapping = expand_edit_options(edit_segments)
    len_delta = len(decode_edit(edit_mapping, edits[0])) - len(unedited_seq)
    # Constant things
    settings = run.get('settings', {})
    pol3 = settings.get('pol3', True)
    cell_type = settings.get('cell_type', 'HeLa')
    spacer = make_spacer(unedited_seq, pol3=pol3)
    # Calculate RS3 score
    rs3 = rs3_predict([unedited_seq[0:30]], sequence_tracr='Chen2013')
    rx_graph = read_rxfile(Path(graph_rx))
    edited_idx = rx_graph.obs_names.index('edited')
    # Max lengths
    longest_edit = max(edits, key=lambda x: len(decode_edit(edit_mapping, x)))
    max_u_len = len(unedited_seq)
    max_e_len = len(decode_edit(edit_mapping, longest_edit))

    def make_pegrna_dataset(num_rtt: int, num_pbs: int, filter_count: Optional[int] = None) \
            -> Tuple[RxDataset, List[str], List[_RP_T]]:
        nonlocal cell_type, spacer, rs3, pbs_order, rtt_orders, max_u_len, max_e_len

        def pegrna_preprocess(_, df: pd.DataFrame) -> pd.DataFrame:
            df['scaffold_name'] = settings.get('scaffold', 'OG_F+E')
            df['cas9_type'] = settings.get('cas9_type', 'PEmax-Cas9')
            df['cas9_pam'] = settings.get('cas9_pam', 'SpNGG')
            df['rt_name'] = settings.get('rt_name', 'PE2-RT')
            df['motif'] = settings.get('motif', 'tevoPreQ1')
            df['pe_type'] = settings.get('pe_type', 'PE2')
            df['pol3'] = settings.get('pol3', True)
            df['group'] = f'Liu_{cell_type}'  # TODO: make mapping for cell types other than HEK/HeLa
            df = format_pe_df(_, df)
            df['spacer_hash'] = df['spacer'].apply(deterministic_hash)
            df['pegrna_hash'] = df['pegrna'].apply(deterministic_hash)
            df['edit_hash'] = df['min_edit'].apply(deterministic_hash)
            return df

        rows = []
        edits = []
        full_len_combos = []
        for edit, combo_scores in top_results[0:filter_count]:
            edited_seq = decode_edit(edit_mapping, edit)
            if edited_seq == unedited_seq:
                continue
            rtt_lens = rtt_orders[edit][0:num_rtt]
            pbs_lens = pbs_order[0:num_pbs]
            len_combos = list(product(rtt_lens, pbs_lens))
            tested_combos = [rp for rp, _ in combo_scores]
            for combo in tested_combos:
                if combo in len_combos:
                    len_combos.remove(combo)
            rows = rows + [(spacer,
                            make_rtt(edited_seq, r),
                            make_pbs(unedited_seq, p),
                            unedited_seq[:25 + r - len_delta],
                            edited_seq[:25 + r])
                           for r, p in len_combos]
            edits = edits + len(len_combos) * [edit]
            full_len_combos = full_len_combos + len_combos
        df = pd.DataFrame(rows, columns=['spacer', 'rtt', 'pbs', 'full_unedited', 'full_edited'])
        dataset = RxDataset(df=df,
                            rate_plates=rx_graph.plate_names,
                            observables=rx_graph.obs_names,
                            json_path=_OP_TEMP / 'temp.json',
                            preprocess_fn=pegrna_preprocess,
                            rx_inputs=ALL_INPUTS)
        CachedRS3.update(dataset.df, dataset._cache, rs3)
        UneditedEncoding.set_max_len(dataset._cache, max_u_len)
        EditedEncoding.set_max_len(dataset._cache, max_e_len)
        HetBPP.set_max_lens(dataset._cache, max_u_len, max_e_len)
        return dataset, edits, full_len_combos

    def eval_round(num_rtt: int, num_pbs: int, filter_count: Optional[int] = None):
        nonlocal full_results, top_results, apply_fn, model
        # Featurize into dataset
        dataset, ds_edits, len_combos = make_pegrna_dataset(num_rtt, num_pbs, filter_count)
        # Extract relevant parts for forward pass
        full_rate_idxs = get_param_idxs(rx_graph, dataset)
        full_rtt_lens = dataset.df['rtt'].str.len().values
        full_group_idx = dataset.df['group_idx'].to_numpy(dtype=np.uint32)
        times = jnp.full(batch_size, settings.get('time', 4.0))
        # Loop over weight_dirs
        for w_i, weight_dir in enumerate(weight_dirs):
            model.load_full(Path(weight_dir), dataset)
            for i in range(0, len(dataset), batch_size):
                idxs = slice(i, i + batch_size)
                inputs = {k: dataset.get_inputs(RATE_INPUTS[k], idxs) for k in model.models}
                rate_idxs = {k: v[idxs] for k, v in full_rate_idxs.items()}
                rtt_lens = full_rtt_lens[idxs]
                group_idxs = full_group_idx[idxs]
                if i + batch_size > len(dataset):
                    pad_size = i + batch_size - len(dataset)
                    inputs = {k: [jnp.pad(x, [(0, pad_size)] + (len(x.shape) - 1) * [(0, 0)])
                                  for x in v]
                              for k, v in inputs.items()}
                    rate_idxs = {k: jnp.pad(v, (0, pad_size))
                                 for k, v in rate_idxs.items()}
                    rtt_lens = jnp.pad(rtt_lens, (0, pad_size))
                    group_idxs = jnp.pad(group_idxs, (0, pad_size))
                preds, _ = apply_fn(model._rate_vars, {k: model.model_vars
                                                       for k, model in model.models.items()},
                                    inputs, rate_idxs, {}, {'syn': rtt_lens}, group_idxs, times)
                preds = preds[:, edited_idx]
                for edit, pred, len_combo in zip(ds_edits[idxs], preds, len_combos[idxs]):
                    full_results[edit][len_combo].append(pred.item())
        top_results = [(edit, [((0, 0), 0.0)] +
                              [(rp, np.mean(scores)) for rp, scores in results_dict.items()])
                       for edit, results_dict in full_results.items()]
        top_results.sort(key=lambda x: max(x[1], key=lambda y: y[1]), reverse=True)

    # Use first edit to find good RTT/PBS lengths
    pre_hom, min_edit, post_hom = split_edit({'full_unedited': unedited_seq,
                                              'full_edited': decode_edit(edit_mapping, edits[0])})
    min_u, min_e = min_edit.split(':')
    hom0_rtt_len = len(pre_hom) + len(min_e) - (PS20_OFFSET + 17)
    rtt_order = [hom0_rtt_len + hom_len for hom_len in range(8, min(30, len(post_hom)))]
    rtt_orders = {edits[0]: rtt_order}
    # Restrict PBS GC content to range of training set
    for min_pbs in range(5, 10):
        pbs = make_pbs(unedited_seq, min_pbs)
        pbs_gc = pbs.count('C') + pbs.count('G')
        if pbs_gc >= 2:
            break
    for max_pbs in range(16, 12, -1):
        pbs = make_pbs(unedited_seq, max_pbs)
        pbs_gc = pbs.count('C') + pbs.count('G')
        if pbs_gc <= 12:
            break
    pbs_order = list(range(min_pbs, max_pbs))  # noqa

    full_results: _RESULT_T = {edits[0]: defaultdict(list)}
    top_results: List[Tuple[str, List[Tuple[_RP_T, float]]]] = [(edits[0], [])]
    # Initialize model
    dataset, _, _ = make_pegrna_dataset(1, 1)
    weight_dir = weight_dirs[0]
    weight_path = Path(weight_dir)
    with (weight_path / 'metadata.json').open('r') as f:
        metadata = json.load(f)

    hetformer = EditModel(**metadata['edit_hparams'],
                          max_u_len=max_u_len,
                          max_e_len=max_e_len)
    rate_models: Dict[str, FlaxRateModel] = {'pe_on': FlaxRateModel(PegRNAMLP(4, 32), name='pe_on'),
                                             'syn': FlaxRateModel(SynModel(), name='syn'),
                                             'mmr': LinearRateModel(name='mmr'),
                                             'rep_u': SharedFlaxRateModel(hetformer, name='rep_u', out_index=0),
                                             'rep_e': SharedFlaxRateModel(hetformer, name='rep_u', out_index=1),
                                             'muts_off': SharedFlaxRateModel(hetformer, name='rep_u', out_index=2)}
    for k, rate_model in rate_models.items():
        rate_model.init(inputs=dataset.get_inputs(RATE_INPUTS[k], 0), key=PRNGKey(0))
    rx_module = RxModule(rx_graph=rx_graph,
                         param_sizes=get_param_sizes(rx_graph, dataset),
                         init_name='unedited',
                         num_groups=len(dataset.groups))
    model = RxModel(rx_graph=rx_graph,
                    rx_module=rx_module,
                    models=rate_models)
    model.init_rates()
    apply_fn = jax.pmap(partial(model.full_apply, rngs=None, deterministic=True),
                        in_axes=(None, None, 0, 0, 0, 0, 0, 0))

    print('Finding initial PBS/RTT lengths')
    eval_round(len(rtt_order), len(pbs_order))
    result0_dict = {k: np.mean(v) for k, v in full_results[edits[0]].items()}
    result0 = np.full((max(rtt_order) + 1, max(pbs_order) + 1), -1, dtype=np.float32)
    for k, v in result0_dict.items():
        result0[k] = v
    pbs_order = result0.max(axis=0).argsort()[-len(pbs_order):][::-1]
    rtt_order = result0.max(axis=1).argsort()[-len(rtt_order):][::-1]
    rtt_orders = {edits[0]: rtt_order}
    for edit in edits[1:]:
        full_results[edit] = defaultdict(list)
        top_results.append((edit, []))
        rtt_orders[edit] = valid_rtt_lens(unedited_seq, decode_edit(edit_mapping, edit), rtt_order)

    if len(edits) > ROUND_2:
        print(f'Eval {len(edits)} edits x 1 RTT x 1 PBS')
        eval_round(1, 1)
    if len(edits) > ROUND_3:
        print(f'Eval {min(len(edits), ROUND_2)} edits x 5 RTT x 1 PBS')
        eval_round(5, 1, ROUND_2)
    if len(edits) > 1:
        print(f'Eval {min(len(edits), ROUND_3)} edits x 10 RTT x 1 PBS')
        eval_round(10, 1, ROUND_3)

    full_results = {k: dict(v) for k, v in full_results.items()}  # Defaultdict -> dict
    return edits, edit_mapping, full_results


def write_results(out_path: Path, run_dict: Dict[str, Any], edits: List[str], edit_mapping: _EMAP_T,
                  full_results: _RESULT_T):
    # Dump the input for this specific run
    with (out_path / 'input.json').open('w+') as f:
        json.dump(run_dict, f)
    # Write edit data
    unedited_seq = run_dict.get('unedited')
    edit_df = pd.DataFrame({'edit_name': edits,
                            'unedited_seq': unedited_seq})
    edit_df['edited_seq'] = edit_df['edit_name'].apply(partial(decode_edit, edit_mapping))
    edit_df.to_csv(out_path / 'edit_mapping.txt.gz', sep='\t', compression='gzip', index=False)
    # Write final scoring results
    result_rows = []
    spacer = make_spacer(unedited_seq).replace('U', 'T')
    for edit_name, result_dict in full_results.items():
        for (rtt_len, pbs_len), model_outputs in result_dict.items():
            pegrna_name = f'{edit_name}_R{rtt_len}_P{pbs_len}'
            mean_output = np.mean(model_outputs)
            rtt = make_rtt(decode_edit(edit_mapping, edit_name), rtt_len).replace('U', 'T')
            pbs = make_pbs(unedited_seq, pbs_len).replace('U', 'T')
            result_rows.append((pegrna_name, edit_name, rtt_len, pbs_len,
                                spacer, rtt, pbs, mean_output))
    result_df = pd.DataFrame(result_rows, columns=['pegRNA_name', 'edit_name', 'RTT_len', 'PBS_len',
                                                   'spacer', 'RTT', 'PBS', 'OptiPrime_score'])
    result_df.to_csv(out_path / 'full_results.txt.gz', sep='\t', index=False, compression='gzip')
    # Fill in pegRNA components and sort for top hitsmax
    result_df = result_df.sort_values('OptiPrime_score', ascending=False)
    idx1 = (result_df.groupby('edit_name')['OptiPrime_score'].transform('max')
            == result_df['OptiPrime_score'])
    top1_df = result_df[idx1]
    top1_df.to_csv(out_path / 'top1_by_editcombo.txt.gz', sep='\t', index=False, compression='gzip')


def main(args):
    set_start_method('spawn')
    _OP_TEMP.mkdir(parents=True, exist_ok=True)
    with Path(args.run_data).open('r') as f:
        run_data = json.load(f)
    out_parent = Path(args.out_path)
    batch_size = jax.device_count()
    for run in run_data[args.group_index::args.total_groups]:
        run_name = run.get('name', 'UNTITLED')
        print(run_name)
        if (out_path := out_parent / run_name).is_dir():
            continue
        edits, edit_mapping, full_results = run_single(run, args.weight_dirs, args.graph_rx, batch_size)
        out_path.mkdir(parents=True, exist_ok=True)
        write_results(out_path, run, edits, edit_mapping, full_results)
        print('')


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser()
    subparsers = parser.add_subparsers(dest='command', required=False)
    sp = subparsers.add_parser('smoke',
                               help='Exits immediately (useful for building pycache for Docker)')

    rp = subparsers.add_parser('run', help='Run design tasks')
    rp.add_argument('--run_data', type=str, required=True,
                    help='JSON file with run data. Should have entries structured as: \n'
                         '  [{"name": "...",\n'
                         '    "unedited": "...",\n'
                         '    "edit_segments": [["..."]],\n'
                         '    "settings": {"...": "..."} }\n'
                         '  ]')
    rp.add_argument('--graph_rx', type=str, required=True,
                    help='RX file with graph structure')
    rp.add_argument('--weight_dirs', action='extend', nargs='+', type=str, required=True,
                    help='Weight directory(s) to use. Compatible with globbing.')
    rp.add_argument('--out_path', type=str, default='/out',
                    help='Where to create output folders for each run')
    rp.add_argument('--total_groups', '-N', type=int, default=1,
                    help='Total number of groups to split design tasks into')
    rp.add_argument('--group_index', '-i', type=int, default=0,
                    help='The group index of this run. In run list, processes runs '
                         'with index % N == i')
    parser.set_defaults(command='run')
    args = parser.parse_args()
    if args.command == 'smoke':
        import sys
        sys.exit(0)

    with tempfile.TemporaryDirectory(prefix='.OP_TEMP') as tempdir:
        _OP_TEMP = Path(tempdir)
        main(args)
