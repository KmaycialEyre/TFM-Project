#!/usr/bin/env python3
"""S09 Agent A: materialize data-scope candidate packages (scope=data).

Read-only sources under 可行性审计/原始资料/. Write only under
S09_.../_drafts/A/. Do not copy Feat8 / FASTQ / xlsx / weights.
Do not fit bridges, run models, run DataSAIL, download SRA, or git commit.

FORMAL LINEAGE COPY (Agent C). Do not execute from the S09 formal tree:
this script is hardcoded to write under _drafts/A/. Formal packages were
copied with cp, not rebuilt.
"""
from __future__ import annotations
raise SystemExit(
    "REFUSE: lineage copy of Agent A's builder. "
    "It writes under _drafts/A/. Formal packages were copied with cp; do not rebuild."
)

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

PE_ARENA = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena")
SRC = PE_ARENA / "可行性审计" / "原始资料"
DRAFT = PE_ARENA / "S09_基准包构建与数据侧验收" / "_drafts" / "A"
S04_SNAP = PE_ARENA / "S04_科学对象与测量含义" / "_drafts" / "A" / "snapshots"

PY = Path("/Users/kmaycial/Downloads/agent/TFM Project/.venv/bin/python")
PROTOCOL_ID = "PROT.S08.draft"
PANEL_ID = "unassigned"
VERSION = "v0"
DATE = "2026-09-29"
FEAT8_SHA_REQUIRED = "7d530875fc8242579e15f00f2658f06e7b759fb05d8fa73f45a3aa67d6b16263"
FEAT8_BYTES_REQUIRED = 100178352

FORBIDDEN_INPUT_TOKENS = (
    "corr_perc",
    "efficiency",
    "measured_pe",
    "percins",
    "reads_aligned",
    "reads_in_input",
    "correct_edit",
    "byproduct",
    "wt_perc",
    "train",
    "test",
    "fold",
    "pegg_score",
    "filename",
    "source_path",
    "row_number",
    "row_index",
)

TP53_E1_PROB_PEGS = [
    "peg_23252", "peg_26531", "peg_21668", "peg_23012", "peg_28396", "peg_26840",
    "peg_7047", "peg_8337", "peg_26392", "peg_23171", "peg_21075", "peg_20643",
    "peg_27644", "peg_27635", "peg_28032", "peg_15299",
]
MINSEPIE_E1_PROB = [
    ("ELMI003500", "HEK3_293T_PE2_FEN1"),
    ("ELMI003176", "HEK3_293T_PE2_1"),
    ("Rand20_6_3", "HEK3_293T_PE2_1"),
    ("FANCF_8nt_seqs", "FANCF_HAP1dMLH1_PBPE_7"),
    ("ELMI000835", "HEK3_293T_PE2_FEN1"),
    ("Splice_acceptor_U12", "HEK3_293T_PE2_TREX1"),
]


def sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest(), path.stat().st_size


def sha16(*parts: str) -> str:
    raw = "|".join("" if p is None else str(p) for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def rev_nt(seq: str) -> str:
    return seq[::-1]


def pbs_rtt_5to3(strand: str, pbs: str, rtt: str) -> str:
    """Frozen Gould design-table rule. Plus: rev(RTT)+rev(PBS). Minus: RTT+PBS.
    Not reverse-complement. Do not generalize to 'all plus strands reverse'."""
    if strand == "+":
        return rev_nt(rtt) + rev_nt(pbs)
    if strand == "-":
        return rtt + pbs
    return None


def write_parquet(path: Path, df: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, path, compression="snappy")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def empty_na_series(n: int, dtype="object") -> pd.Series:
    return pd.Series([pd.NA] * n, dtype=dtype)


def support_no_support_row(benchmark_id: str, scientific_task_id: str, task_spec_id: str, endpoint: str) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": benchmark_id,
                "benchmark_version": VERSION,
                "panel_id": PANEL_ID,
                "scientific_task_id": scientific_task_id,
                "task_spec_id": task_spec_id,
                "support_use_id": "no_support",
                "legal_object_id": "no_support",
                "n_independent_loci": "unknown",
                "n_independent_candidates": "unknown",
                "n_label_observations": 0,
                "endpoint_contract_id": endpoint,
                "budget_capacity": "none",
                "authorized_scope": "none",
                "use_ledger": "none",
                "sampling_draw_id": "none",
                "nested_prefix_id": "none",
                "query_population_id": "not_sealed",
                "isolation_edge_ids": "ISO.NO_INDEPENDENT_TQ",
                "fit_id": "none",
                "fit_executed": False,
                "role": "no_support",
                "acquisition_count": 0,
                "batch_corrected": False,
                "model_variant_id": pd.NA,
                "note": "无合法支持；固定 schema 显式 no_support 行，不是空文件。开发网格 0/4/8/16/32 不是领域充分样本量。",
            }
        ]
    )


def assert_feat8_hash() -> dict:
    path = SRC / "dp_DeepPrime_dataset_final_Feat8.csv"
    digest, size = sha256_file(path)
    rec = {
        "path": str(path),
        "sha256": digest,
        "bytes": size,
        "required_sha256": FEAT8_SHA_REQUIRED,
        "required_bytes": FEAT8_BYTES_REQUIRED,
        "ok": digest == FEAT8_SHA_REQUIRED and size == FEAT8_BYTES_REQUIRED,
        "copied_into_draft": False,
        "rows_exported": 0,
    }
    if not rec["ok"]:
        stop = DRAFT / "STOP_Feat8_hash_mismatch.md"
        write_text(
            stop,
            (
                "# STOP：Feat8 哈希不一致\n\n"
                "本步停止物化，不改哈希迁就。\n\n"
                f"- 路径：`{path}`\n"
                f"- 实测 sha256：`{digest}`\n"
                f"- 合同 sha256：`{FEAT8_SHA_REQUIRED}`\n"
                f"- 实测字节：{size}\n"
                f"- 合同字节：{FEAT8_BYTES_REQUIRED}\n"
            ),
        )
        raise SystemExit(f"Feat8 hash/size mismatch: {digest} {size}")
    return rec


def load_dev_peg_ids() -> list[str]:
    rows = json.loads((S04_SNAP / "dev_tp53_rows_2026-09-23.json").read_text(encoding="utf-8"))
    return [r["peg_id"] for r in rows]


# ---------------------------------------------------------------------------
# TP53 D16
# ---------------------------------------------------------------------------

