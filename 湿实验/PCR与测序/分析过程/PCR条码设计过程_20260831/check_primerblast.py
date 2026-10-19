"""Read the status/result URL returned by a prior Primer-BLAST submission."""

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from submit_primerblast import Summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("locus", choices=["FANCF", "DNMT1", "HEK3", "EMX1"])
    parser.add_argument("--candidate", type=int, default=0)
    parser.add_argument("--label", default="")
    parser.add_argument("--transport", choices=["requests","curl"], default="requests")
    parser.add_argument("--brief", action="store_true")
    args = parser.parse_args()
    if args.label and not args.label.replace("_", "").isalnum():
        raise SystemExit("Label must contain only letters, numbers, or underscore")
    work = Path(__file__).resolve().parent
    suffix = "_" + args.label if args.label else ""
    prefix = work / f"primerblast_{args.locus}_{args.candidate}{suffix}"
    submitted = json.loads(prefix.with_suffix(".response.json").read_text())
    urls = [x["action"] for x in submitted["fields"] if x.get("method") == "GET" and "action" in x]
    assert len(urls) == 1
    url = urls[0]
    assert urlparse(url).hostname == "www.ncbi.nlm.nih.gov"
    assert urlparse(url).path == "/tools/primer-blast/primertool.cgi"
    if args.transport == "curl":
        completed = subprocess.run(["curl","-L","--fail","--http1.1","--max-time","55",url],
                                   capture_output=True,check=True)
        response_text = completed.stdout.decode("utf-8-sig")
        response_url = url
    else:
        response = requests.get(url, timeout=(15, 55))
        response.raise_for_status()
        response.encoding = "utf-8"
        response_text = response.text
        response_url = response.url
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = work / f"primerblast_{args.locus}_{args.candidate}{suffix}_{stamp}"
    base.with_suffix(".html").write_text(response_text)
    parsed = Summary()
    parsed.feed(response_text)
    result = {"url": response_url, "transport":args.transport, "retrieved_utc": stamp, "fields": parsed.fields,
              "refresh": parsed.refresh, "links": parsed.links, "text": parsed.text}
    base.with_suffix(".json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("saved", base.name)
    if args.brief and "Products on potentially unintended templates" in parsed.text:
        start = parsed.text.index("Products on potentially unintended templates")
        end = next((i for i in range(start+1,len(parsed.text))
                    if parsed.text[i]=="Products on target templates"),len(parsed.text))
        print("\n".join(parsed.text[start:end]))
    else:
        print("\n".join(parsed.text))


if __name__ == "__main__":
    main()
