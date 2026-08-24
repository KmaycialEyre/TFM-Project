"""Build source-faithful OptiPrime inputs from a frozen formal_v1 test split."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

# These are the group factors present in every released OptiPrime checkpoint.
# Keeping this explicit prevents a misspelled/new group from silently receiving
# an all-zero factor during ``model.load_full``.
RELEASED_GROUPS = frozenset(
    {
        "Kim_A549",
        "Kim_DLD1",
        "Kim_HCT116",
        "Kim_HEK293T",
        "Kim_HeLa",
        "Kim_MDA-MB-231",
        "Kim_NIH3T3",
        "Liu_HEK293T",
        "Liu_HeLa",
        "Schwank_HEK293T",
        "Schwank_K562",
        "Schwank_U2OS",
    }
)

PROVENANCE_COLUMNS = [
    "source_study",
    "source_dataset_id",
    "source_sheet",
    "upstream_split",
    "upstream_fold",
    "upstream_model",
    "cell_line",
    "editor_system",
    "scaffold_class",
]


def reverse_complement(seq: str) -> str:
    return seq.upper().translate(str.maketrans("ACGTN", "TGCAN"))[::-1]


def reconstruct_edited(
    wide_target: str, rtt_peg: str, edit_type: str, edit_length: int
) -> str:
    rtt_target = reverse_complement(rtt_peg)
    if edit_type == "insertion":
        original_length = len(rtt_target) - edit_length
    elif edit_type == "deletion":
        original_length = len(rtt_target) + edit_length
    else:
        original_length = len(rtt_target)
    nick_index = 21
    return wide_target[:nick_index] + rtt_target + wide_target[nick_index + original_length :]


def map_scaffold(scaffold_class: str) -> str:
    """Map the unified scaffold label to OptiPrime's sequence vocabulary."""
    mapping = {
        "conventional": "SpCas9_OG",
        "optimized": "GC_F+E",
    }
    key = str(scaffold_class).strip().lower()
    if key not in mapping:
        raise ValueError(f"unsupported scaffold_class={scaffold_class!r}")
    return mapping[key]


def map_editor(source_study: str, editor_system: str) -> dict[str, str]:
    """Translate source editor labels without changing their biological identity."""
    if source_study not in {"DeepPrime", "PRIDICT2"}:
        raise ValueError(f"unsupported source_study={source_study!r}")

    editor = str(editor_system)
    cas9_type = "PE2-Cas9"
    pe_type = "PE2"
    # PRIDICT2 Library-Diverse used the tevopreQ1 expression construct even
    # though the motif is omitted from its exported pegRNA_sequence field.
    motif = "tevoPreQ1" if source_study == "PRIDICT2" else "none"
    cas9_pam = "SpNGG"
    rt_name = "PE2-RT"
    if "epegRNA" in editor:
        motif = "tevoPreQ1"
    if "NRCH" in editor:
        cas9_pam = "SpNRCH"
    # Mathis/PRIDICT2 used pCMV-PE2 in HEK293T and K562; MLH1dn is represented
    # through PE4 below. PE2deltaRnH has no dedicated released OptiPrime input.
    if source_study == "DeepPrime" and ("max" in editor or "PE4" in editor):
        cas9_type = "PEmax-Cas9"
    if "PE4" in editor:
        pe_type = "PE4"
    return {
        "cas9_type": cas9_type,
        "pe_type": pe_type,
        "motif": motif,
        "cas9_pam": cas9_pam,
        "rt_name": rt_name,
    }


def cell_time(source_study: str, cell: str) -> float:
    """Return pre-preprocessing time (``run.py`` subtracts one)."""
    if source_study == "DeepPrime":
        # OptiPrime's process_hkim uses 7 for all non-LibClinvar libraries.
        return 7.0
    if source_study == "PRIDICT2":
        if cell in {"HEK293T", "K562", "K562-MLH1dn", "U2OS"}:
            # OptiPrime's process_schwank uses 7 for these training contexts.
            return 7.0
        # Unseen contexts use the released prospective HeLa default. Its design
        # script passes model time 4, corresponding to input time 5 here.
        return 5.0
    raise ValueError(f"unsupported source_study={source_study!r}")


def group_name(source_study: str, cell: str) -> str:
    """Choose an existing released group factor or the official HeLa default."""
    if source_study == "DeepPrime":
        deepprime_cells = {
            "A549",
            "DLD1",
            "HCT116",
            "HEK293T",
            "HeLa",
            "MDA-MB-231",
            "NIH3T3",
        }
        if cell not in deepprime_cells:
            raise ValueError(f"unsupported DeepPrime cell_line={cell!r}")
        group = f"Kim_{cell}"
    elif source_study == "PRIDICT2":
        group = {
            "HEK293T": "Schwank_HEK293T",
            "K562": "Schwank_K562",
            "K562-MLH1dn": "Schwank_K562",
            "U2OS": "Schwank_U2OS",
        }.get(cell, "Liu_HeLa")
    else:
        raise ValueError(f"unsupported source_study={source_study!r}")

    if group not in RELEASED_GROUPS:
        raise ValueError(f"group {group!r} is absent from released checkpoints")
    return group


