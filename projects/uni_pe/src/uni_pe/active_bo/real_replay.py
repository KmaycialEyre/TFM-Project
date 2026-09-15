"""Measured candidate replay with target labels available only through revelation."""
from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr
from sklearn.preprocessing import StandardScaler

from .acquisition import mechanism_conditioned_acquisition

STRATEGIES = ['cheap_greedy', 'standard_ucb', 'random', 'uni_pe_mechanism', 'target_only_ucb']


def select_next(X, cheap, observed_indices, observed_values, strategy, batch_size,
                rng, engine, model_seed):
    """This policy deliberately has no argument for unobserved target outcomes."""
    from unify_tfm.inference.tabpfn import with_domain
    X = np.asarray(X, dtype=np.float32)
    cheap = np.asarray(cheap, dtype=np.float32)
    observed = np.asarray(observed_indices, dtype=int)
    values = np.asarray(observed_values, dtype=np.float32)
    if len(observed) != len(values) or len(set(observed)) != len(observed):
        raise ValueError('Observed indices and values must be unique and aligned')
    if not len(observed) or not np.isfinite(values).all():
        raise ValueError('At least one finite observation is required')
    if strategy not in STRATEGIES:
        raise ValueError(strategy)
    candidates = np.setdiff1d(np.arange(len(X)), observed)
    if not len(candidates):
        return [], {'n_candidates': 0}
    rho = 0.0
    conflict = 0.0
    if len(observed) >= 4 and np.std(cheap[observed]) > 0 and np.std(values) > 0:
        rho = float(spearmanr(cheap[observed], values).statistic)
        conflict = float(np.clip((1 - rho) / 2, 0, 1))
    mean, width = None, None
    if strategy == 'cheap_greedy':
        scores = cheap[candidates]
    elif strategy == 'random':
        scores = rng.random(len(candidates))
    else:
        if strategy == 'target_only_ucb':
            mean, width = engine.predict_context(X[observed], values, X[candidates], seed=model_seed)
        else:
            context = np.vstack([with_domain(X, False), with_domain(X[observed], True)])
            mean, width = engine.predict_context(context, np.r_[cheap, values],
                                                 with_domain(X[candidates], True), seed=model_seed)
        if strategy in {'standard_ucb', 'target_only_ucb'}:
            scores = mean + 2 * width
        else:
            scaled = StandardScaler().fit_transform(X)
            distances = np.linalg.norm(scaled[candidates, None] - scaled[observed][None], axis=2).min(axis=1)
            diversity = distances / (distances.max() + 1e-8)
            champion = int(np.argmax(cheap))
            position = np.flatnonzero(observed == champion)
            if not len(position):
                raise ValueError('Shared initial batch must include the cheap champion')
            champion_value = values[position[0]]
            source_scores = cheap[candidates]
            probabilities = source_scores / source_scores.sum() if source_scores.sum() > 0 else np.full(len(candidates), 1 / len(candidates))
            scores = mechanism_conditioned_acquisition(
                mu=mean.copy(), sigma=width, diversity_bonus=diversity,
                cheap_prior_probs=probabilities, surrogate_gap=mean - champion_value,
                is_cheap_champion=candidates == champion,
                cheap_champion_observed_count=int(len(position)), p_trap=conflict,
                current_rho=rho,
            )
    if not np.isfinite(scores).all():
        raise FloatingPointError('Non-finite acquisition scores')
    chosen_relative = np.lexsort((candidates, -scores))[:batch_size]
    chosen = candidates[chosen_relative].tolist()
    audit = {'n_candidates': len(candidates), 'observed_rank_correlation': rho,
             'observed_conflict_weight': conflict,
             'selected_acquisition_scores': np.asarray(scores)[chosen_relative].tolist(),
             'context_source_rows': len(X) if strategy in {'standard_ucb', 'uni_pe_mechanism'} else 0,
             'context_target_rows': len(observed) if mean is not None else 0}
    if mean is not None:
        audit['prediction_backend'] = getattr(engine, 'last_prediction_kind', 'unspecified')
        audit['selected_prediction_percent'] = mean[chosen_relative].tolist()
        audit['selected_interval_half_width_percent'] = width[chosen_relative].tolist()
    return chosen, audit


def run_replay(X, cheap, target, candidate_ids, strategy, batch_size, rounds, seed, engine):
    """Reveal an entire selected batch before updating the next round's model."""
    target = np.asarray(target, dtype=float)
    if len(X) != len(target) or len(cheap) != len(target) or len(candidate_ids) != len(target):
        raise ValueError('Candidate arrays are not aligned')
    if len(set(candidate_ids)) != len(candidate_ids) or not np.isfinite(target).all():
        raise ValueError('Unique candidate IDs and finite measured outcomes required')
    rng = np.random.default_rng(seed)
    observed, values, history = [], [], []
    for round_idx in range(rounds):
        if len(observed) == len(X):
            break
        if round_idx == 0:
            chosen = np.lexsort((np.arange(len(cheap)), -cheap))[:batch_size].tolist()
            audit = {'initial_policy': 'same source-top-k batch for every strategy'}
        else:
            chosen, audit = select_next(X, cheap, observed, values, strategy,
                                       batch_size, rng, engine, seed)
        if len(chosen) != len(set(chosen)) or set(chosen) & set(observed):
            raise RuntimeError('Candidate selected twice')
        history.append({'round': round_idx, 'observed_before_indices': observed.copy(),
                        'observed_before_values': values.copy(), 'selected_indices': chosen,
                        'selected_ids': [candidate_ids[i] for i in chosen], **audit})
        # Only the simulator reads these measurements after policy selection.
        revealed = target[chosen].tolist()
        observed.extend(chosen)
        values.extend(revealed)
        history[-1].update({'revealed_percent': revealed, 'best_efficiency_percent': max(values),
                            'n_observed': len(observed)})
    optimum = float(target.max())
    threshold = float(np.quantile(target, .9))
    champion_value = float(target[int(np.argmax(cheap))])
    escape = next((h['round'] for h in history if h['best_efficiency_percent'] > champion_value + 1), None)
    if len(observed) != min(len(X), batch_size * rounds):
        raise RuntimeError('Incomplete replay budget')
    return {'final_best': max(values), 'max_possible': optimum, 'regret': optimum - max(values),
            'escape_round': escape, 'success_top10': bool(max(values) >= threshold),
            'n_observed': len(observed), 'evaluation_only_threshold': threshold,
            'trajectories': history}
