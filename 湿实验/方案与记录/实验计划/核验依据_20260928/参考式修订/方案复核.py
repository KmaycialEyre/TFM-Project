#!/usr/bin/env python3
"""Read-only document and design checks for the reference-style plan."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
MAIN = BASE / "TFM_HeLa_PE2_课题方案_20260928.md"
ANNEX = BASE / "TFM_HeLa_PE2_课题方案_执行附件_20260928.md"
PRIOR = BASE / "TFM_HeLa_PE2_实验方案_20260928.md"
OLD_ANNEX = BASE / "TFM_HeLa_PE2_执行附件_候选与引物_20260928.md"
TEMPLATE = Path("/Users/kmaycial/Desktop/王赫逸Mac/大学资料/科研工作/课题设计/MUX/MUX预实验方案/模板/230213-课题方案（贾佳馨）.docx")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit():
    assert sha(TEMPLATE) == "d38fe0ca492bef2c6206ff6057a6460071e2a9d28fcdaaa1cc16b6b44e2e6540"
    assert sha(PRIOR) == "85c50629dfdeea6c9708aafbc0118c3c748b5641d118d4251f45f245022d4099"
    assert sha(OLD_ANNEX) == "47744b2e7874b3ced8fce2324c79fbe01bd8f3f03674d8e51a44a9ab30b3cf93"
    main, annex = MAIN.read_text(), ANNEX.read_text()
    assert annex == (OLD_ANNEX.read_text()
                     .replace("TFM_HeLa_PE2_实验方案_20260928.md",
                              "TFM_HeLa_PE2_课题方案_20260928.md")
                     .replace("**引导序列 → RNA 骨架 → RTT → PBS**",
                              "表达盒依次由引导序列、RNA 骨架、RTT 和 PBS 组成。"))
    assert re.findall(r"^## (\d+) ", main, re.M) == [str(i) for i in range(1,11)]
    subparts = re.findall(r"^### (\d+)\.(\d+) ([^\n]+)\n(.*?)(?=^##|\Z)",
                         main, re.M | re.S)
    assert len(subparts) == 22
    for group, number, title, content in subparts:
        assert content.count("**Protocol**") == 1, title
        summary, protocol = content.split("**Protocol**")
        assert re.search(r"^a\. ", summary, re.M), title
        assert re.search(r"^b\. ", summary, re.M), title
        assert re.search(r"^1\. ", protocol, re.M), title
    visible = re.sub(r"\]\([^)]+\)", "]", main)
    assert not re.search(r'[“”「」『』"＝÷]', main + annex)
    assert not re.search(r"[^\n|]*—[^\n|]+—", visible)
    for phrase in ("？", "?", "是否", "能否", "不得", "不能", "不按", "不应",
                   "随机", "盲码", "盲法", "检出限", "定量限", "a/b", "a、b 两次",
                   "阳性对照", "荧光报告", "预期结果", "实验结果显示"):
        assert phrase not in visible, phrase
    for stale in ("30 个主实验文库", "120 管", "72 个细胞", "48 组", "P/T", "M0", "M1"):
        assert stale not in main, stale
    assert not re.search(r"[ACGT]{10,}", visible)
    assert main.index("## 项目概述") < main.index("## 1 ") < main.index("## 参考文献")
    for value in ("60 个细胞样品", "60 管主实验 PCR", "15 个主实验文库",
                  "375 ng", "125 ng", "500 μL", "5×10⁴", "72±2 h",
                  "20 ng/μL", "100 ng", "25 μL", "16 μL", "50 μL",
                  "30 个循环", "95°C，3 min", "72°C，20 s", "0.40 g", "20 mL",
                  "120 V", "20–25 min", "45 μL DB", "40 μL", "100,000", "10,000", "41 bp"):
        assert value in main, value
    selection = json.loads((BASE.parent / "01_引导RNA设计/分析过程/selected_tfm_gradient16.json").read_text())
    for row in selection["selected_records"]:
        assert row["pbs"] in annex and row["rtt"] in annex and row["spacer"] in annex
    pcr = json.loads((BASE.parent / "02_扩增与测序/分析过程/PCR通用Handle设计过程_20260915/handle_release.json").read_text())
    for row in pcr["oligos"]:
        assert row["order_sequence_5to3"] in annex
    for locus, data in pcr["loci"].items():
        assert f'| {locus} | 2 条 | {data["PCR1_complete_product_length_bp"]} bp |' in main

    count_links = 0
    for path in (MAIN, ANNEX):
        body = path.read_text()
        assert body.count("```") % 2 == 0
        for block in re.split(r"\n\s*\n", body):
            rows = [l for l in block.splitlines() if l.startswith("|")]
            assert len({l.count("|") for l in rows}) <= 1
        for i, line in enumerate(body.splitlines()):
            if line.startswith("#"):
                assert body.splitlines()[i+1] == "", (path.name, i+1)
        for target in re.findall(r"\]\(([^)]+)\)", body):
            if target.startswith(("https://","http://","#")):
                continue
            assert (path.parent / unquote(target)).exists(), target
            count_links += 1
    return {
        "status": "PASS",
        "scope": "Reference-derived structure, preserved parameters, one-PCR sample counts, sequences and file links",
        "main_sha256": sha(MAIN),
        "main_characters": len(main),
        "annex_sha256": sha(ANNEX),
        "reference_docx_sha256": sha(TEMPLATE),
        "prior_main_and_annex_preserved": True,
        "modules": 10,
        "subsections": 22,
        "protocols": 22,
        "each_subsection_has_research_items_and_protocol": True,
        "sample_counts": {"main_cells": 4*5*3, "main_gDNA": 4*5*3,
                          "main_PCR": 4*5*3, "main_libraries": 5*3,
                          "PCR_water_controls_per_batch": 4},
        "source_correspondence": {"candidates":16, "PCR_primers":8, "loci":4},
        "local_links_checked": count_links,
        "main_long_sequences": 0,
        "main_question_sentences": 0,
        "editorial_checks": {"quotation_marks_removed": True,
                             "prose_chains_replaced": True,
                             "elementary_formulas_replaced_with_purpose": True},
        "changes": ["one PCR per gDNA as confirmed by user",
                    "removed extra randomization, blinding and added experimental-control panel",
                    "22 operational protocols embedded under reference-style research items",
                    "plain-language calculation purpose and prose in place of quotes, chains and formulas"]
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
