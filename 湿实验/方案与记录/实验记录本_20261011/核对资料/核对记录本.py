"""核对整理稿与已提取原始数据的一致性；不修改原始文件。"""

from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
import numpy as np
from PIL import Image


BASE = Path(__file__).resolve().parent.parent
TEXT_PATH = BASE / (sys.argv[1] if len(sys.argv) > 1 else "TFM_湿实验原始记录本_整理稿.md")
text = TEXT_PATH.read_text(encoding="utf-8")
has_preliminary = "## 4 细胞培养预实验" in text
has_pcr_supplement = "### 9.10 送测产物来源" in text
has_plasmid_supplement = "### 3.8 质粒使用记录" in text
data = json.loads((BASE / "核对资料/已提取结构化记录.json").read_text(encoding="utf-8"))


def rows(section):
    return [
        [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        for line in section.splitlines()
        if line.startswith("|")
    ]


def section(start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


primer_section = section("### 5.2", "### 5.3") if has_preliminary else section("### 4.2", "### 4.3")
primer_rows = {r[0]: r for r in rows(primer_section) if r[0].endswith(("_F", "_R"))}
assert len(primer_rows) == 8
for p in data["primers"]:
    row = primer_rows[p["name"]]
    assert row[1] == p["sequence"]
    assert len(row[1]) == int(row[2]) == p["length"]
    assert re.fullmatch("[ACGT]+", row[1])

score_rows = {r[0]: r for r in rows(section("### 2.3", "## 3 "))}
extension_rows = {r[0]: r for r in rows(section("### C.3", "## 附录D"))}
spacer_rows = {r[0]: r for r in rows(section("### C.1", "### C.2"))}
for c in data["candidates"]:
    row = score_rows[c["name"]]
    assert row[1] == c["gradient_level"]
    assert int(row[2]) == c["rank"]
    assert row[3] == f'{c["predicted_efficiency"]:.6f}'
    assert row[4] == f'{c["pbs_length"]} / {c["rtt_length"]}'
    assert extension_rows[c["name"]][1:] == [c["rtt"], c["pbs"]]
    assert spacer_rows[c["locus"]][1] == c["spacer"]
    assert f'`{c["scaffold"]}`' in section("### C.2", "### C.3")
    assert len(c["rtt"]) == c["rtt_length"]
    assert len(c["pbs"]) == c["pbs_length"]
    assert c["spacer"] + c["scaffold"] + c["rtt"] + c["pbs"] == c["pegrna"]

locus_codes = {"D": "DNMT1", "F": "FANCF", "E": "EMX1", "H": "HEK3"}
dna_rows = {(r[0], r[1]): r[2:] for r in rows(section("## 附录A", "## 附录B")) if r[0] in locus_codes.values()}
assert len(dna_rows) == 20
for d in data["dna"]:
    key = (locus_codes[d["sample"][0]], d["sample"][1:])
    assert [float(x) for x in dna_rows[key]] == [d["plate1"], d["plate2"]]

pcr_rows = {r[0]: r for r in rows(section("### B.1", "### B.2")) if re.fullmatch("[DFEH][C1-4]-[12]", r[0])}
assert len(pcr_rows) == 40
for raw in data["pcr_rows"]:
    source = rows(raw)[0]
    actual = pcr_rows[source[1]]
    assert actual == [source[1], source[3], source[4], source[5]]
    assert Decimal(actual[2]) + Decimal(actual[3]) + 29 == 50
    assert abs(Decimal(actual[1]) * Decimal(actual[2]) - 100) < Decimal("0.5")

backup_rows = [r for r in rows(section("### B.2", "## 附录C")) if re.fullmatch("[DFEH][C1-4]-[12]", r[0])]
assert len(backup_rows) == 4
for r in backup_rows:
    assert Decimal(r[3]) + Decimal(r[4]) + 29 == 50
    assert abs(Decimal(r[1]) * Decimal(r[3]) - 50) < Decimal("0.15")

assert 4500 + 500 + 50 == 5050
for s in ["| DMEM | 4,500 μL |", "| 血清 | 500 μL |", "| 三抗 | 50 μL |", "| 合计 | 5,050 μL |", "| HeLa 细胞悬液 | 15 μL | 300 μL |", "| 完全培养基 | 485 μL | 9.70 mL |"]:
    assert s in text

for ref in data["references"]:
    assert ref["edit"] in text
    m = re.fullmatch(r"chr\d+:(\d+)–(\d+)", ref["region"])
    assert int(m[2]) - int(m[1]) + 1 == ref["genomic_length"]
    assert ref["genomic_length"] + 33 + 34 + (2 if ref["locus"] == "HEK3" else 0) == ref["product_length"]
    assert f'| {ref["locus"]} | {ref["region"]} | {ref["genomic_length"]} | {ref["product_length"]} |' in text
    if ref["locus"] != "DNMT1":
        remain = ref["product_length"] - 21 - ref["target_extension"]
        assert f'| {ref["locus"]} | {ref["product_length"]} | {ref["target_extension"]} | {remain} |' in text

summary = data["summary"]
for locus, s in summary["by_locus"].items():
    expected = f'| {locus} | {s["old_mixed_pct_matched"]:.2f}% | {s["new_mixed_pct_matched"]:.2f}% | {s["old_median_Q_matched"]:g} | {s["new_median_Q_matched"]:g} |'
    assert expected in text

image_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
assert len(image_links) == (9 if has_pcr_supplement else 7)
image_source = BASE.parent / "实验计划/结果插图_20261002"
repeat_gel_sources = {
    "EMX1_0921第二轮PCR.png": "260921 (EC-E4)^2+E1(1).tif",
    "HEK3_0921第二轮PCR.png": "260921 (HC-H4)^2+H1(2)+negtive.tif",
}
image_hashes = {}
repeat_gel_checks = {}
for rel in image_links:
    dst = BASE / rel
    assert dst.is_file()
    if dst.name in repeat_gel_sources:
        source = BASE.parent / "我的实验结果/TFM AGE" / repeat_gel_sources[dst.name]
        with Image.open(source) as original_image, Image.open(dst) as cropped_image:
            assert original_image.size == (2592, 1944)
            assert original_image.mode == "I;16" and cropped_image.mode == "L"
            source_pixels = np.asarray(original_image)[690:1750, 340:2350]
            expected = np.rint(source_pixels / 257).astype(np.uint8)
            actual = np.asarray(cropped_image)
            assert cropped_image.size == (2010, 1060)
            assert np.array_equal(actual, expected), "裁剪图与原图的全量程灰度换算不一致"
        repeat_gel_checks[dst.name] = {
            "source": str(source.relative_to(BASE.parent)),
            "source_sha256": sha(source),
            "crop_box": [340, 690, 2350, 1750],
            "source_bits": 16,
            "display_copy_bits": 8,
            "uniform_full_range_conversion": "round(source / 257)",
            "all_display_pixels_verified": True,
        }
    else:
        assert sha(dst) == sha(image_source / dst.name)
    image_hashes[rel] = sha(dst)

protocol_source = Path("/Users/kmaycial/Library/Containers/com.tencent.xinWeChat/Data/Library/Application Support/com.tencent.xinWeChat/2.0b4.0.9/c04c6a95e4bc93cd81441d143b0ad342/Message/MessageTemp/9e20f478899dc29eb19741386f9343c8/OpenData")
protocol_names = [
    "PrimeTab_HeLa_FANCF2到货_两重复完整40样本_Protocol_20260916.md",
    "PrimeTab_HeLa_两重复_最终Protocol_DNA加入GoldenTran_20260916.md",
    "PrimeTab_20260920_明日完整Protocol_含AE0101纯化.md",
]
protocol_hashes = {}
for name in protocol_names:
    assert sha(BASE / "核对资料" / name) == sha(protocol_source / name)
    protocol_hashes[name] = sha(BASE / "核对资料" / name)

assert not re.search(r"/Users/|file://|sandbox:/|/workspace/|kmaycial|王赫逸|王鹤伊", text)
assert not any(s in text for s in ["38 个", "72 h", "5 万", "50,000", "第一板", "第二板", "“", "”", "？"])
assert "纯化由生工完成" in text
assert "当前样品中预期编辑仍需定量确认" in text

if has_preliminary:
    preliminary = section("## 4 细胞培养预实验", "## 5 PCR引物订购")
    for phrase in ["9 月 11 日的计数", "9 月 13 日使用一块 24 孔板", "共 15 孔", "9 月 14 日选择低密度档", "1 孔 A、1 孔 B 和 3 孔 C", "转染约 24 h", "观察中未见 mCherry 荧光", "弃置本批预实验样品"]:
        assert phrase in preliminary
    for cell_volume, medium_volume, cell_number in [(160, 2840, 40000), (240, 2760, 60000), (320, 2680, 80000)]:
        assert cell_volume + medium_volume == 3000
        assert cell_volume * 1500 / 6 == cell_number
        assert f"{cell_volume} μL" in preliminary
        assert f"{medium_volume:,} μL" in preliminary
    assert Decimal("7.80") + Decimal("9.44") + Decimal("22.76") == 40
    assert Decimal("1.95") + Decimal("2.36") + Decimal("5.69") == 10
    assert 4 + 36 == 40
    assert 30 * 10000 * 5 == 1500000
    original = (BASE / "TFM_湿实验原始记录本_整理稿.md").read_text(encoding="utf-8")
    original_results = original.split("## 9 首次Sanger测序", 1)[1].split("## 附录A", 1)[0]
    current_results = text.split("## 10 首次Sanger测序", 1)[1].split("## 附录A", 1)[0]
    if has_pcr_supplement:
        allowed_provenance_changes = {
            "送测样品为 FANCF、EMX1、HEK3 各五组、两板，共 30 份 PCR 产物。其中 FANCF 来自首轮 PCR，EMX1、HEK3 来自第二轮 PCR，具体对应见第 9.10 节。各份送测产物单独提交，纯化由生工完成。":
            "送测样品为 FANCF、EMX1、HEK3 各五组、两板，共 30 份 PCR 产物。各份产物单独提交，纯化由生工完成。",
            "1. 使用生工保存的首次 Sanger 送测产物：FANCF 为首轮 PCR，EMX1、HEK3 为第二轮 PCR。沿用原有 C、1、2、3、4 及两板编号。":
            "1. 使用生工保存的原 PCR 产物，沿用原有 C、1、2、3、4 及两板编号。",
        }
        for new, old in allowed_provenance_changes.items():
            assert current_results.count(new) == 1
            current_results = current_results.replace(new, old)
    current_results = re.sub(r"^(#{2,3} )(\d+)", lambda m: m[1] + str(int(m[2]) - 1), current_results, flags=re.M)
    assert current_results == original_results, "测序结果正文发生计划外变更"

if has_pcr_supplement:
    for phrase in ["9 月 20 日共进行以下 48 个反应", "思科捷 AE0101", "40 μL 预热 EB", "因试剂盒异常造成 E、H 首轮产物损毁", "两组后续首次双向测序与 new_F 单端重测均使用本轮产物"]:
        assert phrase in text
    source_rows = {r[0]: r for r in rows(section("### 9.10", "## 10 ")) if r[0] in locus_codes.values()}
    assert len(source_rows) == 4
    for locus, generation in [("FANCF", "9 月 20 日首轮 PCR"), ("DNMT1", "9 月 20 日首轮 PCR"), ("EMX1", "9 月 21 日第二轮 PCR"), ("HEK3", "9 月 21 日第二轮 PCR")]:
        assert source_rows[locus][1] == generation
        assert int(source_rows[locus][3]) == (0 if locus == "DNMT1" else 10)
    assert sum(int(r[3]) for r in source_rows.values()) == 30
    assert "取消 Sanger" in source_rows["DNMT1"][2]
    assert "PCR 产物全部由生工纯化" not in text
    assert "AE0101 曾列入试剂准备清单" not in text
    previous = BASE / "TFM_湿实验原始记录本_预实验补充版.md"
    assert sha(previous) == "0fa7114401f1cca2251eb28a94ad134bece6c420033584403f328036e1968dd3"
    assert sha(BASE / "TFM_湿实验原始记录本_预实验补充版_含图片.zip") == "3fd10b94825f55a0be3553416be86a37ec47ba18333a3c583b2f082aeac07ceb"

plasmid_audit = None
if has_plasmid_supplement:
    plasmid = section("### 3.4", "## 4 ")
    for phrase in ["B528412", "B687002", "A610029", "69-52-3", "A600305", "9002-18-0", "B518162", "100 μg/mL", "1% 琼脂粉", "100 μL TOP10", "1 μL 质粒", "冰上孵育 10 min", "37°C 培养 12 h", "37°C、220 rpm 摇床培养 14 h", "每份加入 250 μL Buffer P1", "加入 250 μL Buffer P2", "加入 125 μL Buffer MP3", "此次 EBG 处理进行一次"]:
        assert phrase in plasmid
    assert "| PE2 | 6 支 | 20 mL | 5 mL | 30 mL |" in plasmid
    assert "| pU6 空载体 | 6 支 | 20 mL | 5 mL | 30 mL |" in plasmid
    assert "| 合计 | 12 支 | — | — | 60 mL |" in plasmid
    assert "| PE2 | 30 mL | 9 份 | 约 3.33 mL | 每份一次 |" in plasmid
    assert "| pU6 空载体 | 30 mL | 6 份 | 5 mL | 每份一次 |" in plasmid
    assert 6 * 5 == 30 and 2 * 30 == 60
    assert round(30 / 9, 2) == 3.33 and 30 / 6 == 5
    assert "热激" not in plasmid
    assert "最终洗脱体积" in section("## 补录页", "\0")
    kit_pdf = BASE / "附件/B518162_ZH_P.pdf"
    kit_source = Path("/Users/kmaycial/Library/Containers/com.tencent.xinWeChat/Data/Library/Caches/com.tencent.xinWeChat/2.0b4.0.9/c04c6a95e4bc93cd81441d143b0ad342/SaveTemp/8b8fa402b5dfe04936f4d3fc37f86437/B518162_ZH_P.pdf")
    assert sha(kit_pdf) == sha(kit_source) == "f5dfb687adab7beaf69c8d45e115f197789c25904ea88da62b460a68ed5c81d1"
    previous_pcr = BASE / "TFM_湿实验原始记录本_PCR补充版.md"
    assert sha(previous_pcr) == "6edd8fc97170352768e5e1448f4153c84f8297fde7ee765eac02f5076709cac9"
    assert sha(BASE / "TFM_湿实验原始记录本_PCR补充版_含图片.zip") == "6e62679697efce680609188ca6b25140a5c8c9ac9ed0c20e73c987010744e7e2"
    prior_text = previous_pcr.read_text(encoding="utf-8")
    assert text.split("## 4 细胞培养预实验", 1)[1].split("## 附录D", 1)[0] == prior_text.split("## 4 细胞培养预实验", 1)[1].split("## 附录D", 1)[0], "既有细胞、PCR、测序和数据附录发生变更"
    plasmid_audit = {
        "supplier_platform": "生工",
        "culture_tubes_per_plasmid": 6,
        "culture_ml_per_plasmid": 30,
        "total_culture_ml": 60,
        "culture_temperature_c": 37,
        "shaking_rpm": 220,
        "shaking_hours": 14,
        "heat_shock_performed": False,
        "extraction_portions": {"PE2": 9, "pU6": 6},
        "ebg_treatment_count": 1,
        "P1_P2_MP3_ul_per_portion": [250, 250, 125],
        "elution_volume_ul": None,
        "DW1_used": None,
        "kit_manual_sha256": sha(kit_pdf),
        "previous_wetlab_data_and_figures_preserved": True,
    }

table_size = None
for number, line in enumerate(text.splitlines(), 1):
    if line.startswith("|"):
        size = len(rows(line)[0])
        if table_size is None:
            table_size = size
        assert size == table_size, f"表格列数不一致，第 {number} 行"
    else:
        table_size = None

print(json.dumps({
    "status": "PASS",
    "scope": "记录转录、加样量、文档结构与附件完整性；未重新运行湿实验或序列性能验证",
    "candidate_records": 16,
    "pcr_primer_records": 8,
    "dna_values": 40,
    "first_round_formal_pcr_records": 40,
    "first_round_backup_pcr_records": 4,
    "first_round_ntc_reactions": 4,
    "pcr_provenance_supplement_added": has_pcr_supplement,
    "second_round_formal_samples": 20 if has_pcr_supplement else None,
    "second_round_control_and_backup_counts": "未单独确认" if has_pcr_supplement else None,
    "sanger_sample_count": 30,
    "sanger_results_text_preserved": True if has_preliminary else None,
    "preliminary_experiment_added": has_preliminary,
    "preliminary_plated_wells": 15 if has_preliminary else None,
    "preliminary_treatment_wells": 5 if has_preliminary else None,
    "images": image_hashes,
    "repeat_gel_checks": repeat_gel_checks,
    "source_protocols": protocol_hashes,
    "plasmid_preparation": plasmid_audit,
    "markdown_sha256": sha(TEXT_PATH),
}, ensure_ascii=False, indent=2))
