#!/usr/bin/env python3
"""Read-back checks for S09 formal candidate packages. Does not copy sources.

Lineage copy of Agent A's validator. Agent C pointed it at the formal
packages/ tree (read-only). It does not write drafts.
"""
from pathlib import Path
import pandas as pd

FORMAL = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena/S09_基准包构建与数据侧验收")
DRAFT = FORMAL  # read-only recount of formal copies; do not point back at _drafts/A
TABLES = [
    "task_manifest", "model_inputs", "sealed_truth", "eligibility",
    "split_manifest", "support_manifest", "lineage",
]
FORBIDDEN_INPUT = (
    "corr_perc", "efficiency", "percins", "reads_aligned", "correct_edit",
    "byproduct", "pegg_score", "filename", "row_number",
)


def main() -> None:
    problems = []
    print("package\ttable\tnrows")
    for pkg in ["BM.S09.cand.TP53.D16", "BM.S09.cand.INS.MinsePIE", "BM.S09.cand.Diverse.B1"]:
        base = DRAFT / "packages" / pkg / "v0"
        for t in TABLES:
            p = base / f"{t}.parquet"
            if not p.exists():
                problems.append(f"missing {p}")
                continue
            df = pd.read_parquet(p)
            print(f"{pkg}\t{t}\t{len(df)}")
            if "scope" in df.columns and set(df["scope"].dropna().unique()) - {"data"}:
                problems.append(f"scope not only data in {p}")
            if "task_eligible" in df.columns and bool(df["task_eligible"].any()):
                problems.append(f"task_eligible true in {p}")
            if "accepted_benchmark" in df.columns and bool(df["accepted_benchmark"].any()):
                problems.append(f"accepted_benchmark true in {p}")
            if t == "model_inputs":
                cols = [c.lower() for c in df.columns]
                for tok in FORBIDDEN_INPUT:
                    hits = [c for c in cols if tok in c]
                    if hits:
                        problems.append(f"label-like column {hits} in {p}")
            if "scientific_task_id" in df.columns:
                bad = [x for x in df.scientific_task_id.dropna().unique() if not str(x).startswith("S01.ST.")]
                if bad:
                    problems.append(f"non S01.ST task id {bad} in {p}")
    st = pd.read_parquet(DRAFT / "packages/BM.S09.cand.TP53.D16/v0/sealed_truth.parquet")
    row = st[st.observation_id == "obs.TP53.D16.R1.unfiltered.peg_2"]
    if row.empty:
        problems.append("peg_2 missing")
    else:
        r = row.iloc[0]
        ok = int(r.aligned) == 1431 and int(r.correct_edit) == 23
        print("peg_2_hit", ok, "aligned", int(r.aligned), "correct", int(r.correct_edit), "corr", float(r.corr_perc_recomputed))
        if not ok:
            problems.append("peg_2 mismatch")
    e2 = pd.read_parquet(DRAFT / "audits/measurement_compatibility_report.parquet")
    print("e2_fit_executed_any", bool(e2.fit_executed.any()))
    if bool(e2.fit_executed.any()):
        problems.append("E2 fitted")
    copied = [
        p
        for p in FORMAL.rglob("*")
        if p.is_file()
        and "_drafts" not in p.parts
        and (
            "Feat8" in p.name
            or p.suffix.lower() in {".xlsx", ".pt", ".pkl", ".sav", ".fastq"}
        )
    ]
    if copied:
        problems.append(f"copied {copied}")
    if problems:
        raise SystemExit("FAIL\n" + "\n".join(problems))
    print("VALIDATION_OK")


if __name__ == "__main__":
    main()
