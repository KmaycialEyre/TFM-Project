"""Compare candidate full-primer tail compatibility before choosing an assay."""
import itertools
import json
import random
import re

from design_barcodes import WORK, RNA, BRIDGE_R, oligo_qc, lev, rc

RNA.params_load_DNA_Mathews2004()
data = json.loads((WORK/"short_genomic_primer_candidates_v3.json").read_text())
pool = sorted({"".join(x) for x in itertools.permutations("AACCGGTT")})
pool = [b for b in pool if not re.search(r"(.)\1\1",b) and lev(b,rc(b))>=4]
sample = random.Random(20260831).sample(pool,250)
results = []
for locus, indices in [("FANCF",[3,0,1,2,4]),("EMX1",[19,20])]:
    row = next(x for x in data["loci"] if x["locus"]==locus)
    for i in indices:
        p = row["candidates"][i]
        passing = [b for b in sample if oligo_qc(BRIDGE_R+b+p["reverse"]) is not None]
        r = {"locus":locus,"candidate":i,"id":p["id"],"reverse":p["reverse"],
             "passing_count":len(passing),"sample_size":len(sample),
             "base_coverage":["".join(sorted({b[k] for b in passing})) for k in range(8)]}
        results.append(r)
        print(json.dumps(r),flush=True)
(WORK/"tail_compatibility_probe.json").write_text(json.dumps(results,indent=2)+"\n")
