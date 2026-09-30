"""Submit the selected handle-compatible HEK3 genomic core to NCBI Primer-BLAST."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlencode

import requests


ROOT = Path(__file__).resolve().parents[6]
OLD = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_20260831"
OUT = Path(__file__).resolve().parent / "核验证据"
sys.path.insert(0, str(OLD))

from submit_primerblast import ENDPOINT, Summary  # noqa: E402


def main() -> None:
    data = json.loads((OLD / "short_genomic_primer_candidates_v4.json").read_text())
    locus = next(x for x in data["loci"] if x["locus"] == "HEK3")
    pair = locus["candidates"][15]
    assert pair["id"] == "HEK3_8ccad60740"
    payload = {
        "CMD": "request",
        "INPUT_SEQUENCE": locus["source_WT"],
        "PRIMER_LEFT_INPUT": pair["forward"],
        "PRIMER_RIGHT_INPUT": pair["reverse"],
        "PRIMER_PRODUCT_MIN": "150",
        "PRIMER_PRODUCT_MAX": "400",
        "PRIMER_NUM_RETURN": "1",
        "PRIMER_MIN_SIZE": "18",
        "PRIMER_OPT_SIZE": "21",
        "PRIMER_MAX_SIZE": "26",
        "PRIMER_MIN_TM": "59",
        "PRIMER_OPT_TM": "60",
        "PRIMER_MAX_TM": "62",
        "PRIMER_MAX_DIFF_TM": "1",
        "PRIMER_MIN_GC": "35",
        "PRIMER_MAX_GC": "65",
        "GC_CLAMP": "1",
        "POLYX": "3",
        "PRIMER_MAX_END_GC": "3",
        "TH_OLOGO_ALIGNMENT": "on",
        "PRIMER_MAX_SELF_ANY_TH": "45",
        "PRIMER_MAX_SELF_END_TH": "35",
        "PRIMER_PAIR_MAX_COMPL_ANY_TH": "42",
        "PRIMER_PAIR_MAX_COMPL_END_TH": "35",
        "PRIMER_MAX_HAIRPIN_TH": "42",
        "SEARCH_SPECIFIC_PRIMER": "on",
        "SEARCHMODE": "0",
        "PRIMER_SPECIFICITY_DATABASE": "refseq_representative_genomes",
        "ORGANISM": "Homo sapiens (taxid:9606)",
        "TOTAL_PRIMER_SPECIFICITY_MISMATCH": "2",
        "PRIMER_3END_SPECIFICITY_MISMATCH": "2",
        "MISMATCH_REGION_LENGTH": "5",
        "TOTAL_MISMATCH_IGNORE": "6",
        "MAX_TARGET_SIZE": "3000",
        "HITSIZE": "50000",
        "EVALUE": "30000",
        "WORD_SIZE": "7",
        "UNGAPPED_BLAST": "on",
        "MAX_CANDIDATE_PRIMER": "500",
        "MONO_CATIONS": "50",
        "DIVA_CATIONS": "1.5",
        "CON_DNTPS": "0.6",
        "CON_ANEAL_OLIGO": "50",
        "SALT_FORMULAR": "1",
        "TM_METHOD": "1",
        "LOW_COMPLEITY_FILTER": "on",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = OUT / "PrimerBLAST_HEK3_handle_candidate"
    prefix.with_suffix(".request.json").write_text(json.dumps(payload, indent=2) + "\n")
    response = requests.post(ENDPOINT, data=payload, timeout=(15, 55))
    response.raise_for_status()
    response.encoding = "utf-8"
    prefix.with_suffix(".submission.html").write_text(response.text)
    summary = Summary()
    summary.feed(response.text)
    output = {
        "candidate": pair,
        "http_status": response.status_code,
        "url": response.url,
        "fields": summary.fields,
        "refresh": summary.refresh,
        "links": [x for x in summary.links if "primertool" in x],
        "text": summary.text,
    }
    prefix.with_suffix(".submission.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"candidate_id": pair["id"], "url": response.url, "refresh": summary.refresh, "links": output["links"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
