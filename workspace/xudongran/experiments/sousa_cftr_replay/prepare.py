"""Audit and extract Sousa et al. source spreadsheets, with cell-address provenance."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd


def sequence(value):
    value = value or ""
    # Author marks the plasmid transcription prefix with lowercase g.
    value = value.removeprefix("g")
    value = value.upper().replace("U", "T")
    assert set(value) <= set("ACGT"), value
    return value


def prepare(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    meta_path = raw / "41551_2024_1233_MOESM3_ESM.xlsx"
    label_path = raw / "41551_2024_1233_MOESM4_ESM.xlsx"
    meta = openpyxl.load_workbook(meta_path, data_only=True)["ST2 gRNA sequences + SRA files"]
    labels = openpyxl.load_workbook(label_path, data_only=True)
    blocks = [
        ("F1b", "Figure 1", range(6, 30), "length", "PE2", 0),
        ("edF3e", "ED Figure 3", range(68, 164), "length", "PEmax", 1),
        ("F2d", "Figure 2", range(19, 24), "condition", "PEmax", 1),
        ("F2e", "Figure 2", range(29, 37), "condition", None, 1),
        ("edF7a", "ED Figure 7", range(6, 89), "length", "PE6c", 1),
        ("F3d", "Figure 3", range(31, 47), "condition", None, 1),
    ]
    rows = []
    for figure, sheet, label_rows, mode, editor, mlh1dn in blocks:
        lookup = {}
        for r in range(2, meta.max_row + 1):
            if meta.cell(r, 1).value == figure:
                key = meta.cell(r, 7).value
                assert key not in lookup
                lookup[key] = r
        used = set()
        for lr in label_rows:
            ls = labels[sheet]
            # ED source-data B/C headings are transposed. Values are PBS/RTT,
            # verified against named ST2 conditions and sequence lengths below.
            condition = (
                f"PBS{ls.cell(lr, 2).value};RTT{ls.cell(lr, 3).value}"
                if mode == "length"
                else ls.cell(lr, 3).value
            )
            mr = lookup[condition]
            assert mr not in used
            used.add(mr)
            get = lambda c, row_number=mr: meta.cell(row_number, c).value
            seqs = {
                k: sequence(get(c))
                for k, c in {
                    "spacer": 12,
                    "rtt": 14,
                    "pbs": 15,
                    "motif": 16,
                    "nick_spacer": 18,
                    "dsg_spacer": 21,
                }.items()
            }
            is_target = figure == "F3d"
            factors = [int(x == "+") for x in condition.split("/")] if is_target else None
            actual_editor = (
                ("PE6c" if factors[2] else "PEmax") if is_target else (editor or condition)
            )
            pbs, rtt = (
                map(int, re.fullmatch(r"PBS(\d+);RTT(\d+)", condition).groups())
                if mode == "length"
                else (13, 41)
            )
            # Check sequence lengths against author-provided design labels.
            assert len(seqs["pbs"]) == pbs
            assert len(seqs["rtt"]) == rtt, (figure, condition, len(seqs["rtt"]))
            corr = [float(ls.cell(lr, c).value) / 100 for c in [4, 5, 6]]
            indel = [float(ls.cell(lr, c).value) / 100 for c in [7, 8, 9]]
            assert all(0 <= x <= 1 for x in corr + indel)
            row = dict(
                figure=figure,
                condition=condition,
                cell="16HBEge-F508del" if is_target else "HEK293T-F508del",
                delivery="RNA_electroporation" if is_target else "plasmid_transfection",
                editor=actual_editor,
                mlh1dn=mlh1dn,
                silent=get(10),
                epeg=int(bool(seqs["motif"])),
                dsg_minus40=factors[3] if is_target else int(figure == "edF7a"),
                nick104=int(bool(seqs["nick_spacer"])),
                pbs_nominal=pbs,
                rtt_nominal=rtt,
                metadata_row=mr,
                label_sheet=sheet,
                label_row=lr,
                peg_reference=get(11),
                replicate_files=[get(c) for c in [4, 5, 6]],
                correction_replicates=corr,
                indel_replicates=indel,
                y=float(np.mean(corr)),
                indel=float(np.mean(indel)),
                **seqs,
            )
            if is_target:
                assert row["epeg"] == factors[0] and row["silent"] == (
                    "SE2" if factors[1] else "SE0"
                )
            identity = {
                k: row[k]
                for k in [
                    "cell",
                    "delivery",
                    "editor",
                    "mlh1dn",
                    "silent",
                    "epeg",
                    "dsg_minus40",
                    "nick104",
                    *seqs,
                ]
            }
            row["design_id"] = hashlib.sha256(
                json.dumps(identity, sort_keys=True).encode()
            ).hexdigest()[:20]
            rows.append(row)
        assert len(used) == len(lookup), figure
    observations = pd.DataFrame(rows)
    assert len(observations) == 232
    observations.to_json(out / "observations.json", orient="records", indent=2)
    # Aggregate independent measured replicates of the same physical condition.
    unique = []
    for design, group in observations.groupby("design_id", sort=True):
        row = group.iloc[0].to_dict()
        reps = [value for replicate in group.correction_replicates for value in replicate]
        row.update(
            y=float(np.mean(reps)),
            n_replicates=len(reps),
            provenance=group[["figure", "metadata_row", "label_sheet", "label_row"]].to_dict(
                "records"
            ),
        )
        unique.append(row)
    df = pd.DataFrame(unique)
    source = df[df.cell == "HEK293T-F508del"].reset_index(drop=True)
    target = df[df.cell == "16HBEge-F508del"].sort_values("condition").reset_index(drop=True)
    assert len(target) == 16
    numeric = ["epeg", "dsg_minus40", "nick104", "mlh1dn", "pbs_nominal", "rtt_nominal"]
    features = list(numeric)
    allrows = pd.concat([source, target], ignore_index=True)
    parts = [allrows[numeric].to_numpy(float)]
    for key in ["editor", "silent", "cell", "delivery"]:
        for value in sorted(allrows[key].unique()):
            features.append(f"{key}={value}")
            parts.append((allrows[key] == value).to_numpy(float)[:, None])
    for key in ["rtt", "pbs", "spacer", "nick_spacer", "dsg_spacer", "motif"]:
        width = max(allrows[key].str.len())
        features.append(f"{key}_length")
        parts.append(allrows[key].str.len().to_numpy(float)[:, None])
        for pos in range(width):
            for base in "ACGT":
                features.append(f"{key}_{pos}_is_{base}")
                parts.append(
                    np.array([int(pos < len(s) and s[pos] == base) for s in allrows[key]])[:, None]
                )
    x = np.concatenate(parts, axis=1)
    # Remove invariant columns using source + unlabeled target features only.
    keep = np.ptp(x, axis=0) > 0
    x = x[:, keep].astype(np.float32)
    features = np.array(features)[keep].tolist()
    assert len(np.unique(x[len(source) :], axis=0)) == 16
    np.savez(
        out / "prepared.npz",
        xs=x[: len(source)],
        ys=source.y.to_numpy(),
        xt=x[len(source) :],
        yt=target.y.to_numpy(),
        target_ids=target.design_id.to_numpy(dtype=str),
    )
    source.to_json(out / "source_candidates.json", orient="records", indent=2)
    target.to_json(out / "target_candidates.json", orient="records", indent=2)
    source.drop(
        columns=["provenance", "replicate_files", "correction_replicates", "indel_replicates"]
    ).to_csv(out / "source_candidates.csv", index=False)
    target.drop(
        columns=["provenance", "replicate_files", "correction_replicates", "indel_replicates"]
    ).to_csv(out / "target_candidates.csv", index=False)
    external = []
    for r in range(6, 9):
        external.append(
            {
                "label_sheet": "Figure 4",
                "label_row": r,
                "condition": labels["Figure 4"].cell(r, 3).value,
                "correction_replicates": [
                    labels["Figure 4"].cell(r, c).value / 100 for c in [4, 5, 6]
                ],
            }
        )
    (out / "external_primary_cells.json").write_text(json.dumps(external, indent=2))
    manifest = {
        "study": "Sousa et al. DOI:10.1038/s41551-024-01233-3",
        "source_cell": "HEK293T-F508del",
        "target_cell": "16HBEge-F508del",
        "n_source": len(source),
        "n_target": len(target),
        "source_observations": 216,
        "features": features,
        "seeds": list(range(42, 47)),
        "strategies": ["oneshot", "random", "rule", "bo"],
        "rounds": 3,
        "batch_size": 1,
        "n_estimators": 1,
        "precision": "float32",
        "uncertainty": "central 80% predictive interval half-width",
        "target_label_access": "selected_only",
        "threshold": "target 75th percentile, evaluation only",
        "source_context": "all unique source conditions + previously selected target conditions",
        "raw_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [meta_path, label_path]
        },
        "audit": {
            "condition_join": "named condition, including SE3/SE4 reordering",
            "ED_length_columns": "B=PBS,C=RTT; checked against ST2 sequence records",
            "primary_cells": "one treated condition; external descriptive observation only",
            "chronology": "retrospective; source includes final-enhancement rescreen ED7a",
            "generalization_unit": "one CFTR repair task; five seeds are selection repetitions",
        },
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(
        json.dumps({k: manifest[k] for k in ["n_source", "n_target"]}) + f" features={x.shape[1]}"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    prepare(args.raw, args.output)
