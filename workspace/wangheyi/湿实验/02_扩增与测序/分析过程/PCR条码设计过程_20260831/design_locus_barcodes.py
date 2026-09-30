"""Use a locus-specific 5-pair barcode codebook to optimize full primer QC.

The same five pairs are reused across the three biological replicates of a
locus, with assignment rotation in the sample map. There are still 40 oligos.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import random
import re

from design_barcodes import (BRIDGE_F, BRIDGE_R, LIMITS, N, RNA, SEED, THERMO,
                             WORK, balanced_set, hamming, lev, oligo_qc,
                             pair_qc, primer3, rc)


def select_one(locus, p, pool):
    rng = random.Random(SEED + sum(ord(x) for x in locus))
    cache_key = hashlib.sha256(json.dumps({
        "pair":p["pair"]["id"], "limits":LIMITS, "thermo":THERMO,
        "logic":"locus-specific-v1-8nt-2each-referenceDNA-Mg-not-calibrated",
    },sort_keys=True).encode()).hexdigest()
    cache_path = WORK/f"barcode_locus_{locus}_{cache_key[:10]}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text())
    accepted, qcs = {}, {}
    for direction, bridge in [("forward",BRIDGE_F),("reverse",BRIDGE_R)]:
        valid = []
        for i,b in enumerate(pool):
            q = oligo_qc(bridge+b+p["pair"][direction])
            if q is not None:
                score = q["primer3_hairpin_window60_max_Tm_C"]
                score += 2*max(0,-q["DNA_full_hairpin_60C_MFE_kcal_mol"])
                valid.append((b,score))
                qcs[direction,b] = q
            if i%400 == 0:
                print(locus,direction,i,"passing",len(valid),flush=True)
        valid.sort(key=lambda x:(x[1],x[0]))
        accepted[direction] = valid
        alphabets = ["".join(sorted({s[i] for s,_ in valid})) for i in range(N)]
        print(locus,direction,"passed",len(valid),"base coverage",alphabets,flush=True)
        if any(a != "ACGT" for a in alphabets):
            raise RuntimeError(f"{locus} {direction}: cannot cover all four bases; inspect primer-tail tradeoff")
    found = None
    for attempt in range(30):
        fset = balanced_set(accepted["forward"],rng)
        rset = balanced_set(accepted["reverse"],rng,avoid=fset)
        links = {}
        for f in fset:
            for r in rset:
                if lev(f,r) < 3 or lev(f,rc(r)) < 3:
                    continue
                q = pair_qc(BRIDGE_F+f+p["pair"]["forward"],
                            BRIDGE_R+r+p["pair"]["reverse"])
                if q is not None:
                    links[f,r] = q
        perms = []
        for perm in itertools.permutations(rset):
            if all((f,r) in links for f,r in zip(fset,perm)):
                score = max(links[f,r]["primer3_pair_dimer_window60_full_partner_max_Tm_C"]
                            for f,r in zip(fset,perm))
                perms.append((score,perm))
        if perms:
            perms.sort()
            found = (fset,list(perms[0][1]),links)
            break
    if found is None:
        raise RuntimeError(f"{locus}: no complete paired codebook passed full-primer QC")
    fs,rs,links = found
    codebook,oligos,pairs = [],[],[]
    for i,(f,r) in enumerate(zip(fs,rs),start=1):
        barcode_id = f"BC{i}"
        codebook.append({"locus":locus,"barcode_id":barcode_id,
                         "codebook_id":f"{locus}_{barcode_id}",
                         "F_tag_5to3":f,"R_tag_5to3":r})
        for d,tag in [("forward",f),("reverse",r)]:
            side = "F" if d=="forward" else "R"
            oligos.append({"oligo_id":f"{locus}_{barcode_id}_{side}",
                           "locus":locus,"barcode_id":barcode_id,"direction":side,
                           "bridge":BRIDGE_F if side=="F" else BRIDGE_R,
                           "barcode":tag,"genomic_core":p["pair"][d],
                           **qcs[d,tag]})
        pairs.append({"locus":locus,"barcode_id":barcode_id,**links[f,r]})
    result = {"cache_key":cache_key,"codebook":codebook,"oligos":oligos,
              "pair_metrics":pairs,"passing_counts":{k:len(v) for k,v in accepted.items()},
              "F_Hamming_matrix":[[hamming(a,b) for b in fs] for a in fs],
              "R_Hamming_matrix":[[hamming(a,b) for b in rs] for a in rs],
              "F_Levenshtein_matrix":[[lev(a,b) for b in fs] for a in fs],
              "R_Levenshtein_matrix":[[lev(a,b) for b in rs] for a in rs],
              "F_cycle_base_counts":[{b:sum(s[i]==b for s in fs) for b in "ACGT"} for i in range(N)],
              "R_cycle_base_counts":[{b:sum(s[i]==b for s in rs) for b in "ACGT"} for i in range(N)]}
    cache_path.write_text(json.dumps(result,indent=2)+"\n")
    print(locus,"complete codebook",json.dumps(codebook),flush=True)
    return result


def main():
    assert RNA.params_load_DNA_Mathews2004()
    config_path = WORK/"provisional_panel.json"
    config_bytes = config_path.read_bytes()
    config = json.loads(config_bytes)
    panel = {}
    for locus,spec in config["loci"].items():
        data = json.loads((WORK/spec["input"]).read_text())
        row = next(x for x in data["loci"] if x["locus"]==locus)
        p = row["candidates"][spec["candidate"]]
        panel[locus] = {"metadata":{k:v for k,v in row.items() if k!="candidates"},
                        "pair":p,"source":spec}
    pool = sorted({"".join(t) for t in itertools.permutations("AACCGGTT")})
    pool = [b for b in pool if not re.search(r"(.)\1\1",b) and lev(b,rc(b))>=4
            and b not in BRIDGE_F and b not in BRIDGE_R]
    results = {}
    for locus,p in panel.items():
        locus_pool = [b for b in pool if all(b not in p["pair"][d] and rc(b) not in p["pair"][d]
                                            for d in ("forward","reverse"))]
        results[locus] = select_one(locus,p,locus_pool)
    assert config_path.read_bytes() == config_bytes, "Panel changed during calculation; rerun with matching caches"
    output = {
        "status":"COMPUTATIONAL_DESIGN_PENDING_FINAL_RELEASE_AUDIT",
        "panel_config_sha256":hashlib.sha256(config_bytes).hexdigest(),
        "barcode_scheme":"5 locus-specific pairs, reused and rotated across 3 biological replicates",
        "seed":SEED,"barcode_length":N,"primer3_version":primer3.__version__,
        "vienna_version":RNA.__version__,"DNA_parameter_set":RNA.last_parameter_file(),
        "DNA_structure_temperature_C":60,"DNA_structure_salt_M":RNA.md().salt,
        "DNA_model_limit":"Full-length qualitative structure screening at reference salt, no PCR-specific Mg/concentration calibration; not a PCR yield guarantee",
        "primer3_conditions":THERMO,"limits":LIMITS,
        "window60_limit":"Supplemental overlapping windows/terminal anchors, not full-length Primer3 hairpin estimates for >60nt oligos",
        "panel":panel,
        "codebook":[b for x in results.values() for b in x["codebook"]],
        "oligos":[b for x in results.values() for b in x["oligos"]],
        "pair_metrics":[b for x in results.values() for b in x["pair_metrics"]],
        "codebook_metrics":{loc:{k:v for k,v in x.items() if k not in ("codebook","oligos","pair_metrics")}
                            for loc,x in results.items()},
    }
    (WORK/"barcode_design.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
    print("Completed 4 codebooks, 40 full oligos, 20 matched PCR pairs",flush=True)


if __name__ == "__main__":
    main()