def build_tp53(stats: dict) -> dict:
    bid = "BM.S09.cand.TP53.D16"
    pkg = DRAFT / "packages" / bid / VERSION
    audits = pkg / "audits"

    design = pd.read_csv(SRC / "p53_design.csv", dtype={"peg_id": "string"})
    plasmid = pd.read_csv(SRC / "p53_plasmid_unfiltered.csv", dtype={"peg_id": "string"})
    plasmid_corr = plasmid.set_index("peg_id")["corr_perc"]

    design_keep = design[
        [
            "peg_id", "HGVSp", "variant_type", "chr", "start", "end",
            "WT_sensor", "CorrectEdit_sensor", "PAM_location", "PAM_strand", "PAM",
            "protospacer", "PBS", "PBS_length", "RTT", "RTT_length", "PBS_RTT_5to3",
            "epegRNA_tevopreQ1_full", "distance_to_nick", "homology_overhang",
        ]
    ].copy()
    design_keep["construct_hash"] = [
        sha16(w, c) for w, c in zip(design_keep.WT_sensor, design_keep.CorrectEdit_sensor)
    ]
    design_keep["construct_id"] = "con.TP53.sensor." + design_keep["construct_hash"]
    design_keep["predicted_PBS_RTT_5to3"] = [
        pbs_rtt_5to3(s, p, r)
        for s, p, r in zip(design_keep.PAM_strand, design_keep.PBS, design_keep.RTT)
    ]
    design_keep["pbs_rtt_formula_match"] = design_keep["predicted_PBS_RTT_5to3"] == design_keep["PBS_RTT_5to3"]
    design_keep["wt_sensor_len"] = design_keep["WT_sensor"].str.len()
    n_plus = int((design_keep.PAM_strand == "+").sum())
    n_minus = int((design_keep.PAM_strand == "-").sum())
    plus_ok = int(((design_keep.PAM_strand == "+") & design_keep.pbs_rtt_formula_match).sum())
    minus_ok = int(((design_keep.PAM_strand == "-") & design_keep.pbs_rtt_formula_match).sum())

    asset_unf = {"R1": "A.CACHE.045", "R2": "A.CACHE.046", "R3": "A.CACHE.047"}
    asset_bck = {"R1": "A.CACHE.042", "R2": "A.CACHE.043", "R3": "A.CACHE.044"}
    unf_hash = {}
    bck_hash = {}
    for r in ("R1", "R2", "R3"):
        unf_hash[r] = sha256_file(SRC / f"p53_D16_{r}_unfiltered.csv")
        bck_hash[r] = sha256_file(SRC / f"p53_D16_{r}_backsub.csv")
    design_hash = sha256_file(SRC / "p53_design.csv")
    plasmid_hash = sha256_file(SRC / "p53_plasmid_unfiltered.csv")

    obs_frames = []
    aligned0 = {}
    ident_fail = {}
    byprod_fail = {}
    for r in ("R1", "R2", "R3"):
        u = pd.read_csv(SRC / f"p53_D16_{r}_unfiltered.csv", dtype={"peg_id": "string"})
        b = pd.read_csv(SRC / f"p53_D16_{r}_backsub.csv", dtype={"peg_id": "string"})
        aligned0[f"unf_{r}"] = int((u.Reads_aligned_all_amplicons == 0).sum())
        aligned0[f"bck_{r}"] = int((b.Reads_aligned_all_amplicons == 0).sum())
        ident_fail[f"unf_{r}"] = int((u.Reads_aligned_all_amplicons != u.WT + u.correct_edit + u.byproduct_all).sum())
        ident_fail[f"bck_{r}"] = int((b.Reads_aligned_all_amplicons != b.WT + b.correct_edit + b.byproduct_all).sum())
        byprod_fail[f"unf_{r}"] = int((u.byproduct_all != u.byproduct_INDEL + u.byproduct_sub + u.byproduct_ambiguous).sum())
        u = u.merge(design_keep, on="peg_id", how="left")
        b = b.merge(design_keep, on="peg_id", how="left")
        u["processing"] = "unfiltered"
        b["processing"] = "backsub"
        u["replicate_id"] = r
        b["replicate_id"] = r
        u["source_asset_id"] = asset_unf[r]
        b["source_asset_id"] = asset_bck[r]
        u["endpoint_contract_id"] = "EC.TP53.D16.unfiltered_counts.v0"
        b["endpoint_contract_id"] = "EC.TP53.D16.backsub.v0"
        obs_frames.extend([u, b])

    obs = pd.concat(obs_frames, ignore_index=True)
    obs["aligned"] = obs["Reads_aligned_all_amplicons"].astype("int64")
    obs["identity_aligned_eq_sum"] = obs["aligned"] == (obs["WT"] + obs["correct_edit"] + obs["byproduct_all"])
    obs["corr_perc_native"] = obs["corr_perc"].astype("float64")
    obs["corr_perc_recomputed"] = np.where(
        obs["aligned"] > 0,
        100.0 * obs["correct_edit"].astype("float64") / obs["aligned"].astype("float64"),
        np.nan,
    )
    obs["label_state"] = np.where(obs["aligned"] > 0, "measured", "undefined_no_coverage")
    obs["block_id"] = np.where(obs["aligned"] > 0, "", "BLK.TP53.ZERO")
    obs["zero_kind"] = np.where(obs["aligned"] > 0, "", "BLK.TP53.ZERO")
    obs["zero_kind_vs_feat8"] = np.where(
        obs["aligned"] > 0, "", "BLK.TP53.ZERO_not_AMB.DP.ZERO"
    )
    obs["corr_perc_usable"] = obs["corr_perc_recomputed"]
    obs["plasmid_corr_perc"] = obs["peg_id"].map(plasmid_corr)
    # backsub formula uses native unfiltered corr_perc (file) minus plasmid; aligned=0 stays undefined
    obs["observation_id"] = (
        "obs.TP53.D16." + obs["replicate_id"] + "." + obs["processing"] + "." + obs["peg_id"]
    )
    obs["measurement_id"] = "meas.TP53.D16." + obs["replicate_id"]
    unf_key = obs.processing.eq("unfiltered")
    unf_corr = obs.loc[unf_key, ["replicate_id", "peg_id", "corr_perc_native", "observation_id"]].rename(
        columns={"corr_perc_native": "unf_corr_perc_native", "observation_id": "unf_observation_id"}
    )
    obs = obs.merge(unf_corr, on=["replicate_id", "peg_id"], how="left")
    obs["corr_perc_backsub_recomputed"] = np.where(
        obs["aligned"] > 0,
        np.maximum(0.0, obs["unf_corr_perc_native"] - obs["plasmid_corr_perc"]),
        np.nan,
    )
    obs["corr_perc_backsub_native"] = np.where(
        obs.processing.eq("backsub"), obs.get("corr_perc_backsub"), np.nan
    )
    if "corr_perc_backsub" in obs.columns:
        obs["corr_perc_backsub_native"] = obs["corr_perc_backsub"].astype("float64")
        obs.loc[obs.processing.eq("unfiltered"), "corr_perc_backsub_native"] = np.nan
    back_ok_mask = obs.processing.eq("backsub") & (obs.aligned > 0) & obs.corr_perc_backsub_native.notna()
    obs["backsub_formula_match"] = pd.NA
    obs.loc[back_ok_mask, "backsub_formula_match"] = np.isclose(
        obs.loc[back_ok_mask, "corr_perc_backsub_native"].astype(float),
        obs.loc[back_ok_mask, "corr_perc_backsub_recomputed"].astype(float),
        rtol=0, atol=1e-9,
    )
    obs["derived_from"] = np.where(obs.processing.eq("backsub"), obs["unf_observation_id"], pd.NA)
    obs["not_a_new_wet_experiment"] = obs.processing.eq("backsub")
    obs["in_design"] = obs["WT_sensor"].notna()
    obs["design_id"] = np.where(
        obs["in_design"],
        "des.SF.TP53.GOULD2024." + obs["peg_id"],
        "tmp.SF.TP53.GOULD2024." + obs["peg_id"],
    )
    obs["candidate_id"] = np.where(
        obs["in_design"],
        "cand.SF.TP53.GOULD2024." + obs["peg_id"],
        "tmp.cand.SF.TP53.GOULD2024." + obs["peg_id"],
    )
    obs["context_id"] = "ctx.A549.D16.no_nutlin"
    obs["ec_short"] = np.where(obs.processing.eq("unfiltered"), "unfiltered", "backsub")
    obs["decision_unit_id"] = np.where(
        obs["in_design"],
        "du.TP53." + obs["construct_hash"].astype("string") + ".ctx.A549.D16.no_nutlin." + obs["ec_short"],
        pd.NA,
    )
    obs["source_family_id"] = "SF.TP53.GOULD2024"
    obs["library_family_id"] = "LIB.TP53.SENSOR_D16"
    obs["protocol_id"] = PROTOCOL_ID
    obs["benchmark_id"] = bid
    obs["benchmark_version"] = VERSION
    obs["panel_id"] = PANEL_ID
    obs["batch_corrected"] = False
    obs["fit_executed"] = False

    # group census (independent observations, not accepted N)
    d_groups = design_keep.groupby("construct_id", sort=False).agg(
        n_peg=("peg_id", "nunique"),
        n_ce=("CorrectEdit_sensor", "nunique"),
        n_hgvsp=("HGVSp", "nunique"),
        WT_sensor=("WT_sensor", "first"),
        CorrectEdit_sensor=("CorrectEdit_sensor", "first"),
    ).reset_index()
    n_construct = int(len(d_groups))
    n_ge2 = int((d_groups.n_peg >= 2).sum())
    r1u = obs[(obs.replicate_id == "R1") & (obs.processing == "unfiltered") & obs.in_design]
    r1_pos = r1u[r1u.aligned > 0]
    n_ge2_aligned = int((r1_pos.groupby("construct_id").peg_id.nunique() >= 2).sum())
    r175 = design_keep[design_keep.HGVSp == "R175H"]
    n_r175_ce = int(r175.CorrectEdit_sensor.nunique())

    # 12445: design keys with >=2 replicates aligned>=100 (sensitivity, not accepted N)
    depth = (
        obs[obs.processing.eq("unfiltered") & obs.in_design]
        .pivot_table(index="peg_id", columns="replicate_id", values="aligned", aggfunc="first")
    )
    n_12445 = int(((depth >= 100).sum(axis=1) >= 2).sum())

    peg2 = obs[(obs.peg_id == "peg_2") & (obs.replicate_id == "R1") & (obs.processing == "unfiltered")].iloc[0]
    peg2_hit = (
        int(peg2.aligned) == 1431
        and int(peg2.correct_edit) == 23
        and abs(float(peg2.corr_perc_recomputed) - 1.607267645003494) < 1e-12
    )

    backsub_fail = int((obs.processing.eq("backsub") & (obs.aligned > 0) & (obs.backsub_formula_match == False)).sum())
    unf_pos = obs.processing.eq("unfiltered") & (obs.aligned > 0)
    counts_fail = int((~np.isclose(
        obs.loc[unf_pos, "corr_perc_native"].to_numpy(dtype=float),
        obs.loc[unf_pos, "corr_perc_recomputed"].to_numpy(dtype=float),
        rtol=0, atol=1e-9,
    )).sum())

    n_unf_not_design = int((obs.processing.eq("unfiltered") & ~obs.in_design & (obs.replicate_id == "R1")).sum())

    # ---- sealed_truth ----
    sealed = pd.DataFrame(
        {
            "observation_id": obs.observation_id,
            "measurement_id": obs.measurement_id,
            "design_id": obs.design_id,
            "candidate_id": obs.candidate_id,
            "construct_id": obs.construct_id,
            "decision_unit_id": obs.decision_unit_id,
            "context_id": obs.context_id,
            "peg_id": obs.peg_id,
            "replicate_id": obs.replicate_id,
            "processing_version": obs.processing,
            "endpoint_contract_id": obs.endpoint_contract_id,
            "aligned": obs.aligned,
            "WT": obs.WT.astype("int64"),
            "correct_edit": obs.correct_edit.astype("int64"),
            "byproduct_all": obs.byproduct_all.astype("int64"),
            "corr_perc_native": obs.corr_perc_native,
            "corr_perc_recomputed": obs.corr_perc_recomputed,
            "corr_perc_usable": obs.corr_perc_usable,
            "corr_perc_backsub_native": obs.corr_perc_backsub_native,
            "corr_perc_backsub_recomputed": np.where(obs.processing.eq("backsub"), obs.corr_perc_backsub_recomputed, np.nan),
            "label_state": obs.label_state,
            "block_id": obs.block_id,
            "zero_kind": obs.zero_kind,
            "derived_from": obs.derived_from,
            "not_a_new_wet_experiment": obs.not_a_new_wet_experiment,
            "identity_aligned_eq_sum": obs.identity_aligned_eq_sum,
            "in_design": obs.in_design,
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "source_family_id": obs.source_family_id,
            "batch_corrected": False,
            "fit_executed": False,
            "peg_0_is_not_measured_zero": obs.peg_id.eq("peg_0") & obs.aligned.eq(0),
        }
    )

    # ---- model_inputs: one row per (processing, peg_id) request for B2; plus B1 candidate rows ----
    seq_cols = [
        "peg_id", "processing", "design_id", "candidate_id", "construct_id", "decision_unit_id",
        "WT_sensor", "CorrectEdit_sensor", "wt_sensor_len", "protospacer", "PBS", "RTT",
        "PBS_RTT_5to3", "PAM_strand", "PAM", "PAM_location", "PBS_length", "RTT_length",
        "distance_to_nick", "homology_overhang", "variant_type", "HGVSp", "chr", "start", "end",
        "in_design", "endpoint_contract_id", "ec_short",
    ]
    # take R1 as sequence donor (same design across replicates)
    seq = obs[obs.replicate_id.eq("R1")][seq_cols].drop_duplicates(["processing", "peg_id"])
    seq["scientific_task_id"] = "S01.ST.B2.matched_endpoint_precise_edit_prediction"
    seq["task_spec_id"] = "S05.TS.B2.matched_endpoint_precise_edit_prediction"
    seq["request_id"] = (
        "req.data." + bid + ".v0.B2." + seq["ec_short"] + "." + seq["peg_id"]
    )
    seq["input_view_id"] = "I.L1.TP53.SENSOR60"
    seq["deepprime_wt74_status"] = "required_missing"
    seq["heuristic_74nt_written"] = False
    seq["public_Tm_injected"] = False
    seq["batch_corrected"] = False
    seq["model_variant_id"] = pd.NA
    seq["cell_line"] = "A549"
    seq["timepoint"] = "D16"
    seq["nutlin"] = False
    seq["context_id"] = "ctx.A549.D16.no_nutlin"
    seq["protocol_id"] = PROTOCOL_ID
    seq["benchmark_id"] = bid
    seq["benchmark_version"] = VERSION
    seq["panel_id"] = PANEL_ID
    seq["information_budget"] = "zero_query_labels"
    seq["track"] = "unassigned_data_scope"
    seq["wt74_sequence"] = pd.NA
    b2_inputs = seq.copy()
    b2_inputs["request_kind"] = "b2_single_design"

    hash_map = design_keep.set_index("peg_id")["construct_hash"]
    b1_seq = seq[seq.in_design].copy()
    b1_seq["construct_hash"] = b1_seq["peg_id"].map(hash_map)
    b1_seq["scientific_task_id"] = "S01.ST.B1.exact_edit_candidate_selection"
    b1_seq["task_spec_id"] = "S05.TS.B1.exact_edit_candidate_selection"
    b1_seq["request_id"] = "req.data." + bid + ".v0.B1." + b1_seq["ec_short"] + "." + b1_seq["construct_hash"]
    b1_seq["request_kind"] = "b1_group_member"
    b1_seq["input_view_id"] = "I.L1.TP53.SENSOR60"
    b1_seq["deepprime_wt74_status"] = "required_missing"
    b1_seq["heuristic_74nt_written"] = False
    b1_seq["public_Tm_injected"] = False
    b1_seq["batch_corrected"] = False
    b1_seq["model_variant_id"] = pd.NA
    b1_seq["cell_line"] = "A549"
    b1_seq["timepoint"] = "D16"
    b1_seq["nutlin"] = False
    b1_seq["context_id"] = "ctx.A549.D16.no_nutlin"
    b1_seq["protocol_id"] = PROTOCOL_ID
    b1_seq["benchmark_id"] = bid
    b1_seq["benchmark_version"] = VERSION
    b1_seq["panel_id"] = PANEL_ID
    b1_seq["information_budget"] = "zero_query_labels"
    b1_seq["track"] = "unassigned_data_scope"
    b1_seq["wt74_sequence"] = pd.NA

    model_inputs = pd.concat([b2_inputs, b1_seq], ignore_index=True)
    drop_if_present = [c for c in model_inputs.columns if any(tok in c.lower() for tok in FORBIDDEN_INPUT_TOKENS)]
    # keep request_kind etc.; forbidden tokens should not appear
    assert not drop_if_present, drop_if_present

    n_cand = d_groups.set_index("construct_id")["n_peg"]
    b1_seq = b1_seq.copy()
    b1_seq["n_candidates_in_group"] = b1_seq["construct_id"].map(n_cand)

    # ---- task_manifest: B2 request × 3 replicate observations; B1 request × member observations ----
    b2_req = b2_inputs[["request_id", "peg_id", "processing", "scientific_task_id", "task_spec_id", "endpoint_contract_id",
                        "design_id", "candidate_id", "construct_id", "decision_unit_id", "ec_short"]].copy()
    b2_req["co_type_version"] = "CO.precise_edit_result.v1"
    b2_rel = obs.merge(
        b2_req,
        on=["peg_id", "processing"],
        how="inner",
        suffixes=("", "_req"),
    )
    tm_b2 = pd.DataFrame(
        {
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "scientific_task_id": "S01.ST.B2.matched_endpoint_precise_edit_prediction",
            "task_spec_id": "S05.TS.B2.matched_endpoint_precise_edit_prediction",
            "co_type_version": "CO.precise_edit_result.v1",
            "request_id": b2_rel["request_id"],
            "observation_id": b2_rel["observation_id"],
            "measurement_id": b2_rel["measurement_id"],
            "design_id": b2_rel["design_id"],
            "candidate_id": b2_rel["candidate_id"],
            "decision_unit_id": b2_rel["decision_unit_id"],
            "construct_id": b2_rel["construct_id"],
            "context_id": "ctx.A549.D16.no_nutlin",
            "endpoint_contract_id": b2_rel["endpoint_contract_id"],
            "replicate_id": b2_rel["replicate_id"],
            "processing_version": b2_rel["processing"],
            "relationship_kind": "b2_single_design_to_replicate_observation",
            "n_candidates_in_group": pd.NA,
            "shared_with_other_task": b2_rel["in_design"],
            "task_eligible": False,
            "accepted_benchmark": False,
            "model_variant_id": pd.NA,
            "scope": "data",
            "batch_corrected": False,
        }
    )

    b1_req = b1_seq[["request_id", "peg_id", "processing", "construct_id", "decision_unit_id", "n_candidates_in_group"]].copy()
    b1_rel = obs[obs.in_design].merge(b1_req, on=["peg_id", "processing"], how="inner", suffixes=("", "_req"))
    tm_b1 = pd.DataFrame(
        {
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "scientific_task_id": "S01.ST.B1.exact_edit_candidate_selection",
            "task_spec_id": "S05.TS.B1.exact_edit_candidate_selection",
            "co_type_version": "CO.fixed_edit_candidate_group.v1",
            "request_id": b1_rel["request_id"],
            "observation_id": b1_rel["observation_id"],
            "measurement_id": b1_rel["measurement_id"],
            "design_id": b1_rel["design_id"],
            "candidate_id": b1_rel["candidate_id"],
            "decision_unit_id": b1_rel["decision_unit_id"],
            "construct_id": b1_rel["construct_id"],
            "context_id": "ctx.A549.D16.no_nutlin",
            "endpoint_contract_id": b1_rel["endpoint_contract_id"],
            "replicate_id": b1_rel["replicate_id"],
            "processing_version": b1_rel["processing"],
            "relationship_kind": "b1_group_member_observation",
            "n_candidates_in_group": b1_rel["n_candidates_in_group"],
            "shared_with_other_task": True,
            "task_eligible": False,
            "accepted_benchmark": False,
            "model_variant_id": pd.NA,
            "scope": "data",
            "batch_corrected": False,
        }
    )
    task_manifest = pd.concat([tm_b2, tm_b1], ignore_index=True)

    # ---- eligibility ----
    def el_rows_obs(scientific_task_id, task_spec_id, s06_id, match_state, primary_blocker, processing_filter, extra_note):
        sub = obs[obs.processing.isin(processing_filter)]
        return pd.DataFrame(
            {
                "eligibility_row_id": s06_id + "." + sub.observation_id,
                "eligibility_id": s06_id,
                "scope": "data",
                "scientific_task_id": scientific_task_id,
                "task_spec_id": task_spec_id,
                "object_kind": "observation",
                "object_id": sub.observation_id,
                "observation_id": sub.observation_id,
                "decision_unit_id": sub.decision_unit_id,
                "design_id": sub.design_id,
                "match_state": match_state,
                "task_eligible": False,
                "accepted_benchmark": False,
                "model_variant_id": pd.NA,
                "endpoint_contract_id": sub.endpoint_contract_id,
                "primary_blocker": primary_blocker,
                "s06_row": s06_id,
                "panel_id": PANEL_ID,
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": bid,
                "fit_executed": False,
                "batch_corrected": False,
                "note": extra_note,
            }
        )

    el_b2u_note = (
        "S06 EL.TP.D16U.B2 可直接纳入（来源内）。可直接纳入≠已验收基准≠主分析已开放≠task_eligible=true。"
        "零对齐=定义未知。74nt required_missing 不得回写为数据缺失。"
    )
    el_b1u_note = (
        "S06 EL.TP.D16U.B1 需确定性恢复。见到多候选组≠B1已成立。3740/3054/12445 是独立观察，不是已验收 N。"
    )
    el_b2b_note = "S06 EL.TP.D16B.B2 需确定性恢复。backsub 是同一测量的 requant_copy，不可与 unfiltered 混组。"
    el_b1b_note = "S06 EL.TP.D16B.B1 需确定性恢复。不因多候选组升格。"

    eligibility = pd.concat(
        [
            el_rows_obs(
                "S01.ST.B2.matched_endpoint_precise_edit_prediction",
                "S05.TS.B2.matched_endpoint_precise_edit_prediction",
                "EL.TP.D16U.B2", "可直接纳入", "none_eligibility_is_not_acceptance",
                ["unfiltered"], el_b2u_note,
            ),
            el_rows_obs(
                "S01.ST.B1.exact_edit_candidate_selection",
                "S05.TS.B1.exact_edit_candidate_selection",
                "EL.TP.D16U.B1", "需确定性恢复", "REQ.R4.QUALIFIED_UNITS",
                ["unfiltered"], el_b1u_note,
            ),
            el_rows_obs(
                "S01.ST.B2.matched_endpoint_precise_edit_prediction",
                "S05.TS.B2.matched_endpoint_precise_edit_prediction",
                "EL.TP.D16B.B2", "需确定性恢复", "REQ.R2.NECESSARY_FACTS",
                ["backsub"], el_b2b_note,
            ),
            el_rows_obs(
                "S01.ST.B1.exact_edit_candidate_selection",
                "S05.TS.B1.exact_edit_candidate_selection",
                "EL.TP.D16B.B1", "需确定性恢复", "REQ.R4.QUALIFIED_UNITS",
                ["backsub"], el_b1b_note,
            ),
        ],
        ignore_index=True,
    )
    # B1 rows for unmatched designs: still 需确定性恢复 / no construct
    eligibility.loc[
        eligibility.scientific_task_id.eq("S01.ST.B1.exact_edit_candidate_selection")
        & eligibility.decision_unit_id.isna(),
        ["match_state", "primary_blocker", "note"],
    ] = [
        "当前不合格",
        "REQ.R2.NECESSARY_FACTS",
        "无设计表 construct（WT_sensor×CorrectEdit_sensor）；455 条 unfiltered 行不在 p53_design.csv。不删行。",
    ]

    # ---- split_manifest ----
    counterpart = np.where(
        obs.processing.eq("unfiltered"),
        "obs.TP53.D16." + obs.replicate_id + ".backsub." + obs.peg_id,
        "obs.TP53.D16." + obs.replicate_id + ".unfiltered." + obs.peg_id,
    )
    split = pd.DataFrame(
        {
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "object_kind": "observation",
            "object_id": obs.observation_id,
            "observation_id": obs.observation_id,
            "design_id": obs.design_id,
            "measurement_id": obs.measurement_id,
            "processing_version": obs.processing,
            "replicate_id": obs.replicate_id,
            "split_role": "development_candidate_not_sealed",
            "exposure_status": "unknown",
            "final_query_sealed": False,
            "isolation_rule_ids": "AR.SAME_MEASUREMENT;AR.NEW_LOCUS_WHOLE_GROUP;ISO.NO_INDEPENDENT_TQ",
            "counterpart_observation_id": counterpart,
            "unfiltered_backsub_independent_tq_forbidden": True,
            "replicates_travel_together": True,
            "random_row_split_used": False,
            "datasail_run": False,
            "fit_executed": False,
            "batch_corrected": False,
            "model_variant_id": pd.NA,
            "note": "本包只有开发期候选、尚未封查询。同一测量的 unfiltered/backsub 不得一个进训练、一个进最终查询。R1/R2/R3 不得拆成独立证据。禁止随机行划分冒充新位点未见。",
        }
    )

    support = support_no_support_row(
        bid,
        "S01.ST.B4.fixed_support_information_budget",
        "S05.TS.B4.fixed_support_information_budget",
        "EC.TP53.D16.unfiltered_counts.v0",
    )

    lineage = pd.DataFrame(
        {
            "lineage_id": "lin." + obs.observation_id,
            "observation_id": obs.observation_id,
            "source_asset_id": obs.source_asset_id,
            "source_path_readonly": np.where(
                obs.processing.eq("unfiltered"),
                "可行性审计/原始资料/p53_D16_" + obs.replicate_id + "_unfiltered.csv",
                "可行性审计/原始资料/p53_D16_" + obs.replicate_id + "_backsub.csv",
            ),
            "native_key_field": "peg_id",
            "native_key_value": obs.peg_id,
            "transform_activity_id": np.where(
                obs.processing.eq("unfiltered"),
                "ACT.TP53.parse_unfiltered_counts",
                "ACT.TP53.parse_backsub_requant",
            ),
            "parent_observation_id": obs.derived_from,
            "formula_id": np.where(
                obs.processing.eq("unfiltered"),
                "E.DET.TP53.COUNTS_CORRPERC",
                "E.DET.TP53.UNF_BACKSUB",
            ),
            "plasmid_subtractor_asset_id": "A.CACHE.048",
            "design_asset_id": np.where(obs.in_design, "A.CACHE.049", pd.NA),
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "copied_source_into_package": False,
        }
    )

    # quantity / exclusion audits
    quantity = pd.DataFrame(
        [
            {"step": "source_unfiltered_rows_per_replicate", "n": 28674, "not_accepted_N": True,
             "note": "三重复分开，不池化成一个准确率"},
            {"step": "source_backsub_rows_per_replicate", "n": 28219, "not_accepted_N": True,
             "note": "设计子集；不是新实验"},
            {"step": "unfiltered_not_in_design_per_replicate", "n": n_unf_not_design, "not_accepted_N": True,
             "note": "455；保留，不删行"},
            {"step": "design_rows", "n": 28219, "not_accepted_N": True, "note": "p53_design.csv"},
            {"step": "construct_keys_WT_CE", "n": n_construct, "not_accepted_N": True, "note": "3850 线索"},
            {"step": "construct_keys_ge2_peg", "n": n_ge2, "not_accepted_N": True, "note": "3740 独立观察，不是已验收 N"},
            {"step": "construct_keys_ge2_and_aligned_gt0_R1_unfiltered", "n": n_ge2_aligned, "not_accepted_N": True,
             "note": "3054 独立观察，不是已验收 N"},
            {"step": "design_keys_ge2_reps_aligned_ge100", "n": n_12445, "not_accepted_N": True,
             "note": "12445 敏感性观察，不是已验收筛选分母"},
            {"step": "R175H_distinct_CorrectEdit_sensor", "n": n_r175_ce, "not_accepted_N": True,
             "note": "不得按变异名池化"},
            {"step": "R1_unfiltered_aligned0", "n": aligned0["unf_R1"], "not_accepted_N": True, "note": "6386；与 backsub 5934 已知未消解差异"},
            {"step": "R1_backsub_aligned0", "n": aligned0["bck_R1"], "not_accepted_N": True, "note": "5934"},
            {"step": "R2_unfiltered_aligned0", "n": aligned0["unf_R2"], "not_accepted_N": True, "note": "6975"},
            {"step": "R2_backsub_aligned0", "n": aligned0["bck_R2"], "not_accepted_N": True, "note": "6523"},
            {"step": "R3_unfiltered_aligned0", "n": aligned0["unf_R3"], "not_accepted_N": True, "note": "7204"},
            {"step": "R3_backsub_aligned0", "n": aligned0["bck_R3"], "not_accepted_N": True, "note": "6752"},
            {"step": "observations_total", "n": int(len(obs)), "not_accepted_N": True, "note": "unfiltered 三重复+backsub 三重复；共享测量不复制成两次实验"},
            {"step": "identity_fail_unfiltered_sum", "n": sum(ident_fail[k] for k in ident_fail if k.startswith("unf")), "not_accepted_N": True, "note": "恒等式 aligned=WT+correct+byproduct"},
            {"step": "backsub_formula_fail_aligned_gt0", "n": backsub_fail, "not_accepted_N": True, "note": "max(0, corr−plasmid)"},
            {"step": "plus_strand_formula_match", "n": plus_ok, "denom": n_plus, "not_accepted_N": True, "note": "字段普查，不是总体准确率"},
            {"step": "minus_strand_formula_match", "n": minus_ok, "denom": n_minus, "not_accepted_N": True, "note": "字段普查，不是总体准确率"},
        ]
    )
    exclusions = pd.DataFrame(
        [
            {"exclusion_id": "EX.TP53.ZERO_ALIGN", "action": "keep_row_block_usable_label",
             "n_R1_unfiltered": aligned0["unf_R1"], "reason": "aligned=0 → undefined_no_coverage；peg_0 不是实测零"},
            {"exclusion_id": "EX.TP53.UNF_BACKSUB_COUNT_GAP", "action": "keep_both_do_not_delete",
             "n_left": aligned0["unf_R1"], "n_right": aligned0["bck_R1"],
             "reason": "R1 零对齐 6386 与 backsub 5934 已知未消解差异，不为账目相等删行"},
            {"exclusion_id": "EX.TP53.NOT_IN_DESIGN", "action": "keep_as_tmp_design",
             "n": n_unf_not_design, "reason": "unfiltered 有、design 无；B1 无 construct"},
            {"exclusion_id": "EX.TP53.PLASMID_NOT_CELL_B2", "action": "subtractor_only",
             "n": 28674, "reason": "质粒是 backsub 减数，不是细胞效率，不升格新实验"},
            {"exclusion_id": "EX.TP53.HEURISTIC_74NT", "action": "not_written",
             "n": 0, "reason": "启发式 74 nt ≠ DeepPrime WT74；入口 required_missing"},
            {"exclusion_id": "EX.TP53.HGVSP_POOL", "action": "forbidden",
             "n": n_r175_ce, "reason": "R175H 多个 CE sensor 不得按变异名池化"},
        ]
    )

    label_usage = pd.DataFrame(
        [
            {
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": bid,
                "derived_audit_only": True,
                "does_not_replace_seven_tables": True,
                "authorized_train_label_projection": False,
                "authorized_support_label_projection": False,
                "final_query_labels_visible_to_inference": False,
                "split_role": "development_candidate_not_sealed",
                "fit_executed": False,
                "note": "派生审计：本步未授权训练/支持标签投影，未封查询。",
            }
        ]
    )

    write_parquet(pkg / "task_manifest.parquet", task_manifest)
    write_parquet(pkg / "model_inputs.parquet", model_inputs)
    write_parquet(pkg / "sealed_truth.parquet", sealed)
    write_parquet(pkg / "eligibility.parquet", eligibility)
    write_parquet(pkg / "split_manifest.parquet", split)
    write_parquet(pkg / "support_manifest.parquet", support)
    write_parquet(pkg / "lineage.parquet", lineage)
    write_parquet(audits / "quantity_chain.parquet", quantity)
    write_parquet(audits / "exclusion_list.parquet", exclusions)
    write_parquet(audits / "label_usage_manifest.parquet", label_usage)

    asset_hashes = pd.DataFrame(
        [
            {"source_asset_id": asset_unf[r], "file": f"p53_D16_{r}_unfiltered.csv", "sha256": unf_hash[r][0], "bytes": unf_hash[r][1]}
            for r in ("R1", "R2", "R3")
        ]
        + [
            {"source_asset_id": asset_bck[r], "file": f"p53_D16_{r}_backsub.csv", "sha256": bck_hash[r][0], "bytes": bck_hash[r][1]}
            for r in ("R1", "R2", "R3")
        ]
        + [
            {"source_asset_id": "A.CACHE.049", "file": "p53_design.csv", "sha256": design_hash[0], "bytes": design_hash[1]},
            {"source_asset_id": "A.CACHE.048", "file": "p53_plasmid_unfiltered.csv", "sha256": plasmid_hash[0], "bytes": plasmid_hash[1]},
        ]
    )
    write_parquet(audits / "source_asset_hashes.parquet", asset_hashes)

    spec = f"""# BM.S09.cand.TP53.D16 / v0 数据侧候选规格（提案，未验证）
meta:
  benchmark_id: {bid}
  version: {VERSION}
  protocol_id: {PROTOCOL_ID}
  panel_id: {PANEL_ID}
  scope: data
  model_variant_id: null
  empty_model_keys_must_not_match: true
  task_eligible: false
  accepted_benchmark: false
  decision: 提案
  verification_status: 未验证
  fit_executed: false
  batch_corrected: false
  this_step_is_not_s10_panel: true
  this_step_is_not_s11_native: true
  this_step_is_not_s13_seal: true
scientific_task_ids:
  - S01.ST.B1.exact_edit_candidate_selection
  - S01.ST.B2.matched_endpoint_precise_edit_prediction
frozen_formulas:
  aligned: WT + correct_edit + byproduct_all
  corr_perc: 100 * correct / aligned  # aligned=0 → 定义未知，不是实测零
  backsub: max(0, corr_perc - plasmid_corr_perc)  # 不是 (p-b)/(1-b)
  plus_strand_PBS_RTT_5to3: rev(RTT)+rev(PBS)  # 不是反互补；不推广到所有正链
  minus_strand_PBS_RTT_5to3: RTT+PBS  # 仅 Gould 设计表
  WT_sensor_len: 60
  deepprime_wt74: required_missing
group_key: "(WT_sensor, CorrectEdit_sensor) × A549 × D16 × same endpoint_contract; construct_id excludes PBS/RTT"
match_state:
  B1: 需确定性恢复
  B2_unfiltered: 可直接纳入
  B2_backsub: 需确定性恢复
split_role: development_candidate_not_sealed
"""
    write_text(pkg / "benchmark_spec.yaml", spec)
    write_text(
        pkg / "benchmark_card.md",
        f"""# {bid} / {VERSION}

- 日期：{DATE}。Agent A 数据侧候选包。`protocol_id={PROTOCOL_ID}`。
- **decision：提案 / 未验证。** `task_eligible=false`。`accepted_benchmark=false`。`scope=data`。
- 不是 S10 面板，不是 S11 原生运行，不是 S13 封存。不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。

## 它回答什么

来源内 TP53 D16 A549 sensor 文库：B2 匹配终点精准编辑预测（分层 unfiltered / backsub），以及 B1 固定构建选优的**候选版本**（资格仍为需确定性恢复）。

## 覆盖来源与背景

- 研究族 `SF.TP53.GOULD2024`，文库 `LIB.TP53.SENSOR_D16`。
- 背景：A549 × D16 × 未加 Nutlin。单基因，不支持全基因组代表性。
- 三个重复 R1/R2/R3 **分开**，不池化成一个准确率。
- unfiltered 与 backsub 用同一 `measurement_id` 的关系边连接，不是独立训练/查询对，不升格 B1。

## 标签如何成立

- `aligned = WT + correct + byproduct`（本包复算失败行数见 audits）。
- `corr_perc = 100 * correct / aligned`；aligned=0 标 `undefined_no_coverage` / `BLK.TP53.ZERO`，与 Feat8 处理后 0（`AMB.DP.ZERO`）分列。
- backsub = `max(0, corr−plasmid)`，不是 `(p−b)/(1−b)`。质粒只作减数。
- `peg_0` 不是实测零。

## 组键

`(WT_sensor, CorrectEdit_sensor)` × A549 × D16 × 同一终点合同。`construct_id` 不含 PBS/RTT。R175H 有 {n_r175_ce} 个 CE sensor，不按变异名池化。

普查（独立观察，**不是**已验收 N）：construct {n_construct}；≥2 peg {n_ge2}（3740 线索）；R1 aligned>0 且 ≥2 {n_ge2_aligned}（3054 线索）；≥2 重复 aligned≥100 的设计键 {n_12445}（12445 线索）。

## 必要输入

60 nt `WT_sensor` / `CorrectEdit_sensor`、spacer、PBS、RTT、Gould 表方向规则恢复的 `PBS_RTT_5to3`。DeepPrime 74 nt 入口 `required_missing`（不是数据缺失）。禁止 hg38 补侧翼。禁止把公共 Tm 写入替换原生 Tm。`batch_corrected: false`。

## 划分与暴露

角色一律 `development_candidate_not_sealed`。未封查询。禁止 unfiltered/backsub 一个进训练一个进最终查询。禁止随机行划分冒充新位点未见。无合法支持（显式 `no_support` 行）。

## 不可比较

不得与 Feat8 / Diverse 百分数共同 MAE。不得把 backsub 当新湿实验。不得把 74 nt 启发式当 WT74。

## 例行核回

`obs.TP53.D16.R1.unfiltered.peg_2`：aligned=1431，correct=23，corr_perc≈1.607。该观测可被 B1 与 B2 共享，不复制成两次独立实验。命中={peg2_hit}。
""",
    )

    stats["tp53"] = {
        "benchmark_id": bid,
        "n_task_manifest": int(len(task_manifest)),
        "n_model_inputs": int(len(model_inputs)),
        "n_sealed_truth": int(len(sealed)),
        "n_eligibility": int(len(eligibility)),
        "n_split_manifest": int(len(split)),
        "n_support_manifest": int(len(support)),
        "n_lineage": int(len(lineage)),
        "peg2_hit": bool(peg2_hit),
        "peg2_aligned": int(peg2.aligned),
        "peg2_correct": int(peg2.correct_edit),
        "peg2_corr": float(peg2.corr_perc_recomputed),
        "aligned0": aligned0,
        "ident_fail": ident_fail,
        "byprod_fail": byprod_fail,
        "backsub_fail": backsub_fail,
        "counts_fail": counts_fail,
        "n_construct": n_construct,
        "n_ge2": n_ge2,
        "n_ge2_aligned": n_ge2_aligned,
        "n_12445": n_12445,
        "n_r175_ce": n_r175_ce,
        "n_unf_not_design": n_unf_not_design,
        "plus_ok": plus_ok,
        "n_plus": n_plus,
        "minus_ok": minus_ok,
        "n_minus": n_minus,
        "scope_values": sorted(eligibility["scope"].unique().tolist()),
        "task_eligible_any_true": bool(eligibility.task_eligible.any() or task_manifest.task_eligible.any()),
        "accepted_any_true": bool(eligibility.accepted_benchmark.any()),
        "fit_executed_any_true": False,
        "model_inputs_cols": list(model_inputs.columns),
    }
    # stash frames needed for E1
    stats["_tp53_obs"] = obs
    stats["_tp53_design"] = design_keep
    return stats


