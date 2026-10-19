"""检查逐项实验记录结构及关键条件，保留上一版附件与原文件。"""

import hashlib
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OLD = BASE / "手抄版_20261012"
BODY = HERE / "手抄正文.md"
text = BODY.read_text(encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


old_audit = json.loads((OLD / "核对结果.json").read_text(encoding="utf-8"))
assert sha(OLD / "手抄正文.md") == old_audit["body_sha256"]
assert sha(OLD / "数据与图片附件.md") == old_audit["appendix_sha256"]
assert sha(OLD / old_audit["archive"]["name"]) == old_audit["archive"]["sha256"]
source = BASE / "TFM_湿实验原始记录本_质粒补充版.md"
assert sha(source) == old_audit["source_unchanged_sha256"]

records = re.findall(r"^## 实验(\d+) ([^\n]+)\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
assert [int(row[0]) for row in records] == list(range(1, 19))
for number, title, body in records:
    for label in ["日期：", "目的：", "材料：", "### 步骤", "### 结果"]:
        assert body.count(label) == 1, (number, label)
    assert body.index("日期：") < body.index("目的：") < body.index("材料：") < body.index("### 步骤") < body.index("### 结果")
assert len(re.findall(r"^## 准备记录", text, flags=re.M)) == 2
assert len(re.findall(r"^## 设计记录", text, flags=re.M)) == 1

expected = {
    1: ["日期：由合作者补录", "B528412", "B687002", "A610029", "A600305", "100 μL", "1 μL", "冰上10 min", "100 μg/mL", "1%琼脂", "37°C培养12 h"],
    2: ["各准备6支", "20 mL试管", "每管加5 mL", "37°C、220 rpm培养14 h", "每种质粒培养30 mL", "共60 mL"],
    3: ["B518162", "均分9份", "约3.33 mL", "均分6份", "每份5 mL", "P1 250 μL", "P2 250 μL", "MP3 125 μL", "EBG处理一次", "洗脱体积待补", "192.79 ng/μL", "53 ng/μL"],
    4: ["9月11日", "2 mL", "稀释5倍", "30个", "1.5×10⁶"],
    5: ["9月13日至14日", "每档5孔", "500 μL", "160、240、320", "2840、2760、2680", "约18 h", "60%至70%"],
    6: ["9月14日", "HeLa 1孔", "仅转染试剂1孔", "pU6 3孔", "1.95 μL", "2.36 μL", "5.69 μL", "GoldenTran-DM 1 μL", "Opti-MEM 9 μL", "Opti-MEM 19 μL"],
    7: ["9月15日", "约24 h", "未见mCherry", "结束本批培养"],
    8: ["9月15日晚上", "F、D、H、E", "C、1、2、3、4", "15 μL", "485 μL", "40孔"],
    9: ["9月16日中午和下午", "40.85 μL", "64.15 μL", "1.25 μL", "3.75 μL", "2.36 μL", "2.64 μL", "将DNA液加入转染试剂液", "室温10 min", "20 μL复合物", "375 ng", "125 ng"],
    10: ["9月17日", "约24 h", "500 μL", "各完成一次"],
    11: ["9月19日上午", "AA0902-A", "PBS 500 μL", "胰酶100 μL", "400 μL", "12,000 rpm", "PBS 200 μL", "PBS 180 μL", "20 mg/mL", "20 μL", "CB 200 μL", "70°C 10 min", "异丙醇100 μL", "IR 500 μL", "WB 600 μL", "预热EB 50 μL", "洗脱液加回原柱"],
    12: ["9月19日", "NanoDrop", "EB调零", "1至2 μL", "−20°C", "29至131 ng/μL"],
    13: ["9月20日", "AF0802-A", "50 μL", "2×Mix 25 μL", "各2 μL", "gDNA 100 ng", "13份", "29 μL", "D4-1、FC-2、E1-1、H1-2", "50 ng", "共48管", "稀释2倍", "4倍", "95°C 3 min", "56°C 15 s", "共30循环", "72°C 5 min"],
    14: ["9月20日", "2%琼脂糖", "1×TAE", "100 bp Marker", "5 μL", "120 V", "20至25 min", "F、E、H", "NTC为空白", "D主要产物约100 bp，取消测序"],
    15: ["首轮PCR后、第二轮PCR前", "AE0101", "100 μL", "45 μL", "等体积DB", "600 μL", "40 μL", "产物损毁"],
    16: ["9月21日", "各10份", "按实验13", "按实验14", "F首轮、E和H第二轮", "共30份，由生工纯化"],
    17: ["9月23日整理结果", "2180510844", "Handle-F、Handle-R", "60条", "重叠峰"],
    18: ["9月28日", "2180512413", "同批30份", "new_F", "30条清晰正向", "120至137", "Q49至Q62", "主峰分别为A、G、T", "作为复核线索", "90条Sanger", "留待后续定量验证"],
}
for n, _, content in records:
    for value in expected[int(n)]:
        assert value in content, (n, value)

for value in ["2026年10月13日", "C组转染PE2与pU6空载体", "4500 μL", "血清500 μL", "三抗50 μL", "287、270、286、274 bp", "125、130、143", "C6362221G0", "#132775", "#132777"]:
    assert value in text
assert not any(value in text for value in ["“", "”", "？", "热激", "72 h", "编辑成功", "三次生物学重复"])
assert not re.search(r"/Users/|file://|sandbox:/|kmaycial", text)

appendix = OLD / "数据与图片附件.md"
images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", appendix.read_text(encoding="utf-8"))
assert len(images) == 9
copy_names = [appendix.name] + images + ["附件/B518162_ZH_P.pdf"]
assets = {}
for name in copy_names:
    src, dst = OLD / name, HERE / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        assert sha(src) == sha(dst)
    else:
        shutil.copy2(src, dst)
    assert sha(src) == sha(dst)
    assets[name] = sha(dst)

archive_path = HERE / "TFM_逐项实验手抄记录_正文与附件.zip"
members = [BODY.name] + copy_names
with ZipFile(archive_path, "x", compression=ZIP_DEFLATED) as archive:
    for name in members:
        archive.write(HERE / name, name)
with ZipFile(archive_path) as archive:
    assert archive.testzip() is None
    assert archive.namelist() == members
    for name in members:
        assert archive.read(name) == (HERE / name).read_bytes()

count = len(re.sub(r"\s", "", text))
source_count = len(re.sub(r"\s", "", source.read_text(encoding="utf-8")))
report = {
    "status": "PASS",
    "scope": "按实验重排，关键条件与已确认记录对应；未新增实验或分析",
    "experiment_records": 18,
    "preparation_records": 2,
    "computational_design_records": 1,
    "body_nonwhitespace_characters": count,
    "reduction_vs_full_percent": round((1 - count / source_count) * 100, 1),
    "original_files_preserved": True,
    "body_sha256": sha(BODY),
    "copied_unchanged": assets,
    "archive": {"name": archive_path.name, "members": len(members), "crc_and_bytes_verified": True, "sha256": sha(archive_path)},
}
(HERE / "核对结果.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: report[key] for key in ["status", "experiment_records", "body_nonwhitespace_characters", "reduction_vs_full_percent", "archive"]}, ensure_ascii=False, indent=2))
