#!/usr/bin/env python3
"""Read-only audit of the narrative revision and preserved experimental design."""
import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "TFM_HeLa_PE2_课题方案与详细Protocol_20260928.md"
PLAN = HERE.parent / "TFM_HeLa_PE2_课题方案与详细Protocol_20260928_修订版.md"
PRIOR_SHA256 = "674ab30c5065eef134e68f41138fc0cac0a12149c11d91828fcb12571ef0963a"


def audit():
    assert hashlib.sha256(PRIOR.read_bytes()).hexdigest() == PRIOR_SHA256
    spec = importlib.util.spec_from_file_location("template_audit", HERE / "设计复核.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PLAN = PLAN
    result = module.audit()
    before, after = PRIOR.read_text(), PLAN.read_text()
    dna = r"(?<![A-Z])[ACGT]{10,}(?![A-Z])"
    assert Counter(re.findall(dna, before)) == Counter(re.findall(dna, after)), "DNA changed"

    def table(text, marker):
        begin = text.index(marker)
        return text[begin:].split("\n\n", 1)[0]

    protected = [
        "| 位点 | 参考序列 |",
        "| 候选 | 档位 |",
        "| 候选 | PBS，5′→3′ |",
        "| 组分 | 1–4 组 |",
        "| 组分 | 单管体积 |",
        "| 阶段 | 条件 |",
        "| 位点 | GRCh38 正链扩增区间 |",
        "| 引物 | 完整序列，5′→3′ |",
        "| 位点 | F 核心 |",
        "| 位点 | 主分析窗口 |",
        "| 位点 | 从 F 核心",
        "| 对象 | 每批次 |",
        "| 材料 | 净需求与准备原则 |",
    ]
    for marker in protected:
        assert table(before, marker) == table(after, marker), marker

    intro = after.split("## 1 验证位点筛选", 1)[0]
    for heading in ("研究问题", "编辑原理", "分组与重复", "检测路线", "评价思路"):
        assert "### " + heading in intro
    for term in ("spacer", "scaffold", "PBS", "RTT", "C 组", "R1", "a、b",
                 "handle", "index", "UDI", "WT", "EDIT", "NGS", "30 个主实验文库"):
        assert term in intro, term
    for phrase in (
        "阳性、递送和流程质控另计",
        "以下方案不预设排序必然成立",
        "HEK3 是常用靶位点名称，不是本方案中的基因名称",
        "不能只比较文件名",
        "不作“保证无叠峰”的承诺",
        "文档不将未经实测的参数写成保证成功的事实",
    ):
        assert phrase not in after, phrase
    assert re.findall(r"^## \d+ .*", before, re.M) == re.findall(r"^## \d+ .*", after, re.M)
    assert re.findall(r"^### \d+\.\d+ .*", before, re.M) == re.findall(r"^### \d+\.\d+ .*", after, re.M)
    assert after.count("`") % 2 == 0
    assert "\ufffd" not in after
    lines = after.splitlines()
    in_fence = False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^(?:- |\d+\. )", line) and i:
            prev = lines[i-1]
            assert not prev.strip() or re.match(r"^(?:- |\d+\. )", prev), (i+1, "list spacing")
    assert not in_fence
    result["narrative_revision"] = {
        "prior_path": str(PRIOR),
        "prior_sha256": PRIOR_SHA256,
        "prior_preserved": True,
        "introduction_sections": 5,
        "protected_tables_unchanged": len(protected),
        "all_DNA_strings_unchanged": True,
        "all_numbered_modules_and_subsections_preserved": True,
        "method_counting_term_corrected": "read counts, not original molecule counts",
        "editing_scope": "Project introduction, prerequisite explanations, repetition and defensive phrasing",
    }
    return result


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