# ---------------------------------------------------------------------------
# MinsePIE INS
# ---------------------------------------------------------------------------

def build_minsepie(stats: dict) -> dict:
    bid = "BM.S09.cand.INS.MinsePIE"
    pkg = DRAFT / "packages" / bid / VERSION
    audits = pkg / "audits"

    res_path = SRC / "minsepie_results.tsv"
    scr_path = SRC / "minsepie_screendata.csv"
    res_hash = sha256_file(res_path)
    scr_hash = sha256_file(scr_path)
    res = pd.read_csv(res_path, sep="\t")
    scr = pd.read_csv(scr_path)

    def prep(df, view, asset, endpoint, path_rel):
        out = df.copy()
        out["view"] = view
        out["source_asset_id"] = asset
        out["endpoint_contract_id"] = endpoint
        out["source_path_readonly"] = path_rel
        key = (
            out["name"].astype(str)
            + "|"
            + out["insertion"].astype(str)
            + "|"
            + out["experiment"].astype(str)
        )
        out["row_hash"] = [sha16(x) for x in key]
        out["observation_id"] = "obs.MINSEPIE." + view + "." + out["row_hash"]
        out["design_id"] = "des.SF.MINSEPIE.KOEPPEL2023." + out["row_hash"]
        out["candidate_id"] = "cand.SF.MINSEPIE.KOEPPEL2023." + out["row_hash"]
        out["construct_id"] = "con.MINSEPIE." + out["target"].astype(str) + "." + out["insertion"].astype(str)
        out["context_id"] = "ctx.MINSEPIE." + out["experiment"].astype(str)
        out["measurement_id"] = "meas.MINSEPIE." + view + "." + out["experiment"].astype(str)
        out["group_key"] = key
        out["cell_line_is_rc"] = out.get("cell_line", pd.Series([pd.NA] * len(out))).astype("string").str.contains("rc", na=False) if "cell_line" in out.columns else False
        if "cell_line" in out.columns:
            out["cell_line_note"] = np.where(
                out["cell_line"].astype("string").eq("rc"),
                "cell_line=rc 是对照方向，不是细胞系",
                "",
            )
        else:
            out["cell_line_note"] = ""
            out["cell_line"] = pd.NA
        mean3 = (out["percIns_R1"] + out["percIns_R2"] + out["percIns_R3"]) / 3.0
        out["percIns_equals_arith_mean"] = np.isclose(out["percIns"].astype(float), mean3.astype(float), rtol=0, atol=1e-9)
        out["standardized_label_status"] = "bridge_unfitted_members_not_recovered"
        out["percIns_z_written"] = False
        out["affine_to_absolute_rate"] = False
        out["renamed_to_B1_or_B2"] = False
        out["multiplier_frozen"] = False
        out["fit_executed"] = False
        out["batch_corrected"] = False
        return out

    res_p = prep(res, "results", "A.CACHE.040", "EC.MINSEPIE.RESULTS.percIns.v0", "可行性审计/原始资料/minsepie_results.tsv")
    scr_p = prep(scr, "screendata", "A.CACHE.041", "EC.MINSEPIE.SCREENDATA.percIns.v0", "可行性审计/原始资料/minsepie_screendata.csv")
    both = pd.concat([res_p, scr_p], ignore_index=True, sort=False)

    n_res = int(len(res_p))
    n_scr = int(len(scr_p))
    n_res_exp = int(res_p.experiment.nunique())
    n_scr_exp = int(scr_p.experiment.nunique())
    n_res_tgt = int(res_p.target.nunique())
    n_scr_tgt = int(scr_p.target.nunique())
    n_res_neq_mean = int((~res_p.percIns_equals_arith_mean).sum())
    fancf = res_p[res_p.experiment.eq("FANCF_293T_PE2_3")]
    n_fancf_ins = int(fancf.insertion.nunique())

    # do not estimate multipliers; record PE2_6 as unrecovered fit-member clue
    pe26 = ["CLYBL_293T_PE2_6", "EMX1_293T_PE2_6", "FANCF_293T_PE2_6", "HEK3_293T_PE2_6"]

    sealed = pd.DataFrame(
        {
            "observation_id": both.observation_id,
            "measurement_id": both.measurement_id,
            "design_id": both.design_id,
            "candidate_id": both.candidate_id,
            "construct_id": both.construct_id,
            "context_id": both.context_id,
            "name": both["name"],
            "insertion": both["insertion"],
            "target": both["target"],
            "experiment": both["experiment"],
            "view": both["view"],
            "endpoint_contract_id": both.endpoint_contract_id,
            "percIns_native": both["percIns"],
            "percIns_R1": both["percIns_R1"],
            "percIns_R2": both["percIns_R2"],
            "percIns_R3": both["percIns_R3"],
            "label_state": "relative_abundance_native",
            "scientific_unit": "relative_insertion_abundance_not_absolute_edit_rate",
            "block_id": "BLK.MINSEPIE.B2",
            "standardized_label_status": "bridge_unfitted_members_not_recovered",
            "percIns_z_written": False,
            "affine_to_absolute_rate": False,
            "renamed_to_B1_or_B2": False,
            "multiplier_frozen": False,
            "fit_executed": False,
            "batch_corrected": False,
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "source_family_id": "SF.MINSEPIE.KOEPPEL2023",
            "row_counts_must_not_be_added_across_views": True,
        }
    )

    model_inputs = pd.DataFrame(
        {
            "request_id": "req.data." + bid + ".v0.INS." + both["view"] + "." + both["row_hash"],
            "scientific_task_id": "S01.ST.INS.relative_insertion_abundance",
            "task_spec_id": "S05.TS.INS.relative_insertion_abundance",
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "protocol_id": PROTOCOL_ID,
            "design_id": both.design_id,
            "candidate_id": both.candidate_id,
            "construct_id": both.construct_id,
            "context_id": both.context_id,
            "endpoint_contract_id": both.endpoint_contract_id,
            "input_view_id": "I.L1.EP.MINSEPIE",
            "name": both["name"],
            "insertion": both["insertion"],
            "target": both["target"],
            "experiment": both["experiment"],
            "cell_line": both["cell_line"] if "cell_line" in both.columns else pd.NA,
            "HA": both["HA"] if "HA" in both.columns else pd.NA,
            "PBS": both["PBS"] if "PBS" in both.columns else pd.NA,
            "spacer": both["spacer"] if "spacer" in both.columns else pd.NA,
            "view": both["view"],
            "model_variant_id": pd.NA,
            "batch_corrected": False,
            "public_Tm_injected": False,
            "deepprime_wt74_status": "not_applicable",
            "information_budget": "zero_query_labels",
            "track": "unassigned_data_scope",
            "request_kind": "ins_relative_insertion",
        }
    )
    # ensure no percIns in inputs
    bad = [c for c in model_inputs.columns if "perc" in c.lower() or "ins_r" in c.lower()]
    assert not bad, bad

    task_manifest = pd.DataFrame(
        {
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "scientific_task_id": "S01.ST.INS.relative_insertion_abundance",
            "task_spec_id": "S05.TS.INS.relative_insertion_abundance",
            "co_type_version": "CO.relative_insertion.v1",
            "request_id": model_inputs["request_id"],
            "observation_id": both.observation_id,
            "measurement_id": both.measurement_id,
            "design_id": both.design_id,
            "candidate_id": both.candidate_id,
            "decision_unit_id": "du.MINSEPIE." + both["group_key"].map(lambda s: sha16(s)),
            "construct_id": both.construct_id,
            "context_id": both.context_id,
            "endpoint_contract_id": both.endpoint_contract_id,
            "replicate_id": "source_has_R1R2R3_columns_not_pooled_here",
            "processing_version": both["view"],
            "relationship_kind": "ins_native_percIns_observation",
            "n_candidates_in_group": pd.NA,
            "shared_with_other_task": False,
            "task_eligible": False,
            "accepted_benchmark": False,
            "model_variant_id": pd.NA,
            "scope": "data",
            "batch_corrected": False,
            "not_B1": True,
            "not_B2": True,
        }
    )

    eligibility = pd.concat(
        [
            pd.DataFrame(
                {
                    "eligibility_row_id": "EL.MP.RES.INS.NATIVE." + res_p.observation_id,
                    "eligibility_id": "EL.MP.RES.INS.NATIVE",
                    "scope": "data",
                    "scientific_task_id": "S01.ST.INS.relative_insertion_abundance",
                    "task_spec_id": "S05.TS.INS.relative_insertion_abundance",
                    "object_kind": "observation",
                    "object_id": res_p.observation_id,
                    "observation_id": res_p.observation_id,
                    "decision_unit_id": pd.NA,
                    "design_id": res_p.design_id,
                    "match_state": "可直接纳入",
                    "task_eligible": False,
                    "accepted_benchmark": False,
                    "model_variant_id": pd.NA,
                    "endpoint_contract_id": "EC.MINSEPIE.RESULTS.percIns.v0",
                    "primary_blocker": "none_eligibility_is_not_acceptance",
                    "s06_row": "EL.MP.RES.INS.NATIVE",
                    "panel_id": PANEL_ID,
                    "protocol_id": PROTOCOL_ID,
                    "benchmark_id": bid,
                    "fit_executed": False,
                    "batch_corrected": False,
                    "note": "仅原生 percIns。可直接纳入≠已验收。不得与 screendata 行数相加。",
                }
            ),
            pd.DataFrame(
                {
                    "eligibility_row_id": "EL.MP.SCR.INS.NATIVE." + scr_p.observation_id,
                    "eligibility_id": "EL.MP.SCR.INS.NATIVE",
                    "scope": "data",
                    "scientific_task_id": "S01.ST.INS.relative_insertion_abundance",
                    "task_spec_id": "S05.TS.INS.relative_insertion_abundance",
                    "object_kind": "observation",
                    "object_id": scr_p.observation_id,
                    "observation_id": scr_p.observation_id,
                    "decision_unit_id": pd.NA,
                    "design_id": scr_p.design_id,
                    "match_state": "可直接纳入",
                    "task_eligible": False,
                    "accepted_benchmark": False,
                    "model_variant_id": pd.NA,
                    "endpoint_contract_id": "EC.MINSEPIE.SCREENDATA.percIns.v0",
                    "primary_blocker": "none_eligibility_is_not_acceptance",
                    "s06_row": "EL.MP.SCR.INS.NATIVE",
                    "panel_id": PANEL_ID,
                    "protocol_id": PROTOCOL_ID,
                    "benchmark_id": bid,
                    "fit_executed": False,
                    "batch_corrected": False,
                    "note": "screendata 原生 percIns。与 results 分别建账。",
                }
            ),
            pd.DataFrame(
                {
                    "eligibility_row_id": ["EL.MP.RES.INS.STD.package", "EL.MP.SCR.INS.STD.package"],
                    "eligibility_id": ["EL.MP.RES.INS.STD", "EL.MP.SCR.INS.STD"],
                    "scope": ["data", "data"],
                    "scientific_task_id": ["S01.ST.INS.relative_insertion_abundance"] * 2,
                    "task_spec_id": ["S05.TS.INS.relative_insertion_abundance"] * 2,
                    "object_kind": ["standardized_label_view", "standardized_label_view"],
                    "object_id": ["std.MINSEPIE.results", "std.MINSEPIE.screendata"],
                    "observation_id": [pd.NA, pd.NA],
                    "decision_unit_id": [pd.NA, pd.NA],
                    "design_id": [pd.NA, pd.NA],
                    "match_state": ["需桥接或补件", "需桥接或补件"],
                    "task_eligible": [False, False],
                    "accepted_benchmark": [False, False],
                    "model_variant_id": [pd.NA, pd.NA],
                    "endpoint_contract_id": ["EC.MINSEPIE.RESULTS.percIns.v0", "EC.MINSEPIE.SCREENDATA.percIns.v0"],
                    "primary_blocker": ["REQ.R2.NECESSARY_FACTS", "REQ.R2.NECESSARY_FACTS"],
                    "s06_row": ["EL.MP.RES.INS.STD", "EL.MP.SCR.INS.STD"],
                    "panel_id": [PANEL_ID, PANEL_ID],
                    "protocol_id": [PROTOCOL_ID, PROTOCOL_ID],
                    "benchmark_id": [bid, bid],
                    "fit_executed": [False, False],
                    "batch_corrected": [False, False],
                    "note": [
                        "标准化/缩放标签未拟合。拟合成员未找回。不冻乘数。不自己估乘数。",
                        "标准化/缩放标签未拟合。拟合成员未找回。不冻乘数。不自己估乘数。",
                    ],
                }
            ),
        ],
        ignore_index=True,
    )

    split = pd.DataFrame(
        {
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "benchmark_version": VERSION,
            "panel_id": PANEL_ID,
            "object_kind": "observation",
            "object_id": both.observation_id,
            "observation_id": both.observation_id,
            "design_id": both.design_id,
            "measurement_id": both.measurement_id,
            "processing_version": both["view"],
            "replicate_id": pd.NA,
            "split_role": "development_candidate_not_sealed",
            "exposure_status": "unknown",
            "final_query_sealed": False,
            "isolation_rule_ids": "AR.SAME_MEASUREMENT;ISO.NO_INDEPENDENT_TQ",
            "counterpart_observation_id": pd.NA,
            "unfiltered_backsub_independent_tq_forbidden": False,
            "replicates_travel_together": True,
            "random_row_split_used": False,
            "datasail_run": False,
            "fit_executed": False,
            "batch_corrected": False,
            "model_variant_id": pd.NA,
            "note": "results 与 screendata 不得相加后当样本量，也不得互相当独立训练/查询。桥接拟合成员未找回，不进入 bridge_fit_members。",
        }
    )
    support = support_no_support_row(
        bid,
        "S01.ST.B4.fixed_support_information_budget",
        "S05.TS.B4.fixed_support_information_budget",
        "EC.MINSEPIE.RESULTS.percIns.v0",
    )
    lineage = pd.DataFrame(
        {
            "lineage_id": "lin." + both.observation_id,
            "observation_id": both.observation_id,
            "source_asset_id": both.source_asset_id,
            "source_path_readonly": both.source_path_readonly,
            "native_key_field": "name|insertion|experiment",
            "native_key_value": both["group_key"],
            "transform_activity_id": "ACT.MINSEPIE.parse_native_percIns",
            "parent_observation_id": pd.NA,
            "formula_id": "none_relative_abundance_not_requantified_to_B2",
            "plasmid_subtractor_asset_id": pd.NA,
            "design_asset_id": pd.NA,
            "protocol_id": PROTOCOL_ID,
            "benchmark_id": bid,
            "copied_source_into_package": False,
        }
    )
    quantity = pd.DataFrame(
        [
            {"step": "results_rows", "n": n_res, "not_accepted_N": True, "note": "禁止与 screendata 相加"},
            {"step": "screendata_rows", "n": n_scr, "not_accepted_N": True, "note": "禁止与 results 相加"},
            {"step": "results_plus_screendata_FORBIDDEN", "n": None, "not_accepted_N": True, "note": f"不得写成 {n_res}+{n_scr}"},
            {"step": "results_experiments", "n": n_res_exp, "not_accepted_N": True, "note": "32 线索"},
            {"step": "screendata_experiments", "n": n_scr_exp, "not_accepted_N": True, "note": "12 线索"},
            {"step": "results_targets", "n": n_res_tgt, "not_accepted_N": True, "note": "14 名，不是基因组位点"},
            {"step": "screendata_targets", "n": n_scr_tgt, "not_accepted_N": True, "note": "4"},
            {"step": "results_percIns_ne_mean3", "n": n_res_neq_mean, "not_accepted_N": True,
             "note": "处理历史；缩放实验在压力集；本步不估乘数"},
            {"step": "FANCF_293T_PE2_3_unique_insertions", "n": n_fancf_ins, "not_accepted_N": True,
             "note": "2529 线索；同名 Gly4 可对应不同产物"},
            {"step": "pe2_6_experiments_unrecovered_fit_members", "n": 4, "not_accepted_N": True,
             "note": ",".join(pe26) + "；S04 曾观察固定乘数，本步不找回、不冻结、不重估"},
        ]
    )
    exclusions = pd.DataFrame(
        [
            {"exclusion_id": "EX.MP.NO_B1_B2", "action": "hard_limit", "reason": "percIns ≠ 绝对效率/固定产物选优"},
            {"exclusion_id": "EX.MP.NO_ADD_VIEWS", "action": "keep_separate_ledgers", "reason": "results 与 screendata 行数禁止相加"},
            {"exclusion_id": "EX.MP.NO_FIT_Z", "action": "unfitted", "reason": "percIns_z / 缩放未拟合"},
            {"exclusion_id": "EX.MP.NO_AFFINE", "action": "forbidden", "reason": "不仿射进绝对率"},
        ]
    )
    write_parquet(pkg / "task_manifest.parquet", task_manifest)
    write_parquet(pkg / "model_inputs.parquet", model_inputs)
    write_parquet(pkg / "sealed_truth.parquet", sealed)
    write_parquet(pkg / "eligibility.parquet", eligibility)
    write_parquet(pkg / "split_manifest.parquet", split)
    write_parquet(pkg / "support_manifest.parquet", support)
    write_parquet(pkg / "lineage.parquet", lineage)
    write_parquet(audits / "quantity_chain.parquet", quantity)
    write_parquet(audits / "exclusion_list.parquet", exclusions)
    write_parquet(
        audits / "source_asset_hashes.parquet",
        pd.DataFrame(
            [
                {"source_asset_id": "A.CACHE.040", "file": "minsepie_results.tsv", "sha256": res_hash[0], "bytes": res_hash[1]},
                {"source_asset_id": "A.CACHE.041", "file": "minsepie_screendata.csv", "sha256": scr_hash[0], "bytes": scr_hash[1]},
            ]
        ),
    )
    write_text(
        pkg / "benchmark_spec.yaml",
        f"""# {bid} / {VERSION}
meta:
  benchmark_id: {bid}
  version: {VERSION}
  protocol_id: {PROTOCOL_ID}
  panel_id: {PANEL_ID}
  scope: data
  model_variant_id: null
  task_eligible: false
  accepted_benchmark: false
  decision: 提案
  verification_status: 未验证
  fit_executed: false
  batch_corrected: false
  scientific_task_id: S01.ST.INS.relative_insertion_abundance
  not_B1: true
  not_B2: true
  do_not_add_results_and_screendata: true
  multiplier_frozen: false
  percIns_z_written: false
""",
    )
    write_text(
        pkg / "benchmark_card.md",
        f"""# {bid} / {VERSION}

- 日期：{DATE}。Agent A。`protocol_id={PROTOCOL_ID}`。
- **decision：提案 / 未验证。** 只挂 `S01.ST.INS.relative_insertion_abundance`。原生 percIns。不改名为 B1/B2。不仿射进绝对率。不冻乘数。不拟合 z。

## 分别建账

- results：{n_res} 行（独立观察，非已验收 N），实验名 {n_res_exp}，靶点名 {n_res_tgt}。
- screendata：{n_scr} 行，实验名 {n_scr_exp}，靶点名 {n_scr_tgt}。
- **禁止相加**后当样本量。

标准化标签仍是「需桥接或补件」且 `fit_executed=false`。四个 `*_PE2_6` 实验只记录为未找回拟合成员，不重估乘数。
""",
    )
    stats["minsepie"] = {
        "benchmark_id": bid,
        "n_task_manifest": int(len(task_manifest)),
        "n_model_inputs": int(len(model_inputs)),
        "n_sealed_truth": int(len(sealed)),
        "n_eligibility": int(len(eligibility)),
        "n_split_manifest": int(len(split)),
        "n_support_manifest": int(len(support)),
        "n_lineage": int(len(lineage)),
        "n_res": n_res,
        "n_scr": n_scr,
        "n_res_neq_mean": n_res_neq_mean,
        "n_fancf_ins": n_fancf_ins,
        "scope_values": sorted(eligibility["scope"].unique().tolist()),
        "task_eligible_any_true": bool(eligibility.task_eligible.any()),
        "model_inputs_cols": list(model_inputs.columns),
    }
    stats["_minsepie_res"] = res_p
    stats["_minsepie_scr"] = scr_p
    return stats


