#!/usr/bin/env python3
"""Crop published figures from rendered paper pages."""

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818')
SRC = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/assets/originals')
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/assets/orig')


def crop(src_name: str, box: tuple[int, int, int, int], dest_name: str) -> Path:
    im = Image.open(SRC / src_name).convert("RGB")
    cut = im.crop(box)
    path = OUT / dest_name
    cut.save(path, "PNG")
    print(f"{dest_name:40s} {cut.size[0]}x{cut.size[1]} from {src_name} {box}")
    return path


def simple_pipeline() -> Path:
    w, h = 2000, 520
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", 28, index=0)
    latin = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 26)
    boxes = [
        (40, "目标编辑"),
        (430, "规则生成"),
        (820, "73 列特征"),
        (1210, "冻结 TFM\n1,000 行检索"),
        (1600, "效率排序"),
    ]
    for x, label in boxes:
        d.rectangle((x, 80, x + 340, 420), outline=(30, 30, 30), width=3)
        lines = label.split("\n")
        for i, line in enumerate(lines):
            f = latin if any(c.isascii() and c.isalpha() for c in line) and any(c.isdigit() for c in line) else font
            bbox = d.textbbox((0, 0), line, font=f)
            tw = bbox[2] - bbox[0]
            d.text((x + (340 - tw) / 2, 200 + i * 50), line, font=font, fill=(20, 20, 20))
        if x < 1600:
            d.line((x + 340, 250, x + 390, 250), fill=(20, 20, 20), width=3)
            d.polygon([(x + 400, 250), (x + 380, 238), (x + 380, 262)], fill=(20, 20, 20))
    path = OUT / "simple_pipeline.png"
    im.save(path)
    return path


def simple_wetlab() -> Path:
    w, h = 2000, 1100
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    title = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", 30, index=0)
    body = ImageFont.truetype("/System/Library/Fonts/STHeiti Light.ttc", 24, index=0)
    for i, loc in enumerate(["位点 1", "位点 2", "位点 3"]):
        x = 80 + i * 640
        d.rectangle((x, 40, x + 580, 520), outline=(30, 30, 30), width=3)
        d.text((x + 30, 70), loc, font=title, fill=(20, 20, 20))
        d.rectangle((x + 30, 160, x + 270, 460), outline=(30, 30, 30), width=2)
        d.text((x + 50, 190), "4 条 TFM 高分", font=body, fill=(20, 20, 20))
        d.rectangle((x + 310, 160, x + 550, 460), outline=(120, 120, 120), width=2)
        d.text((x + 330, 190), "4 条特征匹配对照", font=body, fill=(20, 20, 20))
    specs = [
        "细胞：HeLa 或 A549",
        "重复：3 个生物学重复，盲法",
        "读出：扩增子 NGS，效率 + indel",
        "规模：3 × 8 × 3 = 72 个实验单元",
        "状态：规划中，尚未开始",
    ]
    for i, s in enumerate(specs):
        d.text((80, 600 + i * 80), s, font=title, fill=(20, 20, 20))
    path = OUT / "simple_wetlab.png"
    im.save(path)
    return path


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    # Anzalone 2019 Fig.1, drop journal chrome
    crop("anzalone2019-02.png", (28, 48, 1132, 1488), "anzalone2019_fig1.png")
    # NRG 2023 Fig.1 comparison
    crop("nrg2023-03.png", (40, 70, 1120, 980), "nrg2023_fig1.png")
    # NRG 2023 Fig.2 mechanism
    crop("nrgfig-04.png", (36, 62, 1124, 920), "nrg2023_fig2.png")
    # PRIDICT Fig.1 screen / pegRNA
    crop("pridict-02.png", (40, 55, 1120, 1420), "pridict2023_fig1.png")
    # PRIDICT Fig.2 in-domain model
    crop("pridictfig-04.png", (40, 48, 1030, 1080), "pridict2023_fig2.png")
    # PrimeDesign Fig.3 wet validation
    crop("pdmore-4.png", (40, 620, 1120, 1430), "primedesign_fig3.png")
    # PrimeDesign Fig.1 tool UI
    crop("primedesign-3.png", (36, 48, 1124, 1420), "primedesign_fig1.png")
    # TabPFN Nature 2025 Fig.1 (tabular foundation model)
    crop("tabpfn2025-02.png", (28, 70, 1298, 850), "tabpfn2025_fig1.png")
    simple_pipeline()
    simple_wetlab()


if __name__ == "__main__":
    main()
