#!/usr/bin/env python3
"""Read-only consistency audit for the template-structured Markdown plan."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / 'TFM_HeLa_PE2_课题方案与详细Protocol_20260928.md'
PRIOR = HERE.parent / 'TFM_HeLa_PE2_完整实验计划_20260927.md'
TEMPLATE = Path('/Users/kmaycial/Desktop/王赫逸Mac/大学资料/科研工作/课题设计/MUX/MUX预实验方案/模板/230213-课题方案（贾佳馨）.docx')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def audit():
    spec = importlib.util.spec_from_file_location('original_sequence_audit',
        HERE.parent / '核验依据_20260927/设计复核.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PLAN = PLAN
    result = module.audit()
    prior_audit = json.loads((HERE.parent / '核验依据_20260927/设计核验记录.json').read_text())
    assert sha(PRIOR) == prior_audit['plan_sha256'], 'Previous plan was changed'
    assert sha(TEMPLATE) == 'd38fe0ca492bef2c6206ff6057a6460071e2a9d28fcdaaa1cc16b6b44e2e6540', 'Template changed'
    body = PLAN.read_text()
    assert re.findall(r'^## (\d+) ', body, re.M) == [str(i) for i in range(1,11)]
    numbering = re.findall(r'^### (\d+)\.(\d+) ',body,re.M)
    for main in range(1,11):
        nums = [int(n) for m,n in numbering if int(m)==main]
        assert nums == list(range(1,len(nums)+1)), f'Subheading gap in module {main}'
    issues = []
    lines = body.splitlines()
    for i,line in enumerate(lines):
        if line.startswith('#') and i+1<len(lines) and lines[i+1].strip():
            issues.append([i+1,'heading needs following blank line'])
    for block in re.split(r'\n\s*\n',body):
        rows = [line for line in block.splitlines() if line.startswith('|')]
        if len({r.count('|') for r in rows}) > 1:
            issues.append(['table','inconsistent column count'])
    assert not issues, issues
    for absent in ('RIPK3','MLKL','刀豆素','MCC950','甲苯胺','Amber20'):
        assert absent not in body, f'Template subject matter leaked: {absent}'
    for protocol in ('铺板 Protocol','转染 Protocol','提取 Protocol','PCR Protocol',
                     '纯化 Protocol','混样 Protocol','分析 Protocol','送测 Protocol'):
        assert protocol in body, f'Protocol absent: {protocol}'
    result['template_reference'] = {'path':str(TEMPLATE),'sha256':sha(TEMPLATE),
        'usage':'Numbered research modules and sub-experiments; Markdown output',
        'visual_note':'Six-page reference render inspected; missing Chinese glyphs in local renderer. Full OOXML text and structure read independently.'}
    result['prior_plan_sha256'] = sha(PRIOR)
    result['structure'] = {'top_level_research_modules':10,
        'numbered_subsections':len(numbering),'characters':len(body),
        'protocols_in_body':True,'original_template_and_plan_preserved':True}
    result['check_scope'] = 'Template structure, preservation, local sequence consistency, arithmetic and Markdown links; not experimental validation.'
    return result


if __name__ == '__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
