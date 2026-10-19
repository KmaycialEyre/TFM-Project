"""Measured-data adaptation through an explicit GPU engine and held-out gates.

The model receives source outcomes and the revealed target shots. Query outcomes
are absent from this API. Gate calibration uses group-disjoint cross-fitting
within those shots; every validation prediction excludes its target group.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib

import numpy as np

from ..adaptation.ot_alignment import OptimalTransportContextSelector
from ..adaptation.soft_domain_prompt import ContinuousSoftPrompt
from ..adaptation.residual_gate import DynamicAttentionGate
from ..adaptation.prior_regularized_attention import regularize_few_shot_predictions


def group_folds(groups, seed=42, max_folds=4):
    """Return train/validation positions with no shared target group."""
    groups = np.asarray(groups)
    unique = np.unique(groups)
    if len(unique) < 2:
        return []
    shuffled = np.random.default_rng(seed).permutation(unique)
    folds = []
    for held_groups in np.array_split(shuffled, min(max_folds, len(unique))):
        validation = np.flatnonzero(np.isin(groups, held_groups))
        training = np.flatnonzero(~np.isin(groups, held_groups))
        folds.append((training, validation))
    return folds


def _fingerprint(*arrays):
    digest = hashlib.sha256()
    for array in arrays:
        array = np.ascontiguousarray(array)
        digest.update(str((array.shape, array.dtype.str)).encode())
        digest.update(array.tobytes())
    return digest.hexdigest()


def calibrate_source_scale(source_y, shot_y):
    """Match the new main-branch method's declared one/two-shot normalization."""
    if not 1 <= len(shot_y) <= 2 or len(source_y) == 0:
        return source_y
    src_mean, src_std = float(np.mean(source_y)), float(np.std(source_y))
    tgt_mean = float(np.mean(shot_y))
    tgt_std = float(np.std(shot_y)) if len(shot_y) > 1 else 0.0
    if src_std > 1e-6 and tgt_std > 1e-6:
        return (source_y - src_mean) / src_std * tgt_std + tgt_mean
    if abs(src_mean) > 1e-6 and (abs(tgt_mean / src_mean) > 10 or abs(tgt_mean / src_mean) < .1):
        return source_y * (tgt_mean / src_mean)
    if not np.isclose(src_mean, tgt_mean, atol=1e-3) and abs(src_mean) > 1e-6:
        return source_y - src_mean + tgt_mean
    return source_y