# ---------------------------------------------------------------------------
# Diverse B1 block package
# ---------------------------------------------------------------------------

def build_diverse_block(stats: dict, feat8: dict) -> dict:
    bid = "BM.S09.cand.Diverse.B1"
    pkg = DRAFT / "packages" / bid / VERSION
    audits = pkg / "audits"
    xlsx_sup = SRC / "pridict2_supplement.xlsx"
    xlsx_spl = SRC / "pridict2_diverse_splits.xlsx"
    sup_hash = sha256_file(xlsx_sup)
    spl_hash = sha256_file(xlsx_spl)
    # DO NOT read sheets / export 288793 sequences / copy xlsx

    block_note = (
        "保守完整窗口多候选组为 0（S04/S05/S06 独立观察，本步不重解析大表）。"
        "该窗选优指标与随机闭式都无定义。不得放宽侧翼凑组。"
        "B2 单 barcode 与 B3 轴未在本步重解析；S06 观察仍有效；不是已验收 N。"
        "不得把 B3 写成细胞净效应已证明。HEK 与 K562 可带背景堆叠为不同 observation，不得合并或校正掉细胞。"
    )
    core = dict(
        protocol_id=PROTOCOL_ID,
        benchmark_id=bid,
        benchmark_version=VERSION,
        panel_id=PANEL_ID,
        task_eligible=False,
        accepted_benchmark=False,
        model_variant_id=pd.NA,
        scope="data",
        batch_corrected=False,
        fit_executed=False,
        random_row_split_used=False,
        datasail_run=False,
        reparsed_large_table_this_step=False,
    )
    task_manifest = pd.DataFrame(
        [
            {
                **core,
                "scientific_task_id": "S01.ST.B1.exact_edit_candidate_selection",
                "task_spec_id": "S05.TS.B1.exact_edit_candidate_selection",
                "co_type_version": "CO.fixed_edit_candidate_group.v1",
                "request_id": f"req.data.{bid}.v0.B1.BLOCKED",
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "measurement_id": "meas.P2.diverse.not_reparsed",
                "design_id": "des.P2.diverse.B1.blocked",
                "candidate_id": "cand.P2.diverse.B1.blocked",
                "decision_unit_id": "du.P2.diverse.full_window.undefined",
                "construct_id": "con.P2.diverse.full_window.no_multicandidate_group",
                "context_id": "ctx.P2.diverse.blocked",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "replicate_id": pd.NA,
                "processing_version": "not_reparsed",
                "relationship_kind": "explicit_block_row",
                "n_candidates_in_group": 0,
                "n_groups_ge2_conservative_full_window": 0,
                "metric_defined": False,
                "random_closed_form_defined": False,
                "shared_with_other_task": False,
                "note": block_note,
            }
        ]
    )
    model_inputs = pd.DataFrame(
        [
            {
                **core,
                "request_id": f"req.data.{bid}.v0.B1.BLOCKED",
                "scientific_task_id": "S01.ST.B1.exact_edit_candidate_selection",
                "task_spec_id": "S05.TS.B1.exact_edit_candidate_selection",
                "design_id": "des.P2.diverse.B1.blocked",
                "candidate_id": "cand.P2.diverse.B1.blocked",
                "construct_id": "con.P2.diverse.full_window.no_multicandidate_group",
                "decision_unit_id": "du.P2.diverse.full_window.undefined",
                "context_id": "ctx.P2.diverse.blocked",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "input_view_id": "I.L1.GROUP.DIVERSE",
                "wide_initial_target": pd.NA,
                "spacer": pd.NA,
                "PBS": pd.NA,
                "RTT": pd.NA,
                "deepprime_wt74_status": "not_applicable_this_block",
                "heuristic_74nt_written": False,
                "public_Tm_injected": False,
                "sequences_exported_from_xlsx": False,
                "request_kind": "explicit_block_row",
                "information_budget": "zero_query_labels",
                "track": "unassigned_data_scope",
                "note": "阻断包：无合法多候选组输入。未从 xlsx 导出序列。",
            }
        ]
    )
    sealed_truth = pd.DataFrame(
        [
            {
                **core,
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "measurement_id": "meas.P2.diverse.not_reparsed",
                "design_id": "des.P2.diverse.B1.blocked",
                "peg_id": pd.NA,
                "replicate_id": pd.NA,
                "processing_version": "not_reparsed",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "label_state": "undefined_no_multicandidate_group",
                "block_id": "BLK.DIVERSE.B1.FULLWIN",
                "n_groups_ge2": 0,
                "metric_defined": False,
                "truth_materialized": False,
                "note": "显式阻断真值行。不是空文件。未重解析补表。",
            }
        ]
    )
    eligibility = pd.DataFrame(
        [
            {
                **core,
                "eligibility_row_id": "EL.P2.DIV.B1.block",
                "eligibility_id": "EL.P2.DIV.B1",
                "scientific_task_id": "S01.ST.B1.exact_edit_candidate_selection",
                "task_spec_id": "S05.TS.B1.exact_edit_candidate_selection",
                "object_kind": "decision_unit_window",
                "object_id": "du.P2.diverse.full_window.undefined",
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "decision_unit_id": "du.P2.diverse.full_window.undefined",
                "design_id": pd.NA,
                "match_state": "当前不合格",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "primary_blocker": "REQ.R4.QUALIFIED_UNITS",
                "s06_row": "EL.P2.DIV.B1",
                "note": "硬限制，不是缺下载，不是工程缺口。不得放宽侧翼。",
            },
            {
                **core,
                "eligibility_row_id": "EL.P2.DIV.B2.not_reparsed",
                "eligibility_id": "EL.P2.DIV.B2",
                "scientific_task_id": "S01.ST.B2.matched_endpoint_precise_edit_prediction",
                "task_spec_id": "S05.TS.B2.matched_endpoint_precise_edit_prediction",
                "object_kind": "source_task_contract",
                "object_id": "EL.P2.DIV.B2",
                "observation_id": pd.NA,
                "decision_unit_id": pd.NA,
                "design_id": pd.NA,
                "match_state": "可直接纳入",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "primary_blocker": "none_eligibility_is_not_acceptance",
                "s06_row": "EL.P2.DIV.B2",
                "note": "未在本步重解析大表；S06 观察仍有效；不是已验收 N。不依赖 B1 组池。",
            },
            {
                **core,
                "eligibility_row_id": "EL.P2.DIV.B3.not_reparsed",
                "eligibility_id": "EL.P2.DIV.B3",
                "scientific_task_id": "S01.ST.B3.cross_cell_editor_source_regime",
                "task_spec_id": "S05.TS.B3.cross_cell_editor_source_regime",
                "object_kind": "source_task_contract",
                "object_id": "EL.P2.DIV.B3",
                "observation_id": pd.NA,
                "decision_unit_id": pd.NA,
                "design_id": pd.NA,
                "match_state": "可直接纳入",
                "endpoint_contract_id": "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
                "primary_blocker": "none_eligibility_is_not_acceptance",
                "s06_row": "EL.P2.DIV.B3",
                "note": "轴可登记，不是净效应已证明。未在本步重解析；S06 观察仍有效；不是已验收 N。HEK 与 K562 不得合并成一次观测，也不得校正掉细胞。",
            },
        ]
    )
    split = pd.DataFrame(
        [
            {
                **core,
                "object_kind": "blocked_window",
                "object_id": "du.P2.diverse.full_window.undefined",
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "design_id": pd.NA,
                "measurement_id": "meas.P2.diverse.not_reparsed",
                "processing_version": "not_reparsed",
                "replicate_id": pd.NA,
                "split_role": "development_candidate_not_sealed",
                "exposure_status": "unknown",
                "final_query_sealed": False,
                "isolation_rule_ids": "ISO.NO_INDEPENDENT_TQ",
                "counterpart_observation_id": pd.NA,
                "unfiltered_backsub_independent_tq_forbidden": False,
                "replicates_travel_together": True,
                "note": "无合法 B1 成员可划入训练或查询。不随机划行。",
            }
        ]
    )
    support = support_no_support_row(
        bid,
        "S01.ST.B4.fixed_support_information_budget",
        "S05.TS.B4.fixed_support_information_budget",
        "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
    )
    lineage = pd.DataFrame(
        [
            {
                "lineage_id": "lin.A.CACHE.026.hash_only",
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "source_asset_id": "A.CACHE.026",
                "source_path_readonly": "可行性审计/原始资料/pridict2_supplement.xlsx",
                "native_key_field": "hash_only",
                "native_key_value": sup_hash[0],
                "transform_activity_id": "ACT.P2.register_hash_no_sheet_parse",
                "parent_observation_id": pd.NA,
                "formula_id": "none",
                "plasmid_subtractor_asset_id": pd.NA,
                "design_asset_id": pd.NA,
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": bid,
                "copied_source_into_package": False,
                "bytes": sup_hash[1],
            },
            {
                "lineage_id": "lin.A.CACHE.025.hash_only",
                "observation_id": "obs.P2.diverse.B1.blocked_full_window",
                "source_asset_id": "A.CACHE.025",
                "source_path_readonly": "可行性审计/原始资料/pridict2_diverse_splits.xlsx",
                "native_key_field": "hash_only",
                "native_key_value": spl_hash[0],
                "transform_activity_id": "ACT.P2.register_hash_no_sheet_parse",
                "parent_observation_id": pd.NA,
                "formula_id": "none",
                "plasmid_subtractor_asset_id": pd.NA,
                "design_asset_id": pd.NA,
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": bid,
                "copied_source_into_package": False,
                "bytes": spl_hash[1],
            },
            {
                "lineage_id": "lin.A.CACHE.009.hash_only_not_this_package_body",
                "observation_id": pd.NA,
                "source_asset_id": "A.CACHE.009",
                "source_path_readonly": "可行性审计/原始资料/dp_DeepPrime_dataset_final_Feat8.csv",
                "native_key_field": "hash_only",
                "native_key_value": feat8["sha256"],
                "transform_activity_id": "ACT.DP.register_feat8_hash_no_row_export",
                "parent_observation_id": pd.NA,
                "formula_id": "none",
                "plasmid_subtractor_asset_id": pd.NA,
                "design_asset_id": pd.NA,
                "protocol_id": PROTOCOL_ID,
                "benchmark_id": bid,
                "copied_source_into_package": False,
                "bytes": feat8["bytes"],
                "note": "Feat8 只登记哈希。本阻断包不导出 ClinVar 行。来源内 B2/R0 资格词仍是 S06 可直接纳入，当作 PRIDICT2 新监督仍当前不合格。",
            },
        ]
    )
    quantity = pd.DataFrame(
        [
            {"step": "conservative_full_window_groups_ge2", "n": 0, "not_accepted_N": True,
             "note": "S04 观察 29767 完整窗对全部唯一；本步不重解析"},
            {"step": "xlsx_sheets_reparsed_this_step", "n": 0, "not_accepted_N": True, "note": "只登记哈希"},
            {"step": "feat8_rows_exported", "n": 0, "not_accepted_N": True, "note": "禁止整表再导出"},
        ]
    )
    exclusions = pd.DataFrame(
        [
            {"exclusion_id": "EX.DIV.B1.FULLWIN", "action": "block_package", "reason": "0 多候选组；指标无定义"},
            {"exclusion_id": "EX.DIV.NO_RELAX_FLANK", "action": "forbidden", "reason": "不得放宽侧翼凑组"},
            {"exclusion_id": "EX.DIV.NO_CELL_CORRECTION", "action": "forbidden", "reason": "禁止校正掉 HEK/K562"},
        ]
    )
    write_parquet(pkg / "task_manifest.parquet", task_manifest)
    write_parquet(pkg / "model_inputs.parquet", model_inputs)
    write_parquet(pkg / "sealed_truth.parquet", sealed_truth)
    write_parquet(pkg / "eligibility.parquet", eligibility)
    write_parquet(pkg / "split_manifest.parquet", split)
    write_parquet(pkg / "support_manifest.parquet", support)
    write_parquet(pkg / "lineage.parquet", lineage)
    write_parquet(audits / "quantity_chain.parquet", quantity)
    write_parquet(audits / "exclusion_list.parquet", exclusions)
    write_text(
        pkg / "benchmark_spec.yaml",
        f"""# {bid} / {VERSION} 阻断包
meta:
  benchmark_id: {bid}
  version: {VERSION}
  protocol_id: {PROTOCOL_ID}
  panel_id: {PANEL_ID}
  scope: data
  task_eligible: false
  accepted_benchmark: false
  decision: 提案
  verification_status: 未验证
  package_kind: explicit_block
  n_groups_ge2: 0
  metric_defined: false
  reparsed_xlsx: false
  fit_executed: false
  batch_corrected: false
""",
    )
    write_text(
        pkg / "benchmark_card.md",
        f"""# {bid} / {VERSION}（阻断包）

- 日期：{DATE}。Agent A。`protocol_id={PROTOCOL_ID}`。
- **decision：提案 / 未验证。** 七表均为显式阻断行，不是空文件冒充合同。

{block_note}

Feat8 sha256=`{feat8["sha256"]}` bytes={feat8["bytes"]}（已核，未复制进草稿，未导出 288793 行）。
pridict2_supplement.xlsx sha256=`{sup_hash[0]}` bytes={sup_hash[1]}（只登记，未解析 sheet）。
pridict2_diverse_splits.xlsx sha256=`{spl_hash[0]}` bytes={spl_hash[1]}。
""",
    )
    stats["diverse"] = {
        "benchmark_id": bid,
        "n_task_manifest": int(len(task_manifest)),
        "n_model_inputs": int(len(model_inputs)),
        "n_sealed_truth": int(len(sealed_truth)),
        "n_eligibility": int(len(eligibility)),
        "n_split_manifest": int(len(split)),
        "n_support_manifest": int(len(support)),
        "n_lineage": int(len(lineage)),
        "xlsx_sup_sha256": sup_hash[0],
        "xlsx_spl_sha256": spl_hash[0],
        "scope_values": sorted(eligibility["scope"].unique().tolist()),
        "task_eligible_any_true": bool(eligibility.task_eligible.any()),
        "model_inputs_cols": list(model_inputs.columns),
    }
    stats["feat8"] = feat8
    return stats


