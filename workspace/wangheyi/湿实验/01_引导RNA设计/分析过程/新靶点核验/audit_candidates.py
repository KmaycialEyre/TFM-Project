from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project")
sys.path.insert(0, str(ROOT / "src"))

from tfm_pe.generation.pridict2 import EditRequest, GenerationConfig, generate_batch


WORKBOOK = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/第一轮替换筛选_20260821/pe2_generator_tasks_runx1_replacement_screen.xlsx"
PUBLISHED = {
    "HEK3": {
        "spacer": "GGCCCAGACTGAGCACGTGA",
        "pbs": "CGTGCTCAGTCTG",
        "rtt": "TTCCTCTGCCATCT",
    },
    "EMX1": {
        "spacer": "GAGTCCGAGCAGAAGAAGAA",
        "pbs": "TTCTTCTGCTCGGA",
        "rtt": "GTGATGGGAGCACTTC",
    },
    "RNF2": {
        "spacer": "GTCATCTTAGTCATTACCTG",
        "pbs": "GTAATGACTAAGATG",
        "rtt": "AACGAACACCTCAT",
    },
}


def gc_fraction(seq: str) -> float:
    return round((seq.count("G") + seq.count("C")) / len(seq), 4)


def max_run(seq: str) -> int:
    return max(len(m.group(0)) for m in re.finditer(r"([ACGT])\1*", seq))


type_iis = (
    "GGTCTC", "GAGACC",  # BsaI
    "CGTCTC", "GAGACG",  # BsmBI/Esp3I
    "GAAGAC", "GTCTTC",  # BbsI
    "GCTCTTC", "GAAGAGC",  # SapI
)

tasks = pd.read_excel(WORKBOOK, sheet_name="PE2_Tasks")
names = ["HEK3", "EMX1", "RNF2"]
requests = [EditRequest(name, str(editseq)) for name, editseq in zip(names, tasks["editseq"], strict=True)]
config = GenerationConfig(
    pbs_lengths=tuple(range(7, 16)),
    rt_overhang_lengths=tuple(range(3, 20)),
    max_edit_distance=25,
    max_edit_length=40,
    include_nicking=False,
    include_ngs_primers=True,
)
result = generate_batch(requests, config)

report: dict[str, object] = {
    "requests": result.requests.to_dict(orient="records"),
    "errors": result.errors.to_dict(orient="records"),
    "targets": {},
}

for name in names:
    request_id = result.requests.set_index("sequence_name").loc[name, "request_id"]
    candidates = result.candidates.loc[result.candidates["request_id"].eq(request_id)].copy()
    primers = result.primers.loc[result.primers["request_id"].eq(request_id)]
    published = PUBLISHED[name]
    exact = candidates.loc[
        candidates["spacer"].eq(published["spacer"])
        & candidates["pbs"].eq(published["pbs"])
        & candidates["rtt"].eq(published["rtt"])
    ]
    spacer_rows = []
    for spacer, group in candidates.groupby("spacer", sort=False):
        first = group.iloc[0]
        spacer_rows.append(
            {
                "spacer": spacer,
                "edit_position": int(first["edit_position"]),
                "pam_before": first["pam_before"],
                "pam_after": first["pam_after"],
                "pam_disrupted_designs": int(group["pam_disrupted"].sum()),
                "designs": len(group),
                "gc": gc_fraction(spacer),
                "has_TTTT": "TTTT" in spacer,
                "max_run": max_run(spacer),
            }
        )
    clean = candidates.apply(
        lambda row: (
            "TTTT" not in row["spacer"]
            and "TTTT" not in row["extension"]
            and max_run(row["spacer"]) < 4
            and not any(motif in (row["spacer"] + row["extension"]) for motif in type_iis)
        ),
        axis=1,
    )
    failure_reasons = {
        "spacer_TTTT": int(candidates["spacer"].str.contains("TTTT").sum()),
        "extension_TTTT": int(candidates["extension"].str.contains("TTTT").sum()),
        "spacer_homopolymer_ge4": int(candidates["spacer"].map(max_run).ge(4).sum()),
        "type_iis": int(
            candidates.apply(
                lambda row: any(
                    motif in (row["spacer"] + row["extension"]) for motif in type_iis
                ),
                axis=1,
            ).sum()
        ),
    }
    exact_record = None
    if len(exact) == 1:
        row = exact.iloc[0]
        exact_record = {
            "design_id": row["design_id"],
            "edit_position": int(row["edit_position"]),
            "pam_before": row["pam_before"],
            "pam_after": row["pam_after"],
            "pbs_length": int(row["pbs_length"]),
            "rtt_length": int(row["rtt_length"]),
            "rt_overhang_length": int(row["rt_overhang_length"]),
            "extension": row["extension"],
            "spacer_gc": gc_fraction(row["spacer"]),
            "pbs_gc": gc_fraction(row["pbs"]),
            "rtt_gc": gc_fraction(row["rtt"]),
            "extension_gc": gc_fraction(row["extension"]),
            "extension_has_TTTT": "TTTT" in row["extension"],
            "extension_max_run": max_run(row["extension"]),
            "type_iis_motifs": [m for m in type_iis if m in row["spacer"] + row["extension"]],
            "rtt_starts_C": row["rtt"].startswith("C"),
        }
    report["targets"][name] = {
        "candidate_count": len(candidates),
        "unique_spacers": int(candidates["spacer"].nunique()),
        "clean_candidate_count": int(clean.sum()),
        "failure_reasons": failure_reasons,
        "pam_disrupted_candidate_count": int(candidates["pam_disrupted"].sum()),
        "outside_validated_range_count": int(candidates["outside_validated_range"].sum()),
        "exact_published_design_count": len(exact),
        "exact_published_design": exact_record,
        "spacers": spacer_rows,
        "primers": primers.to_dict(orient="records"),
    }

print(json.dumps(report, ensure_ascii=False, indent=2))
