"""Deterministic paired 8-nt inline barcode design, with source-linked full oligo QC.

Genomic-binding Tm: Primer3. Full >60nt secondary structure: ViennaRNA with
DNA Mathews2004 parameters (explicitly NOT the default RNA parameter set).
Primer3 60nt sliding-window checks are supplemental and labelled as such.
This produces a computational design, not a wet-PCR performance guarantee.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import re
from functools import lru_cache
from pathlib import Path

import primer3
import RNA

from design_genomic_primers import WORK, rc
from design_short_primers import BRIDGE_F, BRIDGE_R

SEED = 20260831
N = 8
THERMO = dict(mv_conc=50, dv_conc=1.5, dntp_conc=0.6, dna_conc=50, temp_c=37)
LIMITS = {"max_60nt_window_hairpin_Tm_C": 48.0,
          "max_60nt_window_full_partner_dimer_Tm_C": 45.0,
          "max_3prime_end_Tm_C": 35.0,
          "max_exact_3prime_complement_bases": 5,
          "max_Tm_if_terminal_complement_is_5nt_C": 25.0,
          "min_DNA_full_hairpin_MFE_at_60C_kcal_mol": -3.0,
          "min_barcode_Levenshtein_distance_each_end": 4,
          "max_barcode_homopolymer": 2}


@lru_cache(maxsize=None)
def lev(a, b):
    row = list(range(len(b)+1))
    for i, x in enumerate(a, start=1):
        nxt = [i]
        for j, y in enumerate(b, start=1):
            nxt.append(min(nxt[-1]+1, row[j]+1, row[j-1]+(x != y)))
        row = nxt
    return row[-1]


def hamming(a, b):
    assert len(a) == len(b)
    return sum(x != y for x, y in zip(a, b))


def terminal_complement(a, b):
    """Longest perfectly complementary 3prime suffix of a anywhere in b."""
    return max([0] + [k for k in range(1, len(a)+1) if rc(a[-k:]) in b])


def windows(seq):
    if len(seq) <= 60:
        return [seq]
    return [seq[i:i+60] for i in range(len(seq)-59)]


def parse_pairs(dot):
    stack, pairs = [], []
    for i, s in enumerate(dot.replace("&", "")):
        if s == "(":
            stack.append(i)
        elif s == ")":
            pairs.append((stack.pop(), i))
    assert not stack
    return pairs


def dna_mfe(seq):
    # params_load_DNA must precede RNA.md construction (DNA geometry).
    md = RNA.md()
    md.temperature = 60.0
    fc = RNA.fold_compound(seq, md)
    structure, mfe = fc.mfe_dimer() if "&" in seq else fc.mfe()
    return structure, float(mfe)


def oligo_qc(seq):
    terminal = terminal_complement(seq, seq)
    if terminal > LIMITS["max_exact_3prime_complement_bases"]:
        return None
    # Only the first argument is truncated; the partner remains full length.
    # A 3prime-anchored supplemental check, NOT a full-primer hairpin check.
    end = primer3.calc_end_stability(seq[-60:], seq, **THERMO).tm
    if end > LIMITS["max_3prime_end_Tm_C"]:
        return None
    if terminal == 5 and end > LIMITS["max_Tm_if_terminal_complement_is_5nt_C"]:
        return None
    hp = max(primer3.calc_hairpin(x, **THERMO).tm for x in windows(seq))
    if hp > LIMITS["max_60nt_window_hairpin_Tm_C"]:
        return None
    any_tm = max(primer3.calc_heterodimer(w,seq,**THERMO).tm for w in windows(seq))
    if any_tm > LIMITS["max_60nt_window_full_partner_dimer_Tm_C"]:
        return None
    dot, mfe = dna_mfe(seq)
    if mfe < LIMITS["min_DNA_full_hairpin_MFE_at_60C_kcal_mol"]:
        return None
    pairs = parse_pairs(dot)
    paired_3prime = sum(any(i == k or j == k for i,j in pairs)
                        for k in range(len(seq)-3, len(seq)))
    # Full-length homodimer folding supplements the Primer3 terminal test.
    homodot, homomfe = dna_mfe(seq+"&"+seq)
    homo_pairs = [(i,j) for i,j in parse_pairs(homodot) if i < len(seq) <= j]
    homo_end = sum(1 for i,j in homo_pairs
                   if i >= len(seq)-3 or j >= 2*len(seq)-3)
    # Mere terminal pairing in a weak MFE conformer at 1.021 M reference salt
    # is not a validated PCR failure rule. Record it; reject a strong terminal
    # interacting structure, also retaining explicit Primer3 end-Tm filters.
    homo_delta = homomfe - 2*mfe
    if homo_end >= 3 and homo_delta < -6:
        return None
    return {"length_nt": len(seq), "sequence": seq,
            "primer3_hairpin_window60_max_Tm_C": hp,
            "primer3_self_dimer_window60_full_partner_max_Tm_C": any_tm,
            "primer3_3prime_anchor60_vs_full_self_Tm_C": end,
            "self_exact_terminal_complement_nt": terminal,
            "DNA_full_hairpin_60C_MFE_kcal_mol": mfe,
            "DNA_full_hairpin_structure": dot,
            "DNA_full_hairpin_terminal3_paired_bases": paired_3prime,
            "DNA_full_homodimer_60C_MFE_kcal_mol": homomfe,
            "DNA_full_homodimer_structure": homodot,
            "DNA_full_homodimer_interstrand_pairs": len(homo_pairs),
            "DNA_full_homodimer_terminal3_interstrand_pairs": homo_end}


def pair_qc(f, r):
    complement = max(terminal_complement(f,r), terminal_complement(r,f))
    end_fr = primer3.calc_end_stability(f[-60:], r, **THERMO).tm
    end_rf = primer3.calc_end_stability(r[-60:], f, **THERMO).tm
    if complement > LIMITS["max_exact_3prime_complement_bases"] or max(end_fr,end_rf) > 35:
        return None
    if complement == 5 and max(end_fr,end_rf) > LIMITS["max_Tm_if_terminal_complement_is_5nt_C"]:
        return None
    any_tm = max([primer3.calc_heterodimer(w,r,**THERMO).tm for w in windows(f)]
                 + [primer3.calc_heterodimer(w,f,**THERMO).tm for w in windows(r)])
    if any_tm > LIMITS["max_60nt_window_full_partner_dimer_Tm_C"]:
        return None
    dot, mfe = dna_mfe(f+"&"+r)
    pairs = [(i,j) for i,j in parse_pairs(dot) if i < len(f) <= j]
    end_pairs = sum(1 for i,j in pairs if i >= len(f)-3 or j >= len(f)+len(r)-3)
    delta_mfe = mfe-dna_mfe(f)[1]-dna_mfe(r)[1]
    if end_pairs >= 3 and delta_mfe < -6:
        return None
    return {"full_pair_exact_terminal_complement_nt": complement,
            "primer3_F_anchor60_vs_full_R_end_Tm_C": end_fr,
            "primer3_R_anchor60_vs_full_F_end_Tm_C": end_rf,
            "primer3_pair_dimer_window60_full_partner_max_Tm_C": any_tm,
            "DNA_full_heterodimer_60C_MFE_kcal_mol": mfe,
            "DNA_full_heterodimer_structure": dot,
            "DNA_heterodimer_minus_monomers_MFE_60C": delta_mfe,
            "DNA_full_heterodimer_interstrand_pairs": len(pairs),
            "DNA_full_heterodimer_terminal3_interstrand_pairs": end_pairs}


def balanced_set(pool, rng, avoid=()):
    """Find 5 barcodes with 20-40% each base at every barcode cycle."""
    tags = [x[0] for x in pool]
    # All candidates passed QC; search among the best 600 to avoid one poor tail.
    tags = tags[:600]
    if len(tags) < 5:
        raise RuntimeError(f"Only {len(tags)} passing barcodes; revise primer design or document filter tradeoffs")
    for trial in range(180000):
        chosen = [rng.choice(tags)]
        for size in range(1,5):
            remaining = 4-size
            candidates = []
            for b in rng.sample(tags, min(len(tags),160)):
                if b in chosen or b in avoid:
                    continue
                if any(lev(b,c) < 4 or lev(b,rc(c)) < 3 for c in chosen):
                    continue
                if any(max(sum(s[i] == base for s in chosen+[b]) for base in "ACGT") > 2
                       or len({s[i] for s in chosen+[b]}) + remaining < 4
                       for i in range(N)):
                    continue
                candidates.append(b)
            if not candidates:
                break
            chosen.append(rng.choice(candidates[:20]))
        if len(chosen) == 5:
            return chosen
    raise RuntimeError(f"No balanced codebook found in {len(pool)} passing tags")


def main():
    assert RNA.params_load_DNA_Mathews2004()
    assert "DNA" in RNA.last_parameter_file()
    config_path = WORK/"provisional_panel.json"
    config = json.loads(config_path.read_text())
    panel = {}
    for locus, spec in config["loci"].items():
        data = json.loads((WORK/spec["input"]).read_text())
        row = next(x for x in data["loci"] if x["locus"] == locus)
        pair = row["candidates"][spec["candidate"]]
        panel[locus] = {"metadata": {k:v for k,v in row.items() if k != "candidates"},
                        "pair": pair, "source": spec}
    pool = sorted({"".join(t) for t in itertools.permutations("AACCGGTT")})
    pool = [b for b in pool if not re.search(r"(.)\1\1",b)
            and lev(b,rc(b)) >= 4
            and b not in BRIDGE_F and b not in BRIDGE_R
            and all(b not in p["pair"][d] and rc(b) not in p["pair"][d]
                    for p in panel.values() for d in ("forward","reverse"))]
    print("initial 8nt code pool", len(pool), flush=True)
    accepted, qcs = {}, {}
    for direction, bridge in [("forward",BRIDGE_F),("reverse",BRIDGE_R)]:
        valid = []
        for i,b in enumerate(pool):
            metrics = {}
            for locus,p in panel.items():
                q = oligo_qc(bridge+b+p["pair"][direction])
                if q is None:
                    break
                metrics[locus] = q
            if len(metrics) == len(panel):
                score = max(q["primer3_hairpin_window60_max_Tm_C"] for q in metrics.values())
                score += sum(max(0,-q["DNA_full_hairpin_60C_MFE_kcal_mol"]) for q in metrics.values())
                valid.append((b,score))
                qcs[direction,b] = metrics
            if i%200 == 0:
                print(direction,i,"passing",len(valid),flush=True)
        valid.sort(key=lambda x: (x[1],x[0]))
        accepted[direction] = valid
        print(direction,"passing total",len(valid),flush=True)
    checkpoint = {"passing_counts": {k:len(v) for k,v in accepted.items()},
                  "accepted": accepted}
    (WORK/"barcode_pool_qc.json").write_text(json.dumps(checkpoint,indent=2)+"\n")
    rng = random.Random(SEED)
    found = None
    for attempt in range(20):
        fset = balanced_set(accepted["forward"],rng)
        rset = balanced_set(accepted["reverse"],rng,avoid=fset)
        links = {}
        for f in fset:
            for r in rset:
                if lev(f,r) < 3 or lev(f,rc(r)) < 3:
                    continue
                qs = {}
                for locus,p in panel.items():
                    q = pair_qc(BRIDGE_F+f+p["pair"]["forward"],
                                BRIDGE_R+r+p["pair"]["reverse"])
                    if q is None:
                        break
                    qs[locus] = q
                if len(qs) == len(panel):
                    links[f,r] = qs
        for perm in itertools.permutations(rset):
            if all((f,r) in links for f,r in zip(fset,perm)):
                found = (fset,list(perm),links)
                break
        if found:
            break
    if found is None:
        raise RuntimeError("No paired barcode set passed complete matched-PCR pair checks")
    fs,rs,links = found
    codebook = [{"barcode_id": f"BC{i+1}","F_tag_5to3": f,"R_tag_5to3": r}
                for i,(f,r) in enumerate(zip(fs,rs))]
    oligos, pair_metrics = [], []
    for locus,p in panel.items():
        for b in codebook:
            for d in ("forward","reverse"):
                side = "F" if d == "forward" else "R"
                tag = b[f"{side}_tag_5to3"]
                q = qcs[d,tag][locus]
                oligos.append({"oligo_id": f"{locus}_{b['barcode_id']}_{side}",
                               "locus": locus,"barcode_id": b["barcode_id"],
                               "direction": side,"barcode":tag,
                               "bridge": BRIDGE_F if d == "forward" else BRIDGE_R,
                               "genomic_core": p["pair"][d], **q})
            pair_metrics.append({"locus":locus,"barcode_id":b["barcode_id"],
                                 **links[b["F_tag_5to3"],b["R_tag_5to3"]][locus]})
    output = {
        "status": "COMPUTATIONAL_BARCODE_DESIGN_PENDING_FINAL_PANEL_RELEASE",
        "panel_config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "seed": SEED,"barcode_length": N,"primer3_version": primer3.__version__,
        "vienna_version": RNA.__version__,"DNA_parameter_set":RNA.last_parameter_file(),
        "DNA_structure_temperature_C":60,
        "DNA_structure_salt_M":RNA.md().salt,
        "DNA_model_limit": "Qualitative full-length structure screen at parameter reference salt, no PCR-specific Mg/concentration calibration; no guarantee of wet-lab success",
        "primer3_conditions":THERMO,"limits":LIMITS,
        "window60_limit": "Overlapping 60nt windows and terminal-anchored checks are supplemental, not full-primer Primer3 melting-temperature estimates",
        "initial_barcode_count":len(pool),"passing_counts":checkpoint["passing_counts"],
        "codebook":codebook,"panel":panel,"oligos":oligos,"pair_metrics":pair_metrics,
        "F_Hamming_matrix":[[hamming(a,b) for b in fs] for a in fs],
        "R_Hamming_matrix":[[hamming(a,b) for b in rs] for a in rs],
        "F_Levenshtein_matrix":[[lev(a,b) for b in fs] for a in fs],
        "R_Levenshtein_matrix":[[lev(a,b) for b in rs] for a in rs],
        "F_cycle_base_counts":[{b:sum(s[i]==b for s in fs) for b in "ACGT"} for i in range(N)],
        "R_cycle_base_counts":[{b:sum(s[i]==b for s in rs) for b in "ACGT"} for i in range(N)],
    }
    (WORK/"barcode_design.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(codebook,indent=2),flush=True)
    print("Saved 40 complete oligos and 20 pair checks",flush=True)


if __name__ == "__main__":
    main()