# ---------------------------------------------------------------------------
# E1 / E2
# ---------------------------------------------------------------------------

def run_e1(stats: dict) -> pd.DataFrame:
    design = stats["_tp53_design"]
    obs = stats["_tp53_obs"]
    res = stats["_minsepie_res"]
    dev = set(load_dev_peg_ids())
    assert len(dev) == 24
    assert set(TP53_E1_PROB_PEGS).isdisjoint(dev)

    rows = []
    # required peg_2 routine
    r1 = obs[(obs.peg_id == "peg_2") & (obs.replicate_id == "R1") & (obs.processing == "unfiltered")].iloc[0]
    d2 = design[design.peg_id == "peg_2"].iloc[0]
    rows.append(
        {
            "set": "required_routine",
            "family": "TP53",
            "object": "peg_2",
            "check": "obs.TP53.D16.R1.unfiltered.peg_2 aligned/correct/corr_perc",
            "correct": int(r1.aligned == 1431 and r1.correct_edit == 23 and abs(r1.corr_perc_recomputed - 1.607267645003494) < 1e-12),
            "error": 0,
            "ambiguous": 0,
            "omission": 0,
            "note": f"aligned={int(r1.aligned)} correct={int(r1.correct_edit)} corr={float(r1.corr_perc_recomputed)} strand={d2.PAM_strand} formula_match={bool(d2.pbs_rtt_formula_match)} shared_B1_B2=true not_duplicated_experiment=true",
        }
    )
    # probability TP53 n=16
    n_ok = n_err = 0
    for peg in TP53_E1_PROB_PEGS:
        drow = design[design.peg_id == peg]
        if drow.empty:
            n_err += 1
            continue
        drow = drow.iloc[0]
        ok = bool(drow.pbs_rtt_formula_match) and int(drow.wt_sensor_len) == 60
        n_ok += int(ok)
        n_err += int(not ok)
        o = obs[(obs.peg_id == peg) & (obs.replicate_id == "R1") & (obs.processing == "unfiltered")]
        ident = bool(o.iloc[0].identity_aligned_eq_sum) if len(o) else False
        rows.append(
            {
                "set": "probability",
                "family": "TP53",
                "object": peg,
                "check": "PBS_RTT_formula_and_aligned_identity",
                "correct": int(ok and ident),
                "error": int(not (ok and ident)),
                "ambiguous": 0,
                "omission": 0,
                "note": f"strand={drow.PAM_strand} formula={bool(drow.pbs_rtt_formula_match)} identity={ident} DEV_excluded=true",
            }
        )
    rows.append(
        {
            "set": "probability_summary",
            "family": "TP53",
            "object": "n=16",
            "check": "do_not_pool_with_other_families",
            "correct": n_ok,
            "error": n_err,
            "ambiguous": 0,
            "omission": 0,
            "note": "seed=20260923 冻结名单；零错误≠文库无错；不得与压力集合并成一个准确率",
        }
    )
    # MinsePIE probability
    for name, exp in MINSEPIE_E1_PROB:
        hit = res[(res["name"] == name) & (res["experiment"] == exp)]
        if hit.empty:
            rows.append({"set": "probability", "family": "MinsePIE", "object": f"{name}|{exp}", "check": "percIns_row",
                         "correct": 0, "error": 1, "ambiguous": 0, "omission": 0, "note": "not found"})
            continue
        h = hit.iloc[0]
        eq = bool(h.percIns_equals_arith_mean)
        zero_ok = not (name == "Splice_acceptor_U12" and float(h.percIns) == 0.0 and False)
        # percIns=0 remains relative 0, not B2 measured zero
        rows.append(
            {
                "set": "probability",
                "family": "MinsePIE",
                "object": f"{name}|{exp}",
                "check": "native_percIns_not_renamed_B2",
                "correct": int(eq),
                "error": int(not eq),
                "ambiguous": 0,
                "omission": 0,
                "note": f"percIns={float(h.percIns)} equals_mean={eq} not_B2=true",
            }
        )
    # stress TP53
    for peg, tag in [("peg_0", "zero_aligned"), ("peg_4", "identity_1698"), ("peg_20268", "+INS"), ("peg_20265", "-INS")]:
        drow = design[design.peg_id == peg]
        o = obs[(obs.peg_id == peg) & (obs.replicate_id == "R1") & (obs.processing == "unfiltered")]
        if o.empty:
            rows.append({"set": "stress", "family": "TP53", "object": peg, "check": tag, "correct": 0, "error": 1,
                         "ambiguous": 0, "omission": 0, "note": "missing"})
            continue
        o = o.iloc[0]
        if peg == "peg_0":
            ok = int(o.aligned) == 0 and o.label_state == "undefined_no_coverage"
            rows.append({"set": "stress", "family": "TP53", "object": peg, "check": tag, "correct": int(ok),
                         "error": int(not ok), "ambiguous": 0, "omission": 0,
                         "note": "not measured_zero; WT_perc_backsub=100 is uninformative"})
        elif peg == "peg_4":
            ok = int(o.aligned) == 1698 and int(o.WT) == 1560 and int(o.correct_edit) == 18 and int(o.byproduct_all) == 120
            rows.append({"set": "stress", "family": "TP53", "object": peg, "check": tag, "correct": int(ok),
                         "error": int(not ok), "ambiguous": 0, "omission": 0, "note": "1698=1560+18+120"})
        else:
            ok = bool(drow.iloc[0].pbs_rtt_formula_match)
            rows.append({"set": "stress", "family": "TP53", "object": peg, "check": tag, "correct": int(ok),
                         "error": int(not ok), "ambiguous": 0, "omission": 0, "note": f"strand={drow.iloc[0].PAM_strand}"})
    # MinsePIE stress FANCF_10nt_seqs
    st = res[(res["name"] == "FANCF_10nt_seqs") & (res["experiment"] == "FANCF_293T_PE2_6")]
    if len(st):
        h = st.iloc[0]
        rows.append(
            {
                "set": "stress",
                "family": "MinsePIE",
                "object": "FANCF_10nt_seqs|FANCF_293T_PE2_6",
                "check": "percIns_ne_mean_keep_history",
                "correct": int(not bool(h.percIns_equals_arith_mean)),
                "error": int(bool(h.percIns_equals_arith_mean)),
                "ambiguous": 0,
                "omission": 0,
                "note": "若用均值覆盖会错误恢复；本步保留原生 percIns，不估乘数",
            }
        )
    # PRIDICT2 / Feat8 not reparsed
    for fam, n, note in [
        ("PRIDICT2", 8, "probability n=8 未在本步重解析 xlsx；S04 快照仍有效；不计入本步准确率"),
        ("DeepPrime", 6, "probability n=6 未导出 Feat8 行；只核哈希；不计入本步准确率"),
        ("PRIDICT2", 2, "stress Name/spacer 未重解析；S04 快照仍有效"),
        ("DeepPrime", 1, "stress Feat8 掩码未重解析"),
    ]:
        rows.append(
            {
                "set": "not_reparsed_this_step",
                "family": fam,
                "object": f"n={n}",
                "check": "hash_or_s04_snapshot_only",
                "correct": 0,
                "error": 0,
                "ambiguous": 0,
                "omission": n,
                "note": note,
            }
        )
    e1 = pd.DataFrame(rows)
    e1["pooled_accuracy_forbidden"] = True
    e1["zero_error_is_not_library_error_free"] = True
    e1["DEV_seed7_n24_excluded_from_E1"] = True
    e1["probability_seed"] = "20260923"
    return e1


