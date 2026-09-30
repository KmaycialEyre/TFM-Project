"""Reproducible DNA structure QC for the single final Sanger oligo.

Read the released primer rather than creating another design. All calculations
are local. The sensitivity grid is hypothetical, not the vendor's buffer.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
from itertools import groupby, product
import json
from pathlib import Path

import primer3

WORK = Path(__file__).resolve().parent
OUT = WORK.parents[1] / '交付文件/单端Sanger测序引物_20260924'
BASELINE = dict(mv_conc=50, dv_conc=1.5, dntp_conc=0.6, dna_conc=50)


def rc(seq):
    return seq.translate(str.maketrans('ACGT', 'TGCA'))[::-1]


def exact_self_complementarity(seq):
    """Exhaustive antiparallel Watson-Crick runs; no gaps or mismatches.

    Intramolecular candidates must have disjoint arms and a >=3 nt loop.
    Thermodynamic calculations separately allow the model's imperfect stems.
    """
    runs = []
    hairpins = []
    n = len(seq)
    for i in range(n):
        for j in range(n):
            for k in range(1, min(n-i, n-j)+1):
                if seq[i:i+k] == rc(seq[j:j+k]):
                    r = dict(arm1_start_0=i, arm2_start_0=j, paired_nt=k,
                             touches_3prime=(i+k == n or j+k == n))
                    runs.append(r)
                    if j-(i+k) >= 3:
                        hairpins.append(dict(r, loop_nt=j-i-k))
    return dict(
        max_contiguous_self_pair_bp=max((r['paired_nt'] for r in runs), default=0),
        max_contiguous_3prime_self_pair_bp=max((r['paired_nt'] for r in runs if r['touches_3prime']), default=0),
        max_contiguous_hairpin_stem_bp=max((r['paired_nt'] for r in hairpins), default=0),
        longest_3prime_runs=[r for r in runs if r['touches_3prime'] and
                            r['paired_nt'] == max(x['paired_nt'] for x in runs if x['touches_3prime'])],
    )


def pack(result):
    raw = result.todict()
    # Primer3-py reports free energy in cal/mol. Preserve it as well as kcal/mol.
    return dict(raw=raw, structure_found=bool(result.structure_found),
                structure_Tm_C=result.tm if result.structure_found else None,
                deltaG_kcal_mol=result.dg/1000 if result.structure_found else None)


def evaluate(seq, parameters, temp):
    return dict(parameters=parameters, deltaG_temperature_C=temp,
                target_duplex_Tm_C=primer3.calc_tm(seq, **parameters),
                hairpin=pack(primer3.calc_hairpin(seq, temp_c=temp,
                                                output_structure=True, **parameters)),
                homodimer=pack(primer3.calc_homodimer(seq, temp_c=temp,
                                                    output_structure=True, **parameters)),
                end_dimer=pack(primer3.calc_end_stability(seq, seq, temp_c=temp,
                                                        **parameters)))


def main():
    fasta = OUT / '只订购这一条测序引物.fasta'
    release_file = OUT / '最终单端测序引物_核验.json'
    lines = fasta.read_text().strip().splitlines()
    assert len(lines) == 2 and lines[0] == '>Sanger_F_unique21'
    seq = lines[1]
    release = json.loads(release_file.read_text())
    assert seq == release['order'][0]['sequence_5to3'] == 'ACACTCTTTCCCTACACGACG'
    assert set(seq) <= set('ACGT') and len(seq) == 21
    assert rc(rc(seq)) == seq
    assert exact_self_complementarity('GCGCGC')['max_contiguous_3prime_self_pair_bp'] == 6
    assert exact_self_complementarity('AAAAAAC')['max_contiguous_3prime_self_pair_bp'] == 0
    # Separate artificial positive controls test that structures can be detected.
    positive = dict(
        hairpin=pack(primer3.calc_hairpin('GCGCGCAAAAGCGCGC', **BASELINE)),
        homodimer=pack(primer3.calc_homodimer('GCGCGCGCGCGCGC', **BASELINE)),
    )
    assert positive['hairpin']['structure_found'] and positive['hairpin']['structure_Tm_C'] > 60
    assert positive['homodimer']['structure_found'] and positive['homodimer']['structure_Tm_C'] > 60

    basic = dict(length_nt=len(seq), base_counts=dict(Counter(seq)),
                 GC_percent=100*sum(b in 'GC' for b in seq)/len(seq),
                 longest_homopolymer_nt=max(len(list(g)) for _, g in groupby(seq)),
                 last_5nt=seq[-5:], GC_in_last_5nt=sum(b in 'GC' for b in seq[-5:]))
    exact = exact_self_complementarity(seq)
    baseline = evaluate(seq, BASELINE, 37)
    grid = []
    for mv, dv, dntp, conc in product([25, 50, 100], [0, 1.5, 3], [0, 0.6], [50, 250, 1000]):
        if dv == 0 and dntp > 0:
            continue
        p = dict(mv_conc=mv, dv_conc=dv, dntp_conc=dntp, dna_conc=conc)
        grid.extend(evaluate(seq, p, t) for t in [25, 37, 50, 60])
    summary = dict(buffer_concentration_combinations=len(grid)//4,
                   calculations=len(grid),
                   hairpin_structures_found=sum(r['hairpin']['structure_found'] for r in grid),
                   homodimer_Tm_min_C=min(r['homodimer']['structure_Tm_C'] for r in grid),
                   homodimer_Tm_max_C=max(r['homodimer']['structure_Tm_C'] for r in grid),
                   homodimer_dG37_min_kcal_mol=min(r['homodimer']['deltaG_kcal_mol'] for r in grid if r['deltaG_temperature_C'] == 37),
                   homodimer_dG37_max_kcal_mol=max(r['homodimer']['deltaG_kcal_mol'] for r in grid if r['deltaG_temperature_C'] == 37),
                   target_duplex_Tm_min_C=min(r['target_duplex_Tm_C'] for r in grid),
                   target_duplex_Tm_max_C=max(r['target_duplex_Tm_C'] for r in grid))
    assert summary['calculations'] == 180
    assert summary['hairpin_structures_found'] == 0
    assert summary['homodimer_Tm_max_C'] < 0
    assert exact['max_contiguous_3prime_self_pair_bp'] == 2
    assert abs(baseline['target_duplex_Tm_C'] - release['thermodynamics']['Tm_C']) < 1e-8
    payload = dict(status='COMPUTATIONAL_QC_LOW_STRUCTURAL_RISK; NOT_WET_LAB_VALIDATED',
                   created_utc=datetime.now(timezone.utc).isoformat(),
                   primer_id='Sanger_F_unique21', sequence_5to3=seq,
                   primer3_py_version=primer3.__version__, basic=basic,
                   exact_Watson_Crick_check=exact, baseline=baseline,
                   sensitivity_summary=summary, sensitivity_grid=grid,
                   artificial_algorithm_positive_controls=positive,
                   input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [fasta, release_file]},
                   assumptions=['All ionic and concentration scenarios are hypothetical, not confirmed vendor chemistry.',
                                'Hairpin structure_found=False is reported as not detected, not a literal 0 degree hairpin.',
                                'Simple exact-stem enumeration does not model gapped or mismatched structures; Primer3 provides the thermodynamic complement.',
                                'This is one oligo per reaction. No intended two-primer heterodimer exists in this workflow.',
                                'Low predicted secondary structure does not rule out mixed templates, contaminants or other sequencing failures.'])
    (WORK / '最终测序引物_结构专项核验.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n')
    report = f'''# 最终单端 Sanger 引物：发卡与二聚体专项核验

2026-09-24；只检查已交付的 `Sanger_F_unique21`，未更换序列。

**结论：未检出稳定发卡，自二聚体很弱，未见需要据此撤换这条引物的结构性问题。可以继续采用，但这是计算核验，不能保证所有 PCR 模板测序均无混峰。**

唯一序列，5′→3′：`{seq}`，21 nt，无修饰，正常 3′-OH。

## 1. 结构与常见问题

使用本地 Primer3-py {primer3.__version__} 的 DNA 热力学模型，并独立穷举精确 Watson–Crick 自互补片段。未把序列提交给在线设计工具；没有运行 IDT OligoAnalyzer。

| 检查项目 | 本次复算 | 判断 |
|---|---|---|
| 长度 / GC | 21 nt / {basic['GC_percent']:.2f}% | 无明显长度或总体 GC 偏差 |
| 引物与完全匹配模板的 Tm | {baseline['target_duplex_Tm_C']:.2f}°C | 供设计比较；不直接当作退火温度 |
| 发卡 | `structure_found=False` | 模型未检出；旧 JSON 的 Tm=0 是未检出返回值，不能解释成实际发卡熔点 0°C |
| 自二聚体 | Tm={baseline['homodimer']['structure_Tm_C']:.2f}°C；ΔG₃₇={baseline['homodimer']['deltaG_kcal_mol']:.2f} kcal/mol | 可预测到弱结构；不提示稳定自二聚体 |
| 3′ 自二聚体 | Tm={baseline['end_dimer']['structure_Tm_C']:.2f}°C；ΔG₃₇={baseline['end_dimer']['deltaG_kcal_mol']:.2f} kcal/mol | 无高稳定性 3′ 自配对 |
| 最长连续自互补 / 涉及 3′ 端的连续自互补 | {exact['max_contiguous_self_pair_bp']} bp / {exact['max_contiguous_3prime_self_pair_bp']} bp | 无长的连续互补段 |
| 单碱基连续重复 | 最长 {basic['longest_homopolymer_nt']} nt，含 TTT、CCC | 无 ≥4 nt 同碱基长串 |
| 3′ 末端 | `CGACG`，最后 5 nt 中 4 个为 G/C | 偏 GC，应记录；结合实际自配对和模板检查，当前不构成必须换序列的证据 |

基准条件：单价离子 50 mM、Mg²⁺ 1.5 mM、dNTP 0.6 mM、引物 50 nM；ΔG 在 37°C 计算。软件原始 ΔG 单位为 cal/mol，已除以 1000 换算为 kcal/mol。**这些是假设条件，未声称是生工配方。**

最优预测二聚体的局部配对含两段各 2 bp 的配对，中间为 A/A 不配对；“最长连续 2 bp”与“总共有 4 个配对碱基”并不矛盾。Primer3 同时评估这类不完美结构，不能只靠肉眼看到几处互补就判为严重二聚体。

## 2. 参数敏感性

检验单价离子 25/50/100 mM、Mg²⁺ 0/1.5/3 mM、dNTP 0/0.6 mM、引物 50/250/1000 nM；省略 Mg²⁺=0 且 dNTP>0 的组合。共 **45 套离子/浓度条件**，各在 25/37/50/60°C 计算，共 180 次结构核验。这是敏感性情景，不能替代实际反应液参数。

- 180 次均未检出发卡。
- 自二聚体 Tm 范围为 **{summary['homodimer_Tm_min_C']:.2f} 至 {summary['homodimer_Tm_max_C']:.2f}°C**，最高值仍低于 0°C。
- 在 37°C，自二聚体 ΔG 为 **{summary['homodimer_dG37_min_kcal_mol']:.2f} 至 {summary['homodimer_dG37_max_kcal_mol']:.2f} kcal/mol**。
- 与完全匹配模板的 Tm 随这些假设条件变化为 {summary['target_duplex_Tm_min_C']:.2f}–{summary['target_duplex_Tm_max_C']:.2f}°C，说明应由生工按实际体系设定反应条件。
- 人工强发卡/强二聚体阳性对照均被算法检出，Tm 分别为 {positive['hairpin']['structure_Tm_C']:.2f}/{positive['homodimer']['structure_Tm_C']:.2f}°C；它们仅用于检查计算流程，并非订购候选。

结构风险低的判断在上述情景内保持一致。短寡核苷酸弱结构的精确数值仍依赖模型，不把负 Tm 或 ΔG 当成实测值。

## 3. 对这次单端测序的意义

每个反应只加入这一条引物，所以没有预定的 F/R 两引物异二聚体需要配对优化。若旧 PCR/测序引物残留，就超出这个前提，必须先清除。

这次专项结果支持保持最终序列不变。更换测序引物仍不能消除原模板中的非特异产物、不同基因混样或真实编辑群体造成的局部双峰。继续执行三个基因分别用 C 产物做小试、每管单一模板样品和单一测序引物、返回 AB1 的方案。

## 方法与复现

- [Primer3-py 官方文档：结构判定、Tm 与 ΔG 单位](https://libnano.github.io/primer3-py/api/thermoanalysis.html)。本地实际版本为 {primer3.__version__}；在线文档当前为 2.3.1，并已核对本地函数和返回字段。
- [IDT：发卡风险应结合发卡 Tm 与退火温度判断](https://eu.idtdna.com/pages/support/faqs/how-can-i-determine-if-a-hairpin-in-my-oligo-is-too-strong-to-allow-hybridization)。仅用于解释原则，不声称运行了其工具。
- 脚本：`分析过程/单端Sanger重设计_20260924/audit_final_oligo_structure.py`。
- 全部参数、结构文本、180 次结果和输入文件哈希：同目录 `最终测序引物_结构专项核验.json`。

从项目根目录复现：

```sh
.venv/bin/python 'workspace/wangheyi/湿实验/02_扩增与测序/分析过程/单端Sanger重设计_20260924/audit_final_oligo_structure.py'
```
'''
    (OUT / '测序引物_发卡与二聚体专项核验.md').write_text(report)
    print(json.dumps(dict(sequence=seq, basic=basic, exact=exact, baseline=baseline,
                          sensitivity_summary=summary), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
