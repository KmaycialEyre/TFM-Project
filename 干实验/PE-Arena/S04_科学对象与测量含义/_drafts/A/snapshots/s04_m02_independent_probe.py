#!/usr/bin/env python3
"""S04 M02 independent cache probe, 2026-09-23.

Development vs E1 split:
  DEV_SEED=7  — used only to choose reconstruction formulae
  E1_SEED=20260923 — held-out probability sample, disjoint peg_id / barcode
Never write Feat8 / FASTQ / whole tables into S04.
Counts here are independent observations, NOT accepted baselines.
"""
from __future__ import annotations

import json
import math
import os
from collections import Counter, defaultdict
from datetime import date

import numpy as np
import pandas as pd
from openpyxl import load_workbook

CACHE = "/Users/kmaycial/Downloads/agent/TFM Project/PE arena/可行性审计/原始资料"
OUT = "/Users/kmaycial/Downloads/agent/TFM Project/PE arena/S04_科学对象与测量含义/_drafts/A/snapshots"
DEV_SEED = 7
E1_SEED = 20260923
COMP = str.maketrans("ACGTNacgtn", "TGCANtgcan")


def rc(s: str) -> str:
    return str(s).translate(COMP)[::-1]


def rev(s: str) -> str:
    return str(s)[::-1]


def dump(name: str, obj) -> None:
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)
    print("wrote", name)


def formula_map(pbs: str, rtt: str) -> dict[str, str]:
    pbs, rtt = str(pbs), str(rtt)
    return {
        "PBS+RTT": pbs + rtt,
        "RTT+PBS": rtt + pbs,
        "rev(PBS)+rev(RTT)": rev(pbs) + rev(rtt),
        "rev(RTT)+rev(PBS)": rev(rtt) + rev(pbs),
        "rc(PBS)+rc(RTT)": rc(pbs) + rc(rtt),
        "rc(RTT)+rc(PBS)": rc(rtt) + rc(pbs),
        "rc(PBS+RTT)": rc(pbs + rtt),
        "rc(RTT+PBS)": rc(rtt + pbs),
        "rev(PBS+RTT)": rev(pbs + rtt),
        "rev(RTT+PBS)": rev(rtt + pbs),
    }


def seq_in(needle: str, hay: str) -> bool:
    if not isinstance(needle, str) or not isinstance(hay, str) or not needle or not hay:
        return False
    return needle in hay or needle in rc(hay)


def extra_g_ok(spacer: str) -> bool:
    s = str(spacer)
    if len(s) != 20:
        return False
    return s[0] in "Gg"


def inventory_xlsx(path: str, max_head: int = 3) -> dict:
    wb = load_workbook(path, read_only=True, data_only=True)
    out = {"path": os.path.basename(path), "sheets": []}
    for ws in wb.worksheets:
        rows = ws.iter_rows(values_only=True)
        header = next(rows, None)
        head_rows = []
        for i, row in enumerate(rows):
            if i >= max_head:
                break
            head_rows.append([None if v is None else str(v)[:80] for v in row[:40]])
        n_cols = len(header) if header else 0
        colnames = [str(c) if c is not None else f"col_{i}" for i, c in enumerate(header or [])]
        out["sheets"].append(
            {
                "title": ws.title,
                "n_cols": n_cols,
                "colnames_first40": colnames[:40],
                "colnames_all": colnames,
                "head_rows_truncated": head_rows,
            }
        )
    wb.close()
    return out