def run_e2(stats: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "edge_id": "E.DET.TP53.COUNTS_CORRPERC",
                "relation": "可确定对应",
                "fit_executed": False,
                "executed_in_package": True,
                "closed": stats["tp53"]["counts_fail"] == 0 and sum(stats["tp53"]["ident_fail"].values()) == 0,
                "n_fail": stats["tp53"]["counts_fail"],
                "declared_equivalent": False,
                "note": "aligned=WT+correct+byproduct；corr_perc=100*correct/aligned；aligned=0 不闭合为实测零",
            },
            {
                "edge_id": "E.DET.TP53.UNF_BACKSUB",
                "relation": "可确定对应",
                "fit_executed": False,
                "executed_in_package": True,
                "closed": stats["tp53"]["backsub_fail"] == 0,
                "n_fail": stats["tp53"]["backsub_fail"],
                "declared_equivalent": False,
                "note": "max(0,corr−plasmid)；同一测量标签版本，不是新实验，不升格 B1",
            },
            {
                "edge_id": "E.DET.TP53.PLASMID_TERM",
                "relation": "可确定对应",
                "fit_executed": False,
                "executed_in_package": True,
                "closed": True,
                "n_fail": 0,
                "declared_equivalent": False,
                "note": "质粒 corr_perc 作减数；scoring_only；不写入细胞 B2 真值或预测输入",
            },
            {
                "edge_id": "E.BRG.MP.SET1_SET2",
                "relation": "需要桥接",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "拟合成员未找回；不冻乘数；不自己估乘数；不改名为 B2",
            },
            {
                "edge_id": "E.BRG.MP.PERCINS_Z",
                "relation": "需要桥接",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "未写 percIns_z；标准化仍需桥接或补件",
            },
            {
                "edge_id": "E.BRG.P2.S7.REP_ENDO",
                "relation": "需要桥接",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "sheet7 reporter↔内源未拟合。56/56/54 是风险索引，不是已验收对数",
            },
            {
                "edge_id": "E.SEP.FEAT8_D16_DIVERSE",
                "relation": "分别评价",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "Feat8／D16／Diverse 百分数禁止共同 MAE",
            },
            {
                "edge_id": "E.SEP.FOUR_FAMILY_CROSSLAB",
                "relation": "分别评价",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "四族跨实验室确认桥接边仍为 0",
            },
            {
                "edge_id": "E.SEP.HEK_K562",
                "relation": "分别评价",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "可带背景堆叠为不同 observation；不得合并；不得校正掉细胞；不是净效应已证明",
            },
            {
                "edge_id": "E.SEP.CLINVAR_PRIDICT2_SUPERVISION",
                "relation": "分别评价",
                "fit_executed": False,
                "executed_in_package": False,
                "closed": False,
                "n_fail": None,
                "declared_equivalent": False,
                "note": "复用边不是桥接边；Feat8 不导出全表",
            },
        ]
    )


