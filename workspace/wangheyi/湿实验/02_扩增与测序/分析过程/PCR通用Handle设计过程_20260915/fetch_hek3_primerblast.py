"""Fetch and parse the previously authorized HEK3 Primer-BLAST result."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[6]
OLD = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_20260831"
OUT = Path(__file__).resolve().parent / "核验证据"
sys.path.insert(0, str(OLD))
from submit_primerblast import Summary  # noqa: E402


def main() -> None:
    submission = json.loads((OUT / "PrimerBLAST_HEK3_handle_candidate.submission.json").read_text())
    refresh = submission["refresh"]
    assert len(refresh) == 1
    url = refresh[0]["content"].split("URL=", 1)[1]
    parsed_url = urlparse(url)
    assert parsed_url.hostname == "www.ncbi.nlm.nih.gov"
    assert parsed_url.path == "/tools/primer-blast/primertool.cgi"
    response = subprocess.run(
        ["curl", "-L", "--fail", "--http1.1", "--connect-timeout", "30", "--max-time", "90", url],
        capture_output=True,
        check=True,
    )
    response_text = response.stdout.decode("utf-8-sig")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (OUT / f"PrimerBLAST_HEK3_handle_candidate_{stamp}.html").write_text(response_text)
    summary = Summary()
    summary.feed(response_text)
    result = {
        "url": url,
        "retrieved_utc": stamp,
        "fields": summary.fields,
        "refresh": summary.refresh,
        "links": summary.links,
        "text": summary.text,
    }
    (OUT / f"PrimerBLAST_HEK3_handle_candidate_{stamp}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    ready = "Products on potentially unintended templates" in summary.text
    print(json.dumps({
        "ready": ready,
        "refresh": summary.refresh,
        "result_json": f"PrimerBLAST_HEK3_handle_candidate_{stamp}.json",
        "result_html": f"PrimerBLAST_HEK3_handle_candidate_{stamp}.html",
        "text_tail": summary.text[-40:],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
