"""Verify and package the eight approved presentation figures, excluding drafts."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import zipfile
from PIL import Image

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
ROOT = REPOSITORY_ROOT
FIG = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
REPORT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/reports')
REPORT.mkdir(exist_ok=True)
items = [
    ("G1", "E03", "整体模型比较", "E03_PrimeTab与重新训练模型_跨细胞预测相关性对比", "E03_跨细胞模型对比_数据说明.json"),
    ("G2", "E03", "逐细胞模型比较", "E03_九种细胞条件_PrimeTab与重新训练模型的预测相关性对比", "E03_九种细胞条件模型对比_数据说明.json"),
    ("G3", "E03 配套官方对照", "官方发布权重比较", "E03_PrimeTab与官方发布权重_同样本预测相关性对比", "E03_官方发布权重对比_数据说明.json"),
    ("G4", "E03", "五次运行的相关性差值", "E03_五次重复运行_PrimeTab与各次最高分对照模型的相关性差值", "E03_重复运行相关性差值_数据说明.json"),
    ("G5", "E09＋E10", "上下文样本数量与预测表现", "E09-E10_上下文样本数量与预测表现_Spearman及平均绝对误差", "E09-E10_上下文样本数量与预测表现_数据说明.json"),
    ("G6", "E09＋E10", "32至64条样本的配对变化", "E09-E10_新增32条上下文样本_五次运行的预测表现变化", "E09-E10_新增32条上下文样本_五次运行的预测表现变化_数据说明.json"),
    ("G7", "E05", "特征扰动与组合交互", "E05_特征扰动_预测变化幅度与特征组合交互", "E05_特征扰动_预测变化幅度与特征组合交互_数据说明.json"),
    ("G8", "E06", "跨模型响应与过程对应", "E06_PrimeTab与OptiPrime_特征响应及过程信号对应", "E06_PrimeTab与OptiPrime_特征响应及过程信号对应_数据说明.json"),
]
records = []
for ident, exp, label, stem, meta_file in items:
    metadata = json.loads((FIG / meta_file).read_text())
    with Image.open(FIG / (stem + ".png")) as im:
        im.verify()
    with Image.open(FIG / (stem + ".png")) as im:
        assert list(im.size) == metadata["png_pixels"], (ident, im.size)
        assert min(im.size) >= 2200
    for ext in ["png", "svg", "pdf"]:
        p = FIG / (stem + "." + ext)
        assert p.stat().st_size > 1000
        if ext == "pdf":
            assert p.read_bytes().startswith(b"%PDF")
        if ext == "svg":
            text = p.read_text()
            assert "<svg" in text and "<text" in text
        records.append(dict(figure=ident, experiment=exp, file=p.name, format=ext,
                            sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size))
    assert metadata["title"] is None

intro = """# 项目汇报图表交付清单

已完成计划中的 8 幅图组。每幅提供 300 dpi PNG、可编辑文字的 SVG、矢量 PDF；图内均为英文，无总标题和结论性标注，文件名为中文。

## 文件选择

- 直接插入 slides：使用 PNG。
- 后续调整字体、文字或颜色：使用 SVG。
- 印刷、缩放或矢量排版：使用 PDF。
- 所有图组保持原始宽高比。压缩包仅包含当前八幅成图，不含早期草稿。

## 图表索引

"""
index = intro + "| 图号 | 实验 | 内容 | 文件 |\n|---|---|---|---|\n"
for ident, exp, label, stem, _ in items:
    links = " · ".join(f"[{ext.upper()}](<{FIG / (stem + '.' + ext)}>)" for ext in ["png", "svg", "pdf"])
    index += f"| {ident} | {exp} | {label} | {links} |\n"
notes = """
## 数据说明

- G1：八个 64-shot 目标条件的等权平均，再对五个种子平均；HepG2 单独列入 G2，不进入 G1 平均。
- G2：每个柱为五次均值，误差线为样本标准差；HepG2 使用 12 条目标测量，其余 64 条。
- G3：每对采用同一批合格样本；不同官方权重组的样本范围不同。原分支总结将这项配套实验编号为 E04。
- G4：同一细胞和种子内，PrimeTab 的排序相关性减去五种重新训练对照的最高值；箱体表示四分位范围，橙线为中位数，所有五次数据点均保留。
- G5／G6：采用 target_only 上下文设置，固定模型权重与 18,199 条测试样本；G5 为六档样本量的均值±标准差，G6 为32→64条的逐种子配对。
- G7：纵轴与热图色标均为预测变化的百分点；上三角呈现15组交互，空白区不代表零。
- G8：采用能精确匹配发布条件的3,027对数据；左图误差线为原报告的95%区间，右图为模型过程信号的相关性；配对内不变的三个信号未绘制。
- 图内使用 PrimeTab、DeepPrime、PRIDICT2、OPED 等简写；精确模型版本和来源映射保留在各图数据说明中。
- 本轮核对和绘制使用现有结果，没有新增训练或湿实验。图中没有额外添加统计显著性符号。

## 复现

`作图数据/` 保存汇总表；`数据说明/` 保存各图的口径、来源与文件指纹；`作图脚本/` 保存脚本，脚本按照原项目目录布局运行。
"""
(REPORT / "项目汇报_八幅图表交付清单.md").write_text(index + notes)
archive_readme = intro + "| 图号 | 实验 | 内容 | 文件名主体 |\n|---|---|---|---|\n"
for ident, exp, label, stem, _ in items:
    archive_readme += f"| {ident} | {exp} | {label} | {stem} |\n"
archive_readme += notes
checks = dict(figure_groups=8, exported_graphics=24, formats=["PNG", "SVG", "PDF"],
              title_free=True, visual_review="All eight figure groups reviewed as rendered PNGs in this conversation.",
              file_validation="PNG decoding/dimensions, editable SVG text, PDF signatures, source-linked metadata checked.",
              files=records)
(REPORT / "图表交付核对记录.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2))
bundle = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/项目汇报_全部八幅图表与作图数据.zip')
with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("使用说明与图表清单.md", archive_readme)
    for _, _, _, stem, meta_file in items:
        for ext in ["png", "svg", "pdf"]:
            z.write(FIG / (stem + "." + ext), f"{ext.upper()}/" + stem + "." + ext)
        z.write(FIG / meta_file, "数据说明/" + meta_file)
    for p in sorted((HERE / "results").glob("G*.csv")):
        z.write(p, "作图数据/" + p.name)
    for p in sorted((HERE / "scripts").glob("*.py")):
        z.write(p, "作图脚本/" + p.name)
    for p in [HERE / "results/source_manifest.json", HERE / "results/verification.json", HERE / "inputs/remote_sources.json",
              REPORT / "图表交付核对记录.json"]:
        z.write(p, "数据说明/" + p.name)
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    assert sum(name.startswith("PNG/") for name in z.namelist()) == 8
    assert sum(name.startswith("SVG/") for name in z.namelist()) == 8
    assert sum(name.startswith("PDF/") for name in z.namelist()) == 8
print(json.dumps(dict(figures=8, graphic_files=24, archive=str(bundle), size_bytes=bundle.stat().st_size), ensure_ascii=False))