def write_markdown(stats: dict, e1: pd.DataFrame, e2: pd.DataFrame, feat8: dict) -> None:
    tp = stats["tp53"]
    mp = stats["minsepie"]
    dv = stats["diverse"]
    write_text(
        DRAFT / "README.md",
        f"""# S09 Agent A 数据侧候选包草稿

- 日期：**{DATE}**。Agent A。`protocol_id={PROTOCOL_ID}`。
- **decision：提案 / 未验证。** `scope=data`。全部 `task_eligible=false`。`accepted_benchmark=false`。`panel_id=unassigned`。`fit_executed=false`。`batch_corrected=false`。
- 不是 S10 面板，不是 S11 原生运行，不是 S13 封存。不宣称基准已验收、主分析已开放、模型可比较、原生已复现、学习已获益。
- 只写入本目录。未改 S01–S08、四份指南、架构图、可行性审计、baselines、其他成员 workspace。未读 v1.0。未 git commit。未复制 Feat8／FASTQ／xlsx／`.pt/.pkl/.sav`。未下载 SRA。未数值拟合。未跑模型。未跑 DataSAIL。

## 范围

把已冻结规则物化成 **数据侧候选包**，并做数量链、E1 抽查、E2 结论（未拟合的桥接保持分层）。书面合同优于架构图勾选。

## 包清单

| benchmark_id | version | 性质 |
|---|---|---|
| BM.S09.cand.TP53.D16 | v0 | D16 六 CSV 物化观测 |
| BM.S09.cand.INS.MinsePIE | v0 | 原生 percIns，results/screendata 分账 |
| BM.S09.cand.Diverse.B1 | v0 | 显式阻断包（0 多候选组） |

来源缺件账见 `来源缺件账.md`（不是第五个全库包）。

## 各表行数

| 包 | task_manifest | model_inputs | sealed_truth | eligibility | split_manifest | support_manifest | lineage |
|---|---:|---:|---:|---:|---:|---:|---:|
| TP53.D16 | {tp['n_task_manifest']} | {tp['n_model_inputs']} | {tp['n_sealed_truth']} | {tp['n_eligibility']} | {tp['n_split_manifest']} | {tp['n_support_manifest']} | {tp['n_lineage']} |
| INS.MinsePIE | {mp['n_task_manifest']} | {mp['n_model_inputs']} | {mp['n_sealed_truth']} | {mp['n_eligibility']} | {mp['n_split_manifest']} | {mp['n_support_manifest']} | {mp['n_lineage']} |
| Diverse.B1 | {dv['n_task_manifest']} | {dv['n_model_inputs']} | {dv['n_sealed_truth']} | {dv['n_eligibility']} | {dv['n_split_manifest']} | {dv['n_support_manifest']} | {dv['n_lineage']} |

`label_usage_manifest` 仅作派生审计，不能替代七表。

## 数量链摘要（独立观察，不是已验收 N）

- TP53 unfiltered 每重复 28674；backsub 每重复 28219；R1 不在设计表 455（保留）。
- R1 零对齐 6386 vs backsub 5934：已知未消解差异，未删行。
- 组键 construct {tp['n_construct']}；≥2 peg {tp['n_ge2']}；aligned>0 且 ≥2 {tp['n_ge2_aligned']}；≥2 重复≥100 {tp['n_12445']}。
- MinsePIE results {mp['n_res']}、screendata {mp['n_scr']}，禁止相加。
- Diverse 保守窗 ≥2 组 = 0；本步不重解析 xlsx。

## peg_2

命中={tp['peg2_hit']}。aligned={tp['peg2_aligned']} correct={tp['peg2_correct']} corr_perc={tp['peg2_corr']}。B1 与 B2 共享，不复制成两次实验。

## E2

未拟合。确定性边在包内复算；需要桥接的边保持未拟合。禁止共同 MAE。四族跨实验室桥接边 0。

## 没做什么

S10 共同面板；S11 原生运行；S13 封存；拟合桥接/校准/`b`/乘数/z；跑模型；跑 DataSAIL；下载 SRA；复制 Feat8 或 288793 行；把普查计数写成已验收 N；`scope=model`；`task_eligible=true`。

## C1 decision 词表

本草稿只用 **提案** 或 **未验证**。禁止支持／部分支持／不支持。
""",
    )
    write_text(
        DRAFT / "数量与排除账.md",
        f"""# 数量与排除账（S09 Agent A）

- 日期：{DATE}。**decision：提案 / 未验证。** 普查计数不是已验收 N。
- 原行 → 科学观测 → 终点合格 → 真实设计／候选组 → 划分合格 → 数据候选包。模型输入可用与共同面板在 S10–S11 另计。

## TP53 D16

| 步骤 | n（独立观察） | 处置 |
|---|---:|---|
| unfiltered 每重复 | 28674 | 三重复分开 |
| backsub 每重复 | 28219 | requant_copy |
| unfiltered 不在设计 | {tp['n_unf_not_design']} | 保留 tmp 设计 |
| construct 键 | {tp['n_construct']} | 非已验收 N |
| ≥2 peg | {tp['n_ge2']} | 3740 线索；B1 仍需确定性恢复 |
| aligned>0 且 ≥2（R1 unfiltered） | {tp['n_ge2_aligned']} | 3054 线索 |
| ≥2 重复 aligned≥100 | {tp['n_12445']} | 12445 不是已验收分母 |
| R1 零对齐 unfiltered / backsub | {tp['aligned0']['unf_R1']} / {tp['aligned0']['bck_R1']} | 不删行 |
| 恒等式失败（三 unfiltered） | {sum(tp['ident_fail'][k] for k in tp['ident_fail'] if k.startswith('unf'))} | 应为 0 |
| backsub 公式失败（aligned>0） | {tp['backsub_fail']} | 应为 0 |

排除：零对齐不进可用真值但仍保留行；质粒不进细胞 B2；启发式 74 nt 不写入；不得按 R175H 池化（CE sensor={tp['n_r175_ce']}）。

## MinsePIE

results={mp['n_res']}，screendata={mp['n_scr']}。禁止相加。`percIns≠均值` {mp['n_res_neq_mean']} 条保留为处理历史。标准化未拟合。

## Diverse B1

显式阻断。n_groups_ge2=0。未重解析大表。

## 身份冲突

未发现需要改写 S08 正式文件的真实身份冲突。S08 占位 `BM.S05.draft` 与本草稿 `BM.S09.cand.*` 是候选包标识，不是互相否定的实验身份。6386≠5934 是已知未消解计数差，不是偷偷改合同。
""",
    )
    write_text(
        DRAFT / "E1抽查.md",
        f"""# E1 抽查（S09 Agent A）

- 日期：{DATE}。**decision：提案 / 未验证。** E1 门槛**未宣布已过**。
- DEV seed=7 n=24 已排除。probability seed=20260923 n=36 分层。stress n=8。
- **禁止**把零错误写成文库无错。**禁止**池化成一个准确率。

## 本步实核

- 必核 `peg_2`：命中={tp['peg2_hit']}。
- TP53 probability 16：冻结名单上复算 PBS_RTT 公式与 R1 aligned 恒等式（DEV 不相交）。
- TP53 字段普查：+ {tp['plus_ok']}/{tp['n_plus']}；− {tp['minus_ok']}/{tp['n_minus']}（普查≠总体准确率）。
- TP53 stress：peg_0 定义未知；peg_4 1698=1560+18+120；±INS 公式。
- MinsePIE probability 6 与 stress `FANCF_10nt_seqs` 实核原生 percIns；0 不是 B2 实测零。
- PRIDICT2 n=8+stress、Feat8 n=6+stress：**未在本步重解析大表**；只核 Feat8 哈希；S04 快照仍有效；不并入准确率。

机器可读：`packages/*/audits/` 与 `audits/e1_checks.parquet`。
""",
    )
    write_text(
        DRAFT / "E2兼容报告.md",
        f"""# E2 兼容报告（S09 Agent A）

- 日期：{DATE}。**decision：提案 / 未验证。** **未拟合。** `fit_executed=false`。
- E2 只决定兼容与相应数据资格，不能因某种联合使模型更好看就批准该关系。

## 可确定对应（包内执行）

- `E.DET.TP53.COUNTS_CORRPERC`：counts_fail={tp['counts_fail']}。
- `E.DET.TP53.UNF_BACKSUB`：backsub_fail={tp['backsub_fail']}。
- `E.DET.TP53.PLASMID_TERM`：质粒只作减数。

确定性闭合 **不是**「已等价到另一种科学终点」，也不是已验收基准。

## 需要桥接（保持未拟合）

MinsePIE 缩放 / percIns_z、sheet7 reporter↔内源、跨实验室。拟合成员未找回则不声明乘数。56/56/54 是风险索引，不是已验收对数。

## 分别评价

Feat8／D16／Diverse 百分数禁止共同 MAE。四族跨实验室确认桥接边仍为 0。HEK↔K562 可堆叠、不可校正掉细胞。ClinVar 当作 PRIDICT2 新监督是复用边，不是桥接边。

机器可读：`audits/measurement_compatibility_report.parquet`。
""",
    )
    write_text(
        DRAFT / "数据侧创新审计草案.md",
        f"""# 数据侧创新审计草案（S09 C1）

- 日期：**{DATE}**。Agent A。
- **decision 词表：提案 / 未验证。** 禁止写成支持／部分支持／不支持。
- 问题：每个包比散表增加了哪些可信连接或合法任务？哪些只是格式变化？不提前声称学习收益。

## C1｜每个新基准比原生散表增加了什么？

**decision：提案。**

| 包 | 比散表增加的可信连接／合法任务 | 只是格式变化的部分 | 不得声称 |
|---|---|---|---|
| BM.S09.cand.TP53.D16 | 同一 `observation_id` 被 B1 与 B2 引用而不复制实验；unfiltered↔backsub 同一 measurement；R1/R2/R3 分列；零对齐与 Feat8 0 分列；Gould 正链 rev(RTT)+rev(PBS) 写入恢复字段 | 六 CSV→parquet、ID 字符串化 | B1 已成立；已验收 N；DeepPrime 已能编码；74 nt 已恢复；学习已获益 |
| BM.S09.cand.INS.MinsePIE | results 与 screendata 分账且禁止相加；原生 percIns 挂 INS 而非 B2；标准化边显式未拟合 | TSV/CSV→parquet | 已标准化可比较；乘数已冻；绝对率；两个视图相加后的样本量 |
| BM.S09.cand.Diverse.B1 | 把「0 多候选组」做成显式阻断合同，避免空文件或放宽侧翼被当成覆盖创新 | 阻断行本身无新序列 | 该窗 B1 已存在；B3 净效应已证明；xlsx 已重解析为已验收 N |

若只有格式变化，保留工程结果并继续寻找科学证据；正确性通过不提前宣布学习获益。

**decision（学习收益）：未验证。**
""",
    )
    write_text(
        DRAFT / "来源缺件账.md",
        f"""# 来源缺件账（S09 Agent A，非第五个全库包）

- 日期：{DATE}。**decision：提案 / 未验证。** 不伪造全库包，不编造缺件行。

## ClinVar / Feat8

- 路径：`可行性审计/原始资料/dp_DeepPrime_dataset_final_Feat8.csv`
- sha256=`{feat8['sha256']}` bytes={feat8['bytes']}（与合同一致）。
- 来源内 B2 与 R0 资格词仍是 S06「可直接纳入」，**本步不导出全表**。
- 当作 PRIDICT2 新监督或共同未见仍是 **当前不合格**。
- 未复制进草稿，未导出 288793 行序列。

## 未下载登记号（保持缺件）

Herger（Zenodo processed；ENA FASTQ 刻意不下；**HAP1 ≠ 原代 T**）、PE7、CFTR、UtPE、Ferreira、LargeDel：不编造观测行。

## 设计空间硬限制（不是缺下载）

- OptiPrime **PBS=13**。
- Easy-Prime 四行组件 ≠ 四个候选。
- Diverse 保守完整窗口 0 组。
- 四个可行性审计研究族不是四个独立测试来源。
""",
    )
    write_text(
        DRAFT / "snapshots" / "README.md",
        """# snapshots（只读路径，不拷贝大文件）

本目录不复制指南、S01–S08 正式包、可行性审计大表、Feat8、FASTQ、xlsx、`.pt/.pkl/.sav`。

只读核回路径（均在 PE arena 工作区内）：

- `可行性审计/原始资料/p53_D16_R{1,2,3}_unfiltered.csv` 与 `*_backsub.csv`
- `可行性审计/原始资料/p53_design.csv`（恢复方向／组键时读；不整表拷贝进包）
- `可行性审计/原始资料/p53_plasmid_unfiltered.csv`（减数核对）
- `可行性审计/原始资料/minsepie_results.tsv`、`minsepie_screendata.csv`
- Feat8 与 pridict2 xlsx：只登记哈希，见各包 `audits/source_asset_hashes.parquet` 与 Diverse lineage
- S04 E1 冻结名单：`S04_科学对象与测量含义/_drafts/A/snapshots/e1_probability_rows_2026-09-23.json`、`dev_tp53_rows_2026-09-23.json`、`e1_stress_rows_2026-09-23.json`（路径引用）

未打开目录名含「v1.0」的旧版存档。
""",
    )
    write_text(
        DRAFT / "audits" / "identity_conflict_log.md",
        """# 身份冲突记录（S09 Agent A）

全量构建未发现需要修订 S08 正式文件的真实身份冲突。

已记录但**不是** S08 合同错误：

- R1 unfiltered 零对齐 6386 ≠ backsub 5934：S04 已知未消解差异。
- unfiltered 每重复 455 行不在 `p53_design.csv`：保留为 tmp 设计，不删。
- S08 `benchmark_id` 占位 `BM.S05.draft` 与本步 `BM.S09.cand.*`：候选包标识，不是同一实验被复制。
""",
    )

    # drop heavy frames from json
    slim = {k: v for k, v in stats.items() if not k.startswith("_")}
    slim["feat8"] = {k: feat8[k] for k in ("path", "sha256", "bytes", "ok", "copied_into_draft", "rows_exported")}
    write_text(DRAFT / "audits" / "build_summary.json", json.dumps(slim, ensure_ascii=False, indent=2, default=str))


