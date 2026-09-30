#!/usr/bin/env python3
"""Read-only checks for the reader-oriented plan and sequence supplement."""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
WET = BASE.parent
MAIN = BASE / "TFM_HeLa_PE2_实验方案_20260928.md"
ANNEX = BASE / "TFM_HeLa_PE2_执行附件_候选与引物_20260928.md"
PRIOR = BASE / "TFM_HeLa_PE2_课题方案与详细Protocol_20260928_修订版.md"
SELECTION = WET / "01_引导RNA设计/分析过程/selected_tfm_gradient16.json"
PCR = WET / "02_扩增与测序/分析过程/PCR通用Handle设计过程_20260915/handle_release.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rc(seq):
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def check_markdown(path):
    text = path.read_text()
    assert text.count("```") % 2 == 0
    assert "\ufffd" not in text
    for block in re.split(r"\n\s*\n", text):
        rows = [r for r in block.splitlines() if r.startswith("|")]
        assert len({r.count("|") for r in rows}) <= 1, rows[:2]
    for i, line in enumerate(text.splitlines()):
        if line.startswith("#"):
            assert text.splitlines()[i+1] == "", (path.name, i+1)
    links = []
    for link in re.findall(r"\]\(([^)]+)\)", text):
        if link.startswith(("http://", "https://", "#")):
            continue
        assert (path.parent / unquote(link)).exists(), link
        links.append(link)
    return len(links)


def audit():
    assert sha(PRIOR) == "6d745a8f0b61e8771e7375b110ccd3d82781f921196464beb056a95c62c0c20a"
    main, annex = MAIN.read_text(), ANNEX.read_text()
    visible = re.sub(r"\]\([^)]+\)", "]", main)
    forbidden = ("？", "?", "是否", "能否", "不得", "不能", "不要", "不应", "不按",
                 "不等于", "不构成", "不作为", "不预设", "保证", "必须", "禁止",
                 "预测结果表明", "实验结果显示", "预期现象", "预期结果")
    for phrase in forbidden:
        assert phrase not in visible, phrase
    for word in ("Protocol", "spacer", "scaffold", "handle", "index", "reads",
                 "rank", "barcode", "commit", "predicted_efficiency"):
        assert not re.search(r"\b" + word + r"\b", visible), word
    assert not re.search(r"[ACGT]{10,}", visible)
    assert re.findall(r"^## (\d+) ", main, re.M) == [str(i) for i in range(1, 11)]
    assert len(main) < len(PRIOR.read_text()) * 0.45

    records = json.loads(SELECTION.read_text())["selected_records"]
    ranks = defaultdict(list)
    for row in records:
        locus = row["locus"]
        ranks[locus].append(row["rank"])
        name = f'{locus}-{len(ranks[locus])}'
        assert f'| {name} | `{row["pbs"]}` | `{row["rtt"]}` |' in annex, name
        assert row["spacer"] in annex and row["scaffold"] in annex
        assert row["extension"] == row["rtt"] + row["pbs"]
    for locus, values in ranks.items():
        expected = "| " + locus + " | " + " | ".join(map(str, values)) + " |"
        assert expected in annex
    pcr = json.loads(PCR.read_text())
    for row in pcr["oligos"]:
        seq = row["order_sequence_5to3"]
        assert set(seq) <= set("ACGT")
        assert len(seq) == row["length_nt"]
        assert seq in annex
        assert row["genomic_core"] in annex
    for locus, row in pcr["loci"].items():
        wt, edit = row["amplicon_WT"], row["amplicon_programmed_edit"]
        diff = [i for i, (a,b) in enumerate(zip(wt,edit)) if a != b]
        assert len(diff) == 1 and len(wt) == len(edit)
        i = diff[0]
        size = row["PCR1_complete_product_length_bp"]
        assert f'| {locus} | {wt[i]}→{edit[i]} | {size} bp |' in main
        oligos = {p["direction"]: p for p in pcr["oligos"] if p["locus"] == locus}
        f,r = oligos["F"], oligos["R"]
        full = f["universal_handle"] + f["spacer"] + wt + rc(r["spacer"]) + rc(r["universal_handle"])
        assert len(full) == size
        fdist, rdist = i+1-len(f["genomic_core"]), len(wt)-len(r["genomic_core"])-i
        assert f'| {locus} | {fdist} bp | {rdist} bp |' in annex
    for phrase in ("5×10⁴", "500 μL", "60%–70%", "72±2 h", "375 ng", "125 ng",
                   "20 ng/μL", "100 ng", "25 μL", "16 μL", "95°C，3 min",
                   "95°C，15 s", "72°C，20 s", "30 个循环", "PE250", "100,000",
                   "10,000", "Q≥30", "41 bp", "Spearman", "0.05",
                   "72 孔", "72 柱", "120 管", "63 管", "183 管", "30 个", "48 组"):
        assert phrase in main, phrase
    link_count = check_markdown(MAIN) + check_markdown(ANNEX)
    return {
        "status": "PASS",
        "scope": "Editorial revision, local design correspondence, key parameters, counts and Markdown links",
        "documents": {p.name: {"sha256": sha(p), "characters": len(p.read_text())}
                      for p in (MAIN, ANNEX, PRIOR)},
        "prior_preserved": True,
        "main_reduction_percent": round((1-len(main)/len(PRIOR.read_text()))*100, 1),
        "main_question_sentences": 0,
        "main_flagged_defensive_phrases": 0,
        "main_long_nucleotide_sequences": 0,
        "sequence_supplement": {"candidates": len(records), "primers": len(pcr["oligos"]),
                                "loci": len(pcr["loci"]), "source_sha256":
                                {"candidates": sha(SELECTION), "pcr": sha(PCR)}},
        "plan_counts": {"main_cells": 60, "all_cells": 72, "gDNA_columns": 72,
                        "main_PCR": 120, "control_PCR": 63, "all_PCR": 183,
                        "main_libraries": 30, "control_libraries": 9, "UDI_slots": 48},
        "local_links_checked": link_count
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