def stratified_take(df: pd.DataFrame, key_col: str, n_per: int, seed: int, extra_cols=None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    parts = []
    for key, g in df.groupby(key_col, dropna=False):
        if len(g) == 0:
            continue
        take = min(n_per, len(g))
        idx = rng.choice(g.index.to_numpy(), size=take, replace=False)
        parts.append(g.loc[idx])
    if not parts:
        return df.head(0)
    return pd.concat(parts)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    report: dict = {
        "date": str(date.today()),
        "note": "independent probe; counts are observations not accepted baselines",
        "dev_seed": DEV_SEED,
        "e1_seed": E1_SEED,
    }

    # ---------- TP53 design ----------
    design_cols = [
        "peg_id", "variant_index", "HGVSp", "variant_type", "chr", "start", "end",
        "ref_allele", "mut_allele", "WT_sensor", "CorrectEdit_sensor",
        "PAM_location", "PAM_strand", "PAM", "protospacer", "PBS", "PBS_length",
        "RTT", "RTT_length", "PBS_RTT_5to3", "epegRNA_tevopreQ1_full",
        "distance_to_nick", "homology_overhang", "PEGG_score", "wt_qwc", "edit_qwc",
        "gene",
    ]
    design = pd.read_csv(os.path.join(CACHE, "p53_design.csv"), usecols=design_cols)
    n_design = len(design)
    strand_counts = design["PAM_strand"].value_counts(dropna=False).to_dict()
    vtype_counts = design["variant_type"].value_counts(dropna=False).to_dict()
    wt_len = design["WT_sensor"].astype(str).str.len().value_counts().to_dict()
    edit_len = design["CorrectEdit_sensor"].astype(str).str.len().value_counts().to_dict()
    pbs_rtt_len_ok = int(((design["PBS"].astype(str).str.len() + design["RTT"].astype(str).str.len()) == design["PBS_RTT_5to3"].astype(str).str.len()).sum())
    length_declared_ok = int(
        ((design["PBS"].astype(str).str.len() == design["PBS_length"]) & (design["RTT"].astype(str).str.len() == design["RTT_length"])).sum()
    )
    gene_vals = sorted(design["gene"].dropna().unique().tolist())
    chr_vals = sorted(design["chr"].dropna().astype(str).unique().tolist())

    # DEV subset to choose formula (do NOT use E1 ids)
    design["strand_vtype"] = design["PAM_strand"].astype(str) + "|" + design["variant_type"].astype(str)
    dev = stratified_take(design, "strand_vtype", n_per=3, seed=DEV_SEED)
    formula_hits_dev = defaultdict(lambda: {"plus": 0, "minus": 0, "n_plus": 0, "n_minus": 0})
    for _, row in dev.iterrows():
        target = str(row["PBS_RTT_5to3"])
        fmap = formula_map(row["PBS"], row["RTT"])
        strand = str(row["PAM_strand"])
        key = "plus" if strand == "+" else "minus"
        for fname, seq in fmap.items():
            formula_hits_dev[fname][f"n_{key}"] += 1
            if seq == target:
                formula_hits_dev[fname][key] += 1

    # freeze rule from DEV: plus uses rev(RTT)+rev(PBS); minus uses RTT+PBS
    # (will confirm empirically below; if DEV disagrees, record actual winners)
    def predicted_5to3(strand, pbs, rtt) -> str:
        if str(strand) == "+":
            return rev(str(rtt)) + rev(str(pbs))
        return str(rtt) + str(pbs)

    # full-table identity for the frozen rule — this is arithmetic/string identity,
    # reported as independent observation, not E1 probability estimate.
    plus = design[design["PAM_strand"] == "+"]
    minus = design[design["PAM_strand"] == "-"]
    plus_match = int((plus.apply(lambda r: predicted_5to3("+", r.PBS, r.RTT) == str(r.PBS_RTT_5to3), axis=1)).sum())
    minus_match = int((minus.apply(lambda r: predicted_5to3("-", r.PBS, r.RTT) == str(r.PBS_RTT_5to3), axis=1)).sum())
    naive_rtt_pbs_plus = int((plus["RTT"].astype(str) + plus["PBS"].astype(str) == plus["PBS_RTT_5to3"].astype(str)).sum())
    naive_pbs_rtt_plus = int((plus["PBS"].astype(str) + plus["RTT"].astype(str) == plus["PBS_RTT_5to3"].astype(str)).sum())
    naive_rtt_pbs_minus = int((minus["RTT"].astype(str) + minus["PBS"].astype(str) == minus["PBS_RTT_5to3"].astype(str)).sum())

    in_oligo = int(design.apply(lambda r: seq_in(str(r.PBS_RTT_5to3), str(r.epegRNA_tevopreQ1_full)), axis=1).sum())
    in_edit_sensor = int(design.apply(lambda r: seq_in(str(r.PBS_RTT_5to3), str(r.CorrectEdit_sensor)), axis=1).sum())
    wt_in_oligo = int(design.apply(lambda r: seq_in(str(r.WT_sensor), str(r.epegRNA_tevopreQ1_full)), axis=1).sum())
    edit_in_oligo = int(design.apply(lambda r: seq_in(str(r.CorrectEdit_sensor), str(r.epegRNA_tevopreQ1_full)), axis=1).sum())
    wt_neq_edit = int((design["WT_sensor"].astype(str) != design["CorrectEdit_sensor"].astype(str)).sum())

    # conservative 74 nt: if 60 nt sensor is in oligo (or rc), try ±7 flanks from oligo
    def recover_74(sensor: str, oligo: str) -> str | None:
        sensor, oligo = str(sensor), str(oligo)
        for hay, flipped in ((oligo, False), (rc(oligo), True)):
            i = hay.find(sensor)
            if i < 0:
                continue
            # need 14 extra bases; try center-extend 7/7 if possible, else left/right remaining
            left = i
            right = len(hay) - (i + len(sensor))
            if left + right < 14:
                return None
            take_left = min(left, 7)
            take_right = 14 - take_left
            if take_right > right:
                take_right = right
                take_left = 14 - take_right
            frag = hay[i - take_left : i + len(sensor) + take_right]
            if len(frag) != 74:
                return None
            return frag
        return None

    rec74 = design.apply(lambda r: recover_74(str(r.WT_sensor), str(r.epegRNA_tevopreQ1_full)), axis=1)
    n_rec74 = int(rec74.notna().sum())

    # construct keys: WT+CorrectEdit sensors (PBS/RTT excluded)
    construct_n = int(design.groupby(["WT_sensor", "CorrectEdit_sensor"]).ngroups)
    designs_per_construct = design.groupby(["WT_sensor", "CorrectEdit_sensor"]).size()
    n_multi_design_construct = int((designs_per_construct > 1).sum())

    report["tp53_design"] = {
        "n_rows_observed": n_design,
        "gene_values": gene_vals,
        "chr_values": chr_vals,
        "strand_counts": {str(k): int(v) for k, v in strand_counts.items()},
        "variant_type_counts": {str(k): int(v) for k, v in vtype_counts.items()},
        "WT_sensor_len_counts": {str(k): int(v) for k, v in wt_len.items()},
        "CorrectEdit_sensor_len_counts": {str(k): int(v) for k, v in edit_len.items()},
        "PBS_plus_RTT_len_eq_PBS_RTT_5to3": pbs_rtt_len_ok,
        "declared_PBS_RTT_length_fields_match_strings": length_declared_ok,
        "dev_formula_hits": {k: dict(v) for k, v in formula_hits_dev.items()},
        "frozen_rule": "PAM_strand=='+' -> rev(RTT)+rev(PBS); PAM_strand=='-' -> RTT+PBS",
        "full_table_frozen_rule_plus_match": plus_match,
        "full_table_frozen_rule_plus_n": int(len(plus)),
        "full_table_frozen_rule_minus_match": minus_match,
        "full_table_frozen_rule_minus_n": int(len(minus)),
        "naive_RTT_plus_PBS_plus_strand_match": naive_rtt_pbs_plus,
        "naive_PBS_plus_RTT_plus_strand_match": naive_pbs_rtt_plus,
        "naive_RTT_plus_PBS_minus_strand_match": naive_rtt_pbs_minus,
        "PBS_RTT_5to3_in_epegRNA_or_rc": in_oligo,
        "PBS_RTT_5to3_in_CorrectEdit_sensor_or_rc": in_edit_sensor,
        "WT_sensor_in_epegRNA_or_rc": wt_in_oligo,
        "CorrectEdit_sensor_in_epegRNA_or_rc": edit_in_oligo,
        "WT_sensor_neq_CorrectEdit": wt_neq_edit,
        "heuristic_74nt_from_oligo_containing_60nt_sensor": n_rec74,
        "heuristic_74nt_note": "7+7 flank from oligo/rc; NOT DeepPrime native 74 alignment; failure is not 'unsupported'",
        "n_construct_keys_WT_and_CorrectEdit_sensor": construct_n,
        "n_constructs_with_gt1_design": n_multi_design_construct,
        "PEGG_score_is_not_measurement": True,
        "not_accepted_baseline": True,
    }

    # ---------- D16 identity / zeros / backsub ----------
    d16 = {}
    plasmid = pd.read_csv(os.path.join(CACHE, "p53_plasmid_unfiltered.csv"))
    plasmid_idx = plasmid.set_index("peg_id")
    design_ids = set(design["peg_id"])
    for rep in (1, 2, 3):
        u = pd.read_csv(os.path.join(CACHE, f"p53_D16_R{rep}_unfiltered.csv"))
        b = pd.read_csv(os.path.join(CACHE, f"p53_D16_R{rep}_backsub.csv"))
        align_id = (u["Reads_aligned_all_amplicons"] == u["WT"] + u["correct_edit"] + u["byproduct_all"])
        byprod_id = (u["byproduct_all"] == u["byproduct_INDEL"] + u["byproduct_sub"] + u["byproduct_ambiguous"])
        with np.errstate(divide="ignore", invalid="ignore"):
            raw_from_counts = np.where(
                u["Reads_aligned_all_amplicons"] > 0,
                100.0 * u["correct_edit"] / u["Reads_aligned_all_amplicons"],
                0.0,
            )
        raw_ok = np.isclose(u["corr_perc"], raw_from_counts, rtol=0, atol=1e-8)
        zero_align = u["Reads_aligned_all_amplicons"] == 0
        zero_but_file_zero = zero_align & (u["corr_perc"] == 0) & (u["WT"] == 0)
        merged = b.merge(plasmid[["peg_id", "corr_perc"]].rename(columns={"corr_perc": "plasmid_corr_perc"}), on="peg_id", how="left")
        expected_back = np.maximum(0.0, merged["corr_perc"] - merged["plasmid_corr_perc"])
        back_ok = np.isclose(merged["corr_perc_backsub"], expected_back, rtol=0, atol=1e-8)
        # WT_perc_backsub==100 with aligned 0
        wt100_zero = int(((b["Reads_aligned_all_amplicons"] == 0) & (b["WT_perc_backsub"] == 100)).sum())
        neg_back = int((b["corr_perc_backsub"] < 0).sum())
        in_design = int(u["peg_id"].isin(design_ids).sum())
        d16[f"R{rep}"] = {
            "unfiltered_n": int(len(u)),
            "backsub_n": int(len(b)),
            "unfiltered_in_design_n": in_design,
            "aligned_eq_WT_correct_byproduct_n": int(align_id.sum()),
            "aligned_eq_fail_n": int((~align_id).sum()),
            "byproduct_eq_INDEL_sub_ambiguous_n": int(byprod_id.sum()),
            "corr_perc_from_counts_n": int(raw_ok.sum()),
            "zero_aligned_n": int(zero_align.sum()),
            "zero_aligned_and_file_numeric_zero_n": int(zero_but_file_zero.sum()),
            "depth_ge_100_n": int((u["Reads_aligned_all_amplicons"] >= 100).sum()),
            "backsub_max0_corr_minus_plasmid_n": int(back_ok.sum()),
            "backsub_max0_fail_n": int((~back_ok).sum()),
            "WT_perc_backsub_100_with_zero_aligned_n": wt100_zero,
            "corr_perc_backsub_negative_n": neg_back,
        }
    # join three unfiltered on peg_id for two-rep depth rule (observation only)
    u1 = pd.read_csv(os.path.join(CACHE, "p53_D16_R1_unfiltered.csv"), usecols=["peg_id", "Reads_aligned_all_amplicons"])
    u2 = pd.read_csv(os.path.join(CACHE, "p53_D16_R2_unfiltered.csv"), usecols=["peg_id", "Reads_aligned_all_amplicons"])
    u3 = pd.read_csv(os.path.join(CACHE, "p53_D16_R3_unfiltered.csv"), usecols=["peg_id", "Reads_aligned_all_amplicons"])
    j = u1.merge(u2, on="peg_id", suffixes=("_r1", "_r2")).merge(u3, on="peg_id")
    j = j.rename(columns={"Reads_aligned_all_amplicons": "Reads_aligned_all_amplicons_r3"})
    j = j[j["peg_id"].isin(design_ids)]
    ge100 = np.vstack(
        [
            j["Reads_aligned_all_amplicons_r1"] >= 100,
            j["Reads_aligned_all_amplicons_r2"] >= 100,
            j["Reads_aligned_all_amplicons_r3"] >= 100,
        ]
    )
    any_pos = (
        (j["Reads_aligned_all_amplicons_r1"] > 0)
        | (j["Reads_aligned_all_amplicons_r2"] > 0)
        | (j["Reads_aligned_all_amplicons_r3"] > 0)
    )
    d16["join_on_peg_id_in_design"] = {
        "n": int(len(j)),
        "any_rep_positive_depth": int(any_pos.sum()),
        "at_least_two_reps_ge100": int((ge100.sum(axis=0) >= 2).sum()),
        "all_three_ge100": int((ge100.sum(axis=0) == 3).sum()),
        "note": "sensitivity observation only; not an accepted filter or baseline",
    }
    d16["plasmid_n"] = int(len(plasmid))
    d16["plasmid_zero_aligned_n"] = int((plasmid["Reads_aligned_all_amplicons"] == 0).sum())
    report["tp53_d16"] = d16

    # D3 format only
    d3s = pd.read_csv(os.path.join(CACHE, "p53_D3_A549_sensor.csv"), usecols=["classification"], nrows=80000)
    d3e = pd.read_csv(os.path.join(CACHE, "p53_D3_endogenous.csv"), usecols=["classification"], nrows=80000)
    report["tp53_d3_format_only"] = {
        "sensor_first80k_classification": {str(k): int(v) for k, v in d3s["classification"].value_counts().to_dict().items()},
        "endogenous_first80k_classification": {str(k): int(v) for k, v in d3e["classification"].value_counts().to_dict().items()},
        "requantified": False,
        "note": "format viewed; not a D3 efficiency table",
    }
    se = pd.read_csv(os.path.join(CACHE, "p53_sensor_endogenous.csv"))
    se = se.dropna(how="all")
    report["tp53_sensor_endogenous_summary"] = {
        "n_nonempty_rows": int(len(se)),
        "columns": list(se.columns),
        "mutations": se["Mutation"].dropna().astype(str).tolist(),
        "no_peg_id": True,
    }

    # ---------- MinsePIE ----------
    seqs = pd.read_csv(os.path.join(CACHE, "minsepie_sequences.tsv"), sep="\t")
    res = pd.read_csv(os.path.join(CACHE, "minsepie_results.tsv"), sep="\t")
    scr = pd.read_csv(os.path.join(CACHE, "minsepie_screendata.csv"))
    mean3 = res[["percIns_R1", "percIns_R2", "percIns_R3"]].mean(axis=1)
    diff = (res["percIns"] - mean3).abs()
    not_mean = diff > 1e-8
    report["minsepie"] = {
        "sequences_n": int(len(seqs)),
        "sequences_sets": {str(k): int(v) for k, v in seqs["set"].value_counts().to_dict().items()},
        "results_n": int(len(res)),
        "results_n_percIns_nonnull": int(res["percIns"].notna().sum()),
        "results_targets": sorted(res["target"].dropna().astype(str).unique().tolist()),
        "results_cell_lines": sorted(res["cell_line"].dropna().astype(str).unique().tolist()),
        "results_n_experiments": int(res["experiment"].nunique()),
        "results_n_names": int(res["name"].nunique()),
        "results_n_insertions": int(res["insertion"].nunique()),
        "percIns_ne_arith_mean_R1R2R3": int(not_mean.sum()),
        "percIns_ne_mean_max_abs_diff": float(diff.max()),
        "screendata_n": int(len(scr)),
        "screendata_n_axis_name": int(scr["axis_name"].nunique()) if "axis_name" in scr.columns else None,
        "screendata_n_experiments": int(scr["experiment"].nunique()),
        "screendata_targets": sorted(scr["target"].dropna().astype(str).unique().tolist()),
        "relative_abundance_not_B2": True,
        "not_accepted_baseline": True,
    }
    # scaling check: within experiment, ratio percIns / mean(R) if not 1
    scale_examples = []
    for exp, g in res[not_mean].groupby("experiment"):
        ratio = (g["percIns"] / mean3.loc[g.index]).replace([np.inf, -np.inf], np.nan).dropna()
        if len(ratio) == 0:
            continue
        scale_examples.append(
            {
                "experiment": str(exp),
                "n_ne_mean": int(len(g)),
                "ratio_median": float(ratio.median()),
                "ratio_min": float(ratio.min()),
                "ratio_max": float(ratio.max()),
            }
        )
    report["minsepie"]["experiments_where_percIns_ne_mean"] = scale_examples[:20]

    guides_inv = inventory_xlsx(os.path.join(CACHE, "minsepie_guides.xlsx"), max_head=2)
    report["minsepie_guides_xlsx"] = guides_inv

    # ---------- PRIDICT2 workbooks ----------
    supp_path = os.path.join(CACHE, "pridict2_supplement.xlsx")
    splits_path = os.path.join(CACHE, "pridict2_diverse_splits.xlsx")
    supp_inv = inventory_xlsx(supp_path, max_head=1)
    splits_inv = inventory_xlsx(splits_path, max_head=1)
    report["pridict2_supplement_inventory"] = {
        "sheets": [{"title": s["title"], "n_cols": s["n_cols"], "colnames_all": s["colnames_all"]} for s in supp_inv["sheets"]]
    }
    report["pridict2_splits_inventory"] = {
        "sheets": [{"title": s["title"], "n_cols": s["n_cols"], "colnames_all": s["colnames_all"]} for s in splits_inv["sheets"]]
    }

    sheet2_cols = [
        "Name", "Mutation_Type", "Correction_Type", "Correction_Length", "Editing_Position",
        "PBSlength", "RTTlength", "EditedAllele", "OriginalAllele", "spacer", "PBS", "RTT",
        "barcode", "finaloligo", "wide_initial_target", "wide_mutated_target",
        "HEKaverageedited", "K562averageedited", "K562MLH1dnaverageedited", "AdVaverageedited",
        "protospacermt", "Extension_seq", "wide_initial_train",
    ]
    # some names may be absent
    s2_all_names = report["pridict2_supplement_inventory"]["sheets"]
    s2_names = []
    for sh in s2_all_names:
        if str(sh["title"]) == "2":
            s2_names = sh["colnames_all"]
            break
    use2 = [c for c in sheet2_cols if c in s2_names]
    print("reading supplement sheet 2 cols", use2)
    s2 = pd.read_excel(supp_path, sheet_name="2", usecols=use2)
    complete = s2[
        s2["wide_initial_target"].notna()
        & s2["wide_mutated_target"].notna()
        & (s2["wide_initial_target"].astype(str).str.len() > 0)
        & (s2["wide_mutated_target"].astype(str).str.len() > 0)
    ].copy()
    complete["guide_key"] = complete["spacer"].astype(str) + "|" + complete["PBS"].astype(str) + "|" + complete["RTT"].astype(str)
    window_size = complete.groupby(["wide_initial_target", "wide_mutated_target"]).size()
    n_multi_window = int((window_size > 1).sum())
    name_nwin = complete.groupby("Name")["wide_initial_target"].nunique()
    n_name_multi_window = int((name_nwin > 1).sum())
    spacer_len = complete["spacer"].astype(str).str.len().value_counts().to_dict()
    extra_g = int(complete["spacer"].astype(str).map(extra_g_ok).sum())
    wt_in_oligo_s2 = int(complete.apply(lambda r: seq_in(str(r.wide_initial_target), str(r.finaloligo)), axis=1).sum()) if "finaloligo" in complete.columns else None
    wt_len_s2 = complete["wide_initial_target"].astype(str).str.len().value_counts().to_dict()

    report["pridict2_sheet2"] = {
        "n_rows_observed": int(len(s2)),
        "n_complete_wt_mut_windows": int(len(complete)),
        "n_unique_complete_window_pairs": int(len(window_size)),
        "n_complete_window_pairs_with_gt1_row": n_multi_window,
        "conservative_full_window_multicandidate_groups": n_multi_window,
        "n_unique_Name": int(s2["Name"].nunique()),
        "n_Name_with_gt1_distinct_wide_initial_target": n_name_multi_window,
        "n_unique_barcode": int(s2["barcode"].nunique()) if "barcode" in s2.columns else None,
        "n_unique_guide_key_spacer_PBS_RTT": int(complete["guide_key"].nunique()),
        "spacer_len_counts": {str(k): int(v) for k, v in spacer_len.items()},
        "spacer_len20_and_starts_with_G": extra_g,
        "wide_initial_target_len_counts": {str(k): int(v) for k, v in wt_len_s2.items()},
        "complete_wt_window_in_finaloligo_or_rc": wt_in_oligo_s2,
        "has_wide_initial_train_in_sheet2": "wide_initial_train" in s2.columns,
        "not_accepted_baseline": True,
        "hard_limit_note": "conservative full WT/product window uniqueness is a hard limit candidate, not a missing download",
    }

    # splits vs sheet2 context
    split_names = []
    for sh in report["pridict2_splits_inventory"]["sheets"]:
        split_names = sh["colnames_all"]
        break
    split_use = [c for c in ["barcode", "Name", "spacer", "PBS", "RTT", "wide_initial_target", "wide_mutated_target", "wide_initial_train"] if c in split_names]
    print("reading splits cols", split_use)
    splits = pd.read_excel(splits_path, usecols=split_use)
    report["pridict2_splits"] = {
        "n_rows_observed": int(len(splits)),
        "columns_used": split_use,
        "n_unique_barcode": int(splits["barcode"].nunique()) if "barcode" in splits.columns else None,
    }
    if "barcode" in s2.columns and "barcode" in splits.columns and "wide_initial_target" in splits.columns:
        m = complete.merge(splits[["barcode", "wide_initial_target"]].rename(columns={"wide_initial_target": "wide_initial_target_splits"}), on="barcode", how="inner")
        same_barcode_n = int(len(m))
        same_window = int((m["wide_initial_target"].astype(str) == m["wide_initial_target_splits"].astype(str)).sum())
        report["pridict2_sheet2_vs_splits"] = {
            "inner_join_on_barcode_n": same_barcode_n,
            "wide_initial_target_equal_n": same_window,
            "wide_initial_target_unequal_n": same_barcode_n - same_window,
            "note": "column name collision is a known risk; unequal does not prove labels differ",
        }
        if "spacer" in splits.columns:
            m2 = complete.merge(
                splits[["barcode", "spacer", "PBS", "RTT"]].rename(columns={"spacer": "sp2", "PBS": "pbs2", "RTT": "rtt2"}),
                on="barcode",
                how="inner",
            )
            report["pridict2_sheet2_vs_splits"]["spacer_PBS_RTT_equal_n"] = int(
                ((m2["spacer"].astype(str) == m2["sp2"].astype(str)) & (m2["PBS"].astype(str) == m2["pbs2"].astype(str)) & (m2["RTT"].astype(str) == m2["rtt2"].astype(str))).sum()
            )

    # other supplement sheets: 7, 8, 12, 3-6
    for sheet in ["7", "8", "12", "3", "4", "5", "6", "1", "Overview"]:
        colnames = None
        for sh in report["pridict2_supplement_inventory"]["sheets"]:
            if str(sh["title"]) == sheet:
                colnames = sh["colnames_all"]
                break
        if colnames is None:
            continue
        # read small sample
        dfsh = pd.read_excel(supp_path, sheet_name=sheet, nrows=8)
        rec = {
            "n_cols": len(colnames),
            "colnames": colnames,
            "n_rows_pandas_shape_if_full_loaded": None,
        }
        if sheet in {"7", "8", "12"}:
            full = pd.read_excel(supp_path, sheet_name=sheet)
            rec["n_rows_observed"] = int(len(full))
            rec["sample_row0_truncated"] = {str(k): (None if pd.isna(v) else str(v)[:120]) for k, v in full.iloc[0].to_dict().items()}
            if sheet == "7":
                rec["prediction_like_cols"] = [c for c in full.columns if "pridict" in str(c).lower() or "predict" in str(c).lower()]
                rec["edited_like_cols"] = [c for c in full.columns if "edit" in str(c).lower()]
                rec["n_unique_pegRNA_sequence"] = int(full["pegRNA_sequence"].nunique()) if "pegRNA_sequence" in full.columns else None
                rec["n_unique_original_target"] = int(full["original_target"].nunique()) if "original_target" in full.columns else None
            if sheet == "8":
                rec["editor_counts"] = {str(k): int(v) for k, v in full.iloc[:, 0].value_counts().to_dict().items()} if full.shape[1] else {}
                # try editor column by name
                for c in full.columns:
                    if str(c).lower() in {"editor", "nuclease", "base_editor"}:
                        rec["editor_col"] = str(c)
                        rec["editor_counts"] = {str(k): int(v) for k, v in full[c].value_counts(dropna=False).to_dict().items()}
            if sheet == "12":
                rec["n_unique_barcode"] = int(full["barcode"].nunique()) if "barcode" in full.columns else None
                rec["has_chromosome"] = "chromosome" in full.columns or "chr" in [str(c).lower() for c in full.columns]
                rec["editing_like_cols"] = [str(c) for c in full.columns if "edit" in str(c).lower() or "efficiency" in str(c).lower()]
                rec["chromatin_like_cols"] = [str(c) for c in full.columns if any(x in str(c).lower() for x in ["dnase", "atac", "h3k", "encode", "chromatin"])]
        else:
            rec["sample_row0_truncated"] = {str(k): (None if pd.isna(v) else str(v)[:80]) for k, v in dfsh.iloc[0].to_dict().items()} if len(dfsh) else {}
        report.setdefault("pridict2_other_sheets", {})[sheet] = rec

    # ---------- DeepPrime Feat8 / Small (column sample, not whole table copy) ----------
    dp_cols = [
        "No.", "WT74_On", "Edited74_On", "PBSlen", "RTlen", "RT-PBSlen", "Edit_pos", "Edit_len",
        "RHA_len", "type_sub", "type_ins", "type_del", "Measured_PE_efficiency", "Fold",
        "DeepSpCas9_score", "RT-PBS_right4",
    ]
    feat = pd.read_csv(os.path.join(CACHE, "dp_DeepPrime_dataset_final_Feat8.csv"), usecols=dp_cols)
    small_293 = pd.read_csv(os.path.join(CACHE, "dp_DP_variant_293T_PE2_Conv_220428.csv"), usecols=dp_cols)
    small_a549 = pd.read_csv(os.path.join(CACHE, "dp_DP_variant_A549_PE2max_Opti_221114.csv"), usecols=dp_cols)

    def dp_summary(df: pd.DataFrame, label: str) -> dict:
        type_sum = df["type_sub"] + df["type_ins"] + df["type_del"]
        return {
            "label": label,
            "n_rows_observed": int(len(df)),
            "WT74_len_counts": {str(k): int(v) for k, v in df["WT74_On"].astype(str).str.len().value_counts().to_dict().items()},
            "PBSlen_plus_RTlen_eq_RTPBSlen_n": int((df["PBSlen"] + df["RTlen"] == df["RT-PBSlen"]).sum()),
            "type_flags_sum_eq_1_n": int((type_sum == 1).sum()),
            "type_flags_sum_ne_1_n": int((type_sum != 1).sum()),
            "Measured_PE_efficiency_null_n": int(df["Measured_PE_efficiency"].isna().sum()),
            "Measured_PE_efficiency_eq0_n": int((df["Measured_PE_efficiency"] == 0).sum()),
            "Fold_counts": {str(k): int(v) for k, v in df["Fold"].value_counts(dropna=False).to_dict().items()},
            "n_unique_WT74": int(df["WT74_On"].nunique()),
            "n_unique_No": int(df["No."].nunique()),
            "duplicate_No_n": int(len(df) - df["No."].nunique()),
            "not_accepted_baseline": True,
        }

    report["deepprime"] = {
        "clinvar_feat8": dp_summary(feat, "Feat8"),
        "small_293T": dp_summary(small_293, "Small_293T_PE2_Conv"),
        "small_A549": dp_summary(small_a549, "Small_A549_PE2max_Opti"),
        "note": "Measured_PE_efficiency is a published processed endpoint; no raw class counts in these tables. Small is same study, not a new source_family. ClinVar cannot be PRIDICT2 new supervision / joint unseen.",
    }

    # Small Test overlap observation (identity only)
    def test_non_test_seq_overlap(df):
        keys = ["WT74_On", "Edited74_On", "PBSlen", "RTlen", "Edit_pos", "Edit_len", "type_sub", "type_ins", "type_del", "RHA_len"]
        te = df[df["Fold"].astype(str) == "Test"]
        nte = df[df["Fold"].astype(str) != "Test"]
        te_keys = set(map(tuple, te[keys].astype(str).itertuples(index=False, name=None)))
        nte_keys = set(map(tuple, nte[keys].astype(str).itertuples(index=False, name=None)))
        return {
            "n_test": int(len(te)),
            "n_nontest": int(len(nte)),
            "n_test_keys_also_in_nontest": int(len(te_keys & nte_keys)),
        }

    report["deepprime"]["small_293T_test_key_overlap"] = test_non_test_seq_overlap(small_293)
    report["deepprime"]["small_A549_test_key_overlap"] = test_non_test_seq_overlap(small_a549)
    report["deepprime"]["feat8_test_key_overlap"] = test_non_test_seq_overlap(feat)

    # ---------- E1 samples (held-out, disjoint from DEV) ----------
    dev_ids = set(dev["peg_id"])
    remain = design[~design["peg_id"].isin(dev_ids)].copy()
    e1_prob = stratified_take(remain, "strand_vtype", n_per=2, seed=E1_SEED)
    e1_rows = []
    for _, r in e1_prob.iterrows():
        pred = predicted_5to3(r.PAM_strand, r.PBS, r.RTT)
        e1_rows.append(
            {
                "set": "probability",
                "family": "TP53",
                "peg_id": r.peg_id,
                "PAM_strand": r.PAM_strand,
                "variant_type": r.variant_type,
                "HGVSp": r.HGVSp,
                "PBS": r.PBS,
                "RTT": r.RTT,
                "PBS_RTT_5to3": r.PBS_RTT_5to3,
                "predicted_PBS_RTT_5to3": pred,
                "formula_match": pred == str(r.PBS_RTT_5to3),
                "PBS_RTT_in_oligo": seq_in(str(r.PBS_RTT_5to3), str(r.epegRNA_tevopreQ1_full)),
                "WT_sensor": r.WT_sensor,
                "CorrectEdit_sensor": r.CorrectEdit_sensor,
                "WT_neq_edit": str(r.WT_sensor) != str(r.CorrectEdit_sensor),
                "evidence_used": "p53_design.csv row; independent of audit sentence",
            }
        )

    # stress: plus/minus indel, zero-depth, WT==edit if any, Name multi-window
    stress = []
    # TP53 indel plus and minus
    for strand in ["+", "-"]:
        g = remain[(remain["PAM_strand"] == strand) & (remain["variant_type"] != "SNV")]
        if len(g):
            r = g.iloc[0]
            pred = predicted_5to3(r.PAM_strand, r.PBS, r.RTT)
            stress.append(
                {
                    "set": "stress",
                    "family": "TP53",
                    "tag": f"nonSNV_strand_{strand}",
                    "peg_id": r.peg_id,
                    "variant_type": r.variant_type,
                    "formula_match": pred == str(r.PBS_RTT_5to3),
                    "PBS_RTT_5to3": r.PBS_RTT_5to3,
                    "predicted": pred,
                }
            )
    u1f = pd.read_csv(os.path.join(CACHE, "p53_D16_R1_unfiltered.csv"))
    b1 = pd.read_csv(os.path.join(CACHE, "p53_D16_R1_backsub.csv"))
    zero_row = u1f[u1f["Reads_aligned_all_amplicons"] == 0].iloc[0]
    zback = b1[b1["peg_id"] == zero_row.peg_id].iloc[0]
    stress.append(
        {
            "set": "stress",
            "family": "TP53",
            "tag": "zero_aligned_not_measured_zero",
            "peg_id": zero_row.peg_id,
            "Reads_aligned_all_amplicons": int(zero_row.Reads_aligned_all_amplicons),
            "corr_perc": float(zero_row.corr_perc),
            "WT_perc_backsub": float(zback.WT_perc_backsub),
            "corr_perc_backsub": float(zback.corr_perc_backsub),
            "interpretation": "file numeric 0 / WT_perc_backsub=100 is undefined measurement, not assayed zero edit",
        }
    )
    pos_row = u1f[u1f["Reads_aligned_all_amplicons"] >= 100].iloc[2]
    stress.append(
        {
            "set": "stress",
            "family": "TP53",
            "tag": "positive_depth_identity",
            "peg_id": pos_row.peg_id,
            "aligned": int(pos_row.Reads_aligned_all_amplicons),
            "WT": int(pos_row.WT),
            "correct": int(pos_row.correct_edit),
            "byproduct": int(pos_row.byproduct_all),
            "sum_ok": int(pos_row.Reads_aligned_all_amplicons) == int(pos_row.WT + pos_row.correct_edit + pos_row.byproduct_all),
        }
    )

    if n_name_multi_window > 0:
        names = name_nwin[name_nwin > 1].index.tolist()
        nm = names[0]
        sub = complete[complete["Name"] == nm][["Name", "barcode", "spacer", "PBS", "RTT", "wide_initial_target", "wide_mutated_target"]].head(4)
        stress.append(
            {
                "set": "stress",
                "family": "PRIDICT2",
                "tag": "same_Name_distinct_windows",
                "Name": str(nm),
                "n_distinct_wide_initial_target_for_this_Name": int(name_nwin.loc[nm]),
                "rows": sub.to_dict(orient="records"),
            }
        )
    # extra G
    g_row = complete.iloc[0]
    stress.append(
        {
            "set": "stress",
            "family": "PRIDICT2",
            "tag": "spacer_20_extra_G",
            "Name": str(g_row.Name),
            "spacer": str(g_row.spacer),
            "spacer_len": len(str(g_row.spacer)),
            "starts_with_G": extra_g_ok(g_row.spacer),
            "literal_len_19_would_reject": len(str(g_row.spacer)) != 19,
        }
    )
    # MinsePIE percIns != mean
    if not_mean.any():
        idx = res[not_mean].index[0]
        r = res.loc[idx]
        stress.append(
            {
                "set": "stress",
                "family": "MinsePIE",
                "tag": "percIns_ne_replicate_mean",
                "name": r["name"],
                "experiment": r["experiment"],
                "percIns_R1": float(r.percIns_R1) if pd.notna(r.percIns_R1) else None,
                "percIns_R2": float(r.percIns_R2) if pd.notna(r.percIns_R2) else None,
                "percIns_R3": float(r.percIns_R3) if pd.notna(r.percIns_R3) else None,
                "percIns": float(r.percIns),
                "arith_mean": float(mean3.loc[idx]),
            }
        )
    # DeepPrime type conflict if any else a deletion example
    conflict = feat[(feat["type_sub"] + feat["type_ins"] + feat["type_del"]) != 1]
    if len(conflict):
        r = conflict.iloc[0]
        stress.append(
            {
                "set": "stress",
                "family": "DeepPrime",
                "tag": "type_flags_not_onehot",
                "No": int(r["No."]),
                "type_sub": int(r.type_sub),
                "type_ins": int(r.type_ins),
                "type_del": int(r.type_del),
            }
        )
    else:
        r = feat[feat["type_del"] == 1].iloc[0]
        stress.append(
            {
                "set": "stress",
                "family": "DeepPrime",
                "tag": "deletion_masked_edited74",
                "No": int(r["No."]),
                "WT74_On": str(r.WT74_On),
                "Edited74_On": str(r.Edited74_On),
                "Edit_pos": int(r.Edit_pos),
                "Edit_len": int(r.Edit_len),
                "Fold": str(r.Fold),
                "Measured_PE_efficiency": float(r.Measured_PE_efficiency),
            }
        )

    # probability samples for other families (held-out barcodes / names)
    rng = np.random.default_rng(E1_SEED)
    if "barcode" in complete.columns:
        bar_idx = rng.choice(complete.index.to_numpy(), size=min(8, len(complete)), replace=False)
        for i in bar_idx:
            r = complete.loc[i]
            e1_rows.append(
                {
                    "set": "probability",
                    "family": "PRIDICT2",
                    "barcode": str(r.barcode),
                    "Name": str(r.Name),
                    "Mutation_Type": str(r.Mutation_Type) if "Mutation_Type" in r else None,
                    "spacer_len": len(str(r.spacer)),
                    "starts_with_G": extra_g_ok(r.spacer),
                    "PBSlength_field_eq_len": int(r.PBSlength) == len(str(r.PBS)) if "PBSlength" in r else None,
                    "RTTlength_field_eq_len": int(r.RTTlength) == len(str(r.RTT)) if "RTTlength" in r else None,
                    "wt_window_len": len(str(r.wide_initial_target)),
                    "wt_in_finaloligo": seq_in(str(r.wide_initial_target), str(r.finaloligo)) if "finaloligo" in r else None,
                    "HEKaverageedited": None if pd.isna(r.HEKaverageedited) else float(r.HEKaverageedited),
                }
            )
    m_idx = rng.choice(res.index.to_numpy(), size=min(6, len(res)), replace=False)
    for i in m_idx:
        r = res.loc[i]
        e1_rows.append(
            {
                "set": "probability",
                "family": "MinsePIE",
                "name": r["name"],
                "target": r["target"],
                "cell_line": r["cell_line"],
                "experiment": r["experiment"],
                "percIns": float(r.percIns) if pd.notna(r.percIns) else None,
                "mean_R": float(mean3.loc[i]),
                "equals_mean": bool(abs(float(r.percIns) - float(mean3.loc[i])) <= 1e-8) if pd.notna(r.percIns) else None,
            }
        )
    f_idx = rng.choice(feat.index.to_numpy(), size=6, replace=False)
    for i in f_idx:
        r = feat.loc[i]
        e1_rows.append(
            {
                "set": "probability",
                "family": "DeepPrime",
                "No": int(r["No."]),
                "WT74_len": len(str(r.WT74_On)),
                "PBSlen_plus_RTlen": int(r.PBSlen + r.RTlen),
                "RT-PBSlen": int(r["RT-PBSlen"]),
                "len_identity": int(r.PBSlen + r.RTlen) == int(r["RT-PBSlen"]),
                "type_sub": int(r.type_sub),
                "type_ins": int(r.type_ins),
                "type_del": int(r.type_del),
                "Fold": str(r.Fold),
                "Measured_PE_efficiency": float(r.Measured_PE_efficiency),
            }
        )

    report["e1"] = {
        "probability_n": int(sum(1 for x in e1_rows if x["set"] == "probability")),
        "probability_by_family": dict(Counter(x["family"] for x in e1_rows if x["set"] == "probability")),
        "stress_n": int(len(stress)),
        "dev_n_tp53": int(len(dev)),
        "dev_peg_ids": sorted(dev["peg_id"].astype(str).tolist()),
        "e1_probability_tp53_peg_ids": [x["peg_id"] for x in e1_rows if x.get("family") == "TP53"],
        "disjoint_dev_e1": set(x["peg_id"] for x in e1_rows if x.get("family") == "TP53").isdisjoint(dev_ids),
        "do_not_merge_into_overall_accuracy": True,
        "same_script_note": "this script enumerates fields; pass/fail is recorded as string identity / arithmetic. Human E1 report must not treat this as the sole adjudicator for ambiguous cases.",
    }

    dump("independent_probe_2026-09-23.json", report)
    dump("e1_probability_rows_2026-09-23.json", e1_rows)
    dump("e1_stress_rows_2026-09-23.json", stress)
    dump("dev_tp53_rows_2026-09-23.json", dev[["peg_id", "PAM_strand", "variant_type", "PBS", "RTT", "PBS_RTT_5to3"]].to_dict(orient="records"))
    print("done")


if __name__ == "__main__":
    main()
