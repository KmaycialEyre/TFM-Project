"""Submit one authorized public-target Primer-BLAST job; no automatic polling."""

from __future__ import annotations

import argparse
import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode

import requests


WORK = Path(__file__).resolve().parent
ENDPOINT = "https://www.ncbi.nlm.nih.gov/tools/primer-blast/primertool.cgi"


class Summary(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = []
        self.links = []
        self.refresh = []
        self.text = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag in ("script", "style"):
            self.skip += 1
        if tag in ("input", "form"):
            self.fields.append(d)
        if tag == "a" and "href" in d:
            self.links.append(d["href"])
        if tag == "meta" and str(d.get("http-equiv", "")).lower() == "refresh":
            self.refresh.append(d)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.text.append(data.strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("locus", choices=["FANCF", "DNMT1", "HEK3", "EMX1"])
    parser.add_argument("--candidate", type=int, default=0)
    parser.add_argument("--input", default="genomic_primer_candidates.json")
    parser.add_argument("--label", default="")
    parser.add_argument("--transport", choices=["requests","curl"], default="requests")
    args = parser.parse_args()
    if args.label and not args.label.replace("_", "").isalnum():
        raise SystemExit("Label must contain only letters, numbers, or underscore")
    data = json.loads((WORK / args.input).read_text())
    locus = next(x for x in data["loci"] if x["locus"] == args.locus)
    pair = locus["candidates"][args.candidate]
    suffix = "_" + args.label if args.label else ""
    prefix = WORK / f"primerblast_{args.locus}_{args.candidate}{suffix}"
    if prefix.with_suffix(".html").exists():
        raise SystemExit("Existing submission response found; inspect it rather than submit again.")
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
        # HTML option values are zero-based: value 2 means 3 mismatches.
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
        "LOW_COMPLEXITY_FILTER": "on",
    }
    prefix.with_suffix(".request.json").write_text(json.dumps(payload, indent=2) + "\n")
    prefix.with_suffix(".provenance.json").write_text(json.dumps({
        "candidate_input": args.input, "candidate_array_index": args.candidate,
        "candidate_id": pair.get("id"), "locus": args.locus,
    }, indent=2) + "\n")
    if args.transport == "curl":
        completed = subprocess.run(["curl","-L","--fail","--http1.1","--max-time","55",
                                    "--data",urlencode(payload),ENDPOINT],
                                   capture_output=True,check=True)
        response_text = completed.stdout.decode("utf-8-sig")
        status, response_url = 200, ENDPOINT
    else:
        response = requests.post(ENDPOINT, data=payload, timeout=(15, 55))
        response.raise_for_status()
        response.encoding = "utf-8"
        response_text = response.text
        status, response_url = response.status_code, response.url
    prefix.with_suffix(".html").write_text(response_text)
    summary = Summary()
    summary.feed(response_text)
    output = {"http_status": status, "url": response_url, "transport":args.transport,
              "fields": summary.fields, "refresh": summary.refresh,
              "links": [x for x in summary.links if "primertool" in x or "RID" in x or "rid" in x],
              "text": summary.text}
    prefix.with_suffix(".response.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
