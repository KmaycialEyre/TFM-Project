"""Deterministically redesign locus-specific 8-nt barcodes for no-bridge primers."""
from __future__ import annotations

import itertools
import json
import random
import re
import sys
from pathlib import Path

import RNA


ROOT = Path(__file__).resolve().parents[6]
OLD_PROCESS = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_20260831"
OLD_RELEASE = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831/design_release.json"
OUT = Path(__file__).resolve().parent / "barcode_design_no_bridge.json"
sys.path.insert(0, str(OLD_PROCESS))

from design_barcodes import (  # noqa: E402
    LIMITS, N, SEED, THERMO, hamming, lev, oligo_qc,
    pair_qc, primer3, rc,
)


def balanced_set_min3(valid: list[tuple[str, float]], rng: random.Random, avoid=()) -> list[str]:
    """Select five tags with 3-4 bases/cycle and no base above 40%."""
    tags = [x[0] for x in valid[:1000]]
    for _ in range(300000):
        chosen = [rng.choice(tags)]
        for size in range(1, 5):
            remaining = 4 - size
            candidates = []
            for barcode in rng.sample(tags, min(len(tags), 240)):
                if barcode in chosen or barcode in avoid:
                    continue
                if any(lev(barcode, other) < 4 or lev(barcode, rc(other)) < 3 for other in chosen):
                    continue
                trial = chosen + [barcode]
                if any(max(sum(s[i] == base for s in trial) for base in "ACGT") > 2 for i in range(N)):
                    continue
                if any(len({s[i] for s in trial}) + remaining < 3 for i in range(N)):
                    continue
                candidates.append(barcode)
            if not candidates:
                break
            chosen.append(rng.choice(candidates[:40]))
        if len(chosen) == 5 and all(len({s[i] for s in chosen}) >= 3 for i in range(N)):
            return chosen
    raise RuntimeError("No 5-tag set with >=3 bases/cycle was found")


def select_locus(locus: str, forward_core: str, reverse_core: str, pool: list[str]) -> dict:
    rng = random.Random(SEED + 10000 + sum(ord(x) for x in locus))
    accepted, metrics = {}, {}
    for direction, core in (("forward", forward_core), ("reverse", reverse_core)):
        valid = []
        for barcode in pool:
            q = oligo_qc(barcode + core)
            if q is None:
                continue
            score = (
                q["primer3_hairpin_window60_max_Tm_C"]
                + max(0.0, q["primer3_self_dimer_window60_full_partner_max_Tm_C"])
                + 2 * max(0.0, -q["DNA_full_hairpin_60C_MFE_kcal_mol"])
            )
            valid.append((barcode, score))
            metrics[direction, barcode] = q
        valid.sort(key=lambda x: (x[1], x[0]))
        accepted[direction] = valid
        assert len(valid) >= 600, (locus, direction, len(valid))
        assert all(len({s[i] for s, _ in valid}) >= 3 for i in range(N))

    found = None
    for _ in range(80):
        fset = balanced_set_min3(accepted["forward"], rng)
        rset = balanced_set_min3(accepted["reverse"], rng, avoid=fset)
        links = {}
        for f in fset:
            for r in rset:
                if lev(f, r) < 3 or lev(f, rc(r)) < 3:
                    continue
                q = pair_qc(f + forward_core, r + reverse_core)
                if q is not None:
                    links[f, r] = q
        candidates = []
        for permutation in itertools.permutations(rset):
            if all((f, r) in links for f, r in zip(fset, permutation)):
                score = max(
                    links[f, r]["primer3_pair_dimer_window60_full_partner_max_Tm_C"]
                    for f, r in zip(fset, permutation)
                )
                candidates.append((score, permutation))
        if candidates:
            candidates.sort()
            found = (fset, list(candidates[0][1]), links)
            break
    if found is None:
        raise RuntimeError(f"{locus}: no no-bridge codebook passed")

    fset, rset, links = found
    codebook, oligos, pairs = [], [], []
    for i, (f, r) in enumerate(zip(fset, rset), start=1):
        barcode_id = f"BC{i}"
        codebook.append({
            "locus": locus,
            "barcode_id": barcode_id,
            "codebook_id": f"{locus}_{barcode_id}",
            "F_tag_5to3": f,
            "R_tag_5to3": r,
        })
        for direction, barcode, core in (
            ("F", f, forward_core), ("R", r, reverse_core)
        ):
            oligos.append({
                "oligo_id": f"{locus}_{barcode_id}_{direction}",
                "locus": locus,
                "barcode_id": barcode_id,
                "direction": direction,
                "barcode": barcode,
                "genomic_core": core,
                **metrics["forward" if direction == "F" else "reverse", barcode],
            })
        pairs.append({"locus": locus, "barcode_id": barcode_id, **links[f, r]})

    return {
        "codebook": codebook,
        "oligos": oligos,
        "pair_metrics": pairs,
        "passing_counts": {key: len(value) for key, value in accepted.items()},
        "F_Hamming_matrix": [[hamming(a, b) for b in fset] for a in fset],
        "R_Hamming_matrix": [[hamming(a, b) for b in rset] for a in rset],
        "F_Levenshtein_matrix": [[lev(a, b) for b in fset] for a in fset],
        "R_Levenshtein_matrix": [[lev(a, b) for b in rset] for a in rset],
        "F_cycle_base_counts": [{base: sum(s[i] == base for s in fset) for base in "ACGT"} for i in range(N)],
        "R_cycle_base_counts": [{base: sum(s[i] == base for s in rset) for base in "ACGT"} for i in range(N)],
    }


def main() -> None:
    assert RNA.params_load_DNA_Mathews2004()
    old = json.loads(OLD_RELEASE.read_text())
    pool = sorted({"".join(x) for x in itertools.permutations("AACCGGTT")})
    pool = [b for b in pool if not re.search(r"(.)\1\1", b) and lev(b, rc(b)) >= 4]
    results = {}
    for locus in old["loci"]:
        ref = old["references"][locus]
        locus_pool = [
            b for b in pool
            if all(b not in ref[side] and rc(b) not in ref[side] for side in ("forward", "reverse"))
        ]
        results[locus] = select_locus(locus, ref["forward"], ref["reverse"], locus_pool)

    output = {
        "status": "PASS_COMPUTATIONAL_ONLY",
        "architecture": "8nt inline barcode-genomic core",
        "supplier_bridge_present": False,
        "seed": SEED + 10000,
        "primer3_version": primer3.__version__,
        "vienna_version": RNA.__version__,
        "DNA_parameter_set": RNA.last_parameter_file(),
        "limits": LIMITS,
        "primer3_conditions": THERMO,
        "codebook": [x for result in results.values() for x in result["codebook"]],
        "oligos": [x for result in results.values() for x in result["oligos"]],
        "pair_metrics": [x for result in results.values() for x in result["pair_metrics"]],
        "codebook_metrics": {
            locus: {key: value for key, value in result.items() if key not in {"codebook", "oligos", "pair_metrics"}}
            for locus, result in results.items()
        },
    }
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "status": output["status"],
        "supplier_bridge_present": False,
        "oligos": len(output["oligos"]),
        "pairs": len(output["pair_metrics"]),
        "passing_counts": {locus: results[locus]["passing_counts"] for locus in old["loci"]},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