def context_mapping_status(source_study: str, cell: str, editor_system: str) -> str:
    if source_study == "PRIDICT2" and editor_system == "PE2deltaRnH":
        return "prospective_hela_default_pe2deltarnh_unrepresented"
    if source_study == "PRIDICT2" and cell not in {
        "HEK293T",
        "K562",
        "K562-MLH1dn",
        "U2OS",
    }:
        return "prospective_hela_default"
    return "released_group_exact"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wide_table", required=True)
    parser.add_argument("--designs", required=True)
    parser.add_argument("--target_loci", required=True)
    parser.add_argument("--split", required=True)
    parser.add_argument("--out_dir", required=True)
    parser.add_argument("--cell", required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()

    wide = pd.read_parquet(
        args.wide_table,
        columns=[
            "observation_id",
            "design_id",
            "target_locus_id",
            *PROVENANCE_COLUMNS,
        ],
    )
    designs = pd.read_parquet(
        args.designs,
        columns=["design_id", "spacer", "rtt", "pbs", "edit_type", "edit_length"],
    ).set_index("design_id")
    loci = pd.read_parquet(args.target_loci).set_index("target_locus_id")["oriented_74nt_window"]

    split = pd.read_parquet(args.split)
    test = split[split.role == "test"][["observation_id"]].copy()
    merged = test.merge(wide, on="observation_id", how="left")
    assert merged.observation_id.is_unique, "duplicate observation_id in split"
    assert merged.design_id.notna().all(), "some test observations missing design_id"
    assert merged.target_locus_id.notna().all(), "some test observations missing locus"
    assert (merged.cell_line == args.cell).all(), "cell mismatch in split"

    merged["spacer"] = merged.design_id.map(designs["spacer"])
    merged["rtt"] = merged.design_id.map(designs["rtt"])
    merged["pbs"] = merged.design_id.map(designs["pbs"])
    merged["edit_type"] = merged.design_id.map(designs["edit_type"])
    merged["edit_length"] = merged.design_id.map(designs["edit_length"]).astype(int)
    merged["full_unedited"] = merged.target_locus_id.map(loci)
    assert merged.full_unedited.notna().all(), "missing oriented_74nt_window"
    merged["full_edited"] = merged.apply(
        lambda r: reconstruct_edited(r.full_unedited, r.rtt, r.edit_type, r.edit_length),
        axis=1,
    )

    editor_cols = merged.apply(
        lambda r: map_editor(r.source_study, r.editor_system), axis=1
    ).apply(pd.Series)
    merged = pd.concat([merged, editor_cols], axis=1)
    merged["scaffold_name"] = merged.scaffold_class.map(map_scaffold)
    merged["group"] = merged.apply(
        lambda r: group_name(r.source_study, r.cell_line), axis=1
    )
    merged["time"] = merged.apply(
        lambda r: cell_time(r.source_study, r.cell_line), axis=1
    )
    merged["context_mapping_status"] = merged.apply(
        lambda r: context_mapping_status(
            r.source_study, r.cell_line, r.editor_system
        ),
        axis=1,
    )
    merged["weight"] = 1.0
    merged["edited_frac"] = 0.0
    merged["indel_frac"] = 0.0

    out = merged[
        [
            "observation_id",
            "spacer",
            "rtt",
            "pbs",
            "full_unedited",
            "full_edited",
            "scaffold_name",
            "motif",
            "cas9_type",
            "cas9_pam",
            "rt_name",
            "pe_type",
            "group",
            "time",
            "weight",
            "edited_frac",
            "indel_frac",
            *PROVENANCE_COLUMNS,
            "context_mapping_status",
        ]
    ].copy()

    assert out.group.isin(RELEASED_GROUPS).all()
    sequence_columns = ["spacer", "rtt", "pbs", "full_unedited", "full_edited"]
    assert out[sequence_columns].notna().all().all()
    assert (out.time > 1).all()

    out_path = Path(args.out_dir) / f"seed_{args.seed}" / "input.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)
    print(f"wrote {out_path} rows={len(out)}")
    print(
        out.groupby(
            [
                "source_study",
                "cell_line",
                "editor_system",
                "scaffold_name",
                "group",
                "time",
                "context_mapping_status",
            ],
            dropna=False,
        )
        .size()
        .rename("rows")
        .to_string()
    )


if __name__ == "__main__":
    main()