def validate(stats: dict) -> None:
    forbidden_sub = ("corr_perc", "efficiency", "percins", "reads_aligned", "correct_edit", "byproduct", "pegg", "fold", "train", "test")
    problems = []
    for name, key in [
        ("BM.S09.cand.TP53.D16", "tp53"),
        ("BM.S09.cand.INS.MinsePIE", "minsepie"),
        ("BM.S09.cand.Diverse.B1", "diverse"),
    ]:
        pkg = DRAFT / "packages" / name / VERSION
        for fn in [
            "task_manifest.parquet", "model_inputs.parquet", "sealed_truth.parquet",
            "eligibility.parquet", "split_manifest.parquet", "support_manifest.parquet", "lineage.parquet",
        ]:
            p = pkg / fn
            if not p.exists():
                problems.append(f"missing {p}")
                continue
            df = pd.read_parquet(p)
            n = int(len(df))
            expect = stats[key][f"n_{fn.replace('.parquet','')}"]
            if n != expect:
                problems.append(f"row mismatch {p}: {n} != {expect}")
            if "scope" in df.columns and set(df["scope"].dropna().unique()) - {"data"}:
                problems.append(f"non-data scope in {p}: {set(df['scope'].unique())}")
            if "task_eligible" in df.columns and bool(df["task_eligible"].any()):
                problems.append(f"task_eligible true in {p}")
            if "model_variant_id" in df.columns:
                # empty keys must not match: all null
                if df["model_variant_id"].notna().any() and (df["model_variant_id"].astype(str).eq("").any()):
                    problems.append(f"empty-string model_variant_id in {p}")
            if fn == "model_inputs.parquet":
                cols_l = [c.lower() for c in df.columns]
                for tok in forbidden_sub:
                    if any(tok == c or tok in c.split("_") and tok in c for c in cols_l):
                        # tighter: token as full column or substring
                        if any(tok in c for c in cols_l):
                            problems.append(f"forbidden input col token {tok} in {p}: {list(df.columns)}")
                            break
        # feat8 copy check
        for pat in ("*Feat8*", "*.xlsx", "*.pt", "*.pkl", "*.sav", "*.fastq*"):
            hits = list(pkg.glob(pat)) + list(DRAFT.glob(pat))
            if hits:
                problems.append(f"copied forbidden file {hits}")
    # peg_2
    st = pd.read_parquet(DRAFT / "packages" / "BM.S09.cand.TP53.D16" / VERSION / "sealed_truth.parquet")
    row = st[st.observation_id == "obs.TP53.D16.R1.unfiltered.peg_2"]
    if row.empty:
        problems.append("peg_2 observation missing")
    else:
        r = row.iloc[0]
        if int(r.aligned) != 1431 or int(r.correct_edit) != 23:
            problems.append(f"peg_2 counts {r.aligned} {r.correct_edit}")
        if r.label_state != "measured":
            problems.append("peg_2 label_state")
    # no Feat8 csv in draft
    if list(DRAFT.rglob("*Feat8*")) or list(DRAFT.rglob("*.xlsx")):
        problems.append("Feat8 or xlsx copied into draft")
    if problems:
        raise SystemExit("VALIDATION FAILED:\n" + "\n".join(problems))
    print("VALIDATION_OK")


def main() -> None:
    DRAFT.mkdir(parents=True, exist_ok=True)
    feat8 = assert_feat8_hash()
    stats: dict = {}
    stats = build_tp53(stats)
    stats = build_minsepie(stats)
    stats = build_diverse_block(stats, feat8)
    e1 = run_e1(stats)
    e2 = run_e2(stats)
    write_parquet(DRAFT / "audits" / "e1_checks.parquet", e1)
    write_parquet(DRAFT / "audits" / "measurement_compatibility_report.parquet", e2)
    write_markdown(stats, e1, e2, feat8)
    # drop heavy frames before validate json already written
    validate(stats)
    print("peg2_hit", stats["tp53"]["peg2_hit"])
    print("feat8_ok", feat8["ok"], feat8["sha256"], feat8["bytes"])


if __name__ == "__main__":
    main()