class RealNextGenPredictor:
    """Adaptation recipes sharing one resident TabPFN engine per GPU worker.

Source budgets are identical for naive concatenation, soft prompting, and gates.
OT recipes select that same number of examples from the complete source pool.
Caches last only for one seed/shot condition and include all context/query data.
"""

    def __init__(self, engine, seed=42, budget=512, max_gate_folds=4):
        self.engine = engine
        self.seed = seed
        self.budget = budget
        self.max_gate_folds = max_gate_folds
        self.gate = DynamicAttentionGate()
        self._predictions = {}
        self._selections = {}

    def _infer(self, X, y, queries):
        key = _fingerprint(X, y, queries)
        if key not in self._predictions:
            prediction, _ = self.engine.predict_context(X, y, queries, seed=self.seed)
            self._predictions[key] = (
                np.asarray(prediction).copy(), self.engine.last_prediction_kind,
            )
        prediction, kind = self._predictions[key]
        return prediction.copy(), kind

    def _core(self, recipe, Xs, ys, Xshot, yshot, Xquery, naive_indices):
        if recipe == 'target':
            prediction, kind = self._infer(Xshot, yshot, Xquery)
            return prediction, {'prediction_kind': kind, 'selected_source_indices': []}

        indices = np.asarray(naive_indices)
        diagnostics = {}
        if recipe in {'ot', 'nextgen'}:
            reference = np.vstack([Xshot, Xquery])
            key = _fingerprint(Xs, reference)
            if key not in self._selections:
                selector = OptimalTransportContextSelector(
                    budget=min(self.budget, len(Xs)), epsilon=.1,
                )
                self._selections[key] = selector.select(Xs, reference)
            selection = self._selections[key]
            indices = selection.indices
            diagnostics['ot_wasserstein_distance'] = selection.wasserstein_distance
            diagnostics['ot_sample_weights_applied_to_model'] = False

        Xsource = Xs[indices]
        ysource = ys[indices]
        if recipe in {'soft', 'nextgen'}:
            frame = ContinuousSoftPrompt(epsilon=.1, tau_w=1.0).fit_transform(
                Xsource, Xshot, Xquery,
            )
            Xsource, Xshot, Xquery = frame.X_source, frame.X_shot, frame.X_query
            diagnostics.update(prompt_scale=frame.prompt_scale,
                               prompt_wasserstein_distance=frame.wasserstein_distance)

        if recipe in {'residual', 'nextgen'}:
            ysource = calibrate_source_scale(ysource, yshot)
        prediction, kind = self._infer(
            np.vstack([Xsource, Xshot]), np.r_[ysource, yshot], Xquery,
        )
        diagnostics.update(prediction_kind=kind, selected_source_indices=indices.tolist())
        return prediction, diagnostics

    def predict(self, name, Xs, ys, Xshot, yshot, Xquery, naive_indices, shot_groups):
        recipes = {'unify_ot': 'ot', 'unify_soft_prompt': 'soft',
                   'unify_residual_gate': 'residual', 'unify_nextgen': 'nextgen'}
        recipe = recipes[name]
        k = len(yshot)
        if len(shot_groups) != k:
            raise ValueError('Every target shot needs a group identifier')
        prediction, diagnostics = self._core(
            recipe, Xs, ys, Xshot, yshot, Xquery, naive_indices,
        )
        diagnostics.update(query_outcomes_used=False, gate_protocol='group_crossfit_v1')
        if recipe in {'ot', 'soft'}:
            return prediction, diagnostics

        if k < self.gate.config.min_k_eval:
            diagnostics.update(gate_status='few_shot_target_anchored_shrinkage',
                               gate_weight=None, validation_folds=[])
            return regularize_few_shot_predictions(
                prediction, ys, k_shots=k, target_y=yshot,
            ), diagnostics

        folds = group_folds(shot_groups, self.seed, self.max_gate_folds)
        if not folds:
            diagnostics.update(gate_status='insufficient_distinct_shot_groups',
                               gate_weight=1.0, validation_folds=[])
            return prediction, diagnostics

        pred_unified_oof = np.empty(k)
        pred_target_oof = np.empty(k)
        fold_records = []
        for train, validation in folds:
            unified, unified_details = self._core(
                recipe, Xs, ys, Xshot[train], yshot[train], Xshot[validation], naive_indices,
            )
            target, target_details = self._core(
                'target', Xs, ys, Xshot[train], yshot[train], Xshot[validation], naive_indices,
            )
            pred_unified_oof[validation] = unified
            pred_target_oof[validation] = target
            fold_records.append({
                'train_shot_positions': train.tolist(),
                'validation_shot_positions': validation.tolist(),
                'unified': unified_details, 'target': target_details,
            })
        decision = self.gate.compute_gate(yshot, pred_unified_oof, pred_target_oof)
        pred_target, target_details = self._core(
            'target', Xs, ys, Xshot, yshot, Xquery, naive_indices,
        )
        diagnostics.update(
            gate_status='held_out_group_calibration', **asdict(decision),
            validation_folds=fold_records,
            shot_groups=np.asarray(shot_groups).tolist(),
            observed_target_y=np.asarray(yshot).tolist(),
            unified_validation_predictions=pred_unified_oof.tolist(),
            target_validation_predictions=pred_target_oof.tolist(),
            target_prediction_kind=target_details['prediction_kind'],
        )
        return self.gate.blend(prediction, pred_target, decision), diagnostics
