"""检查手抄正文、机械摘录附件和源文件，生成配套交付包。"""

import hashlib
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE / "TFM_湿实验原始记录本_质粒补充版.md"
BODY = HERE / "手抄正文.md"
APPENDIX = HERE / "数据与图片附件.md"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def section(text, start, end):
    assert text.count(start) == 1 and text.count(end) == 1
    return text.split(start, 1)[1].split(end, 1)[0].strip()


def tables(text):
    return re.findall(r"^\|.*(?:\n\|.*)*", text, flags=re.M)


source = SOURCE.read_text(encoding="utf-8")
body = BODY.read_text(encoding="utf-8")
appendix = APPENDIX.read_text(encoding="utf-8")
previous_audit = json.loads((BASE / "核对资料/质粒补充版核对结果.json").read_text(encoding="utf-8"))
assert sha(SOURCE) == previous_audit["markdown_sha256"]
assert sha(BASE / previous_audit["archive"]["name"]) == previous_audit["archive"]["sha256"]

for start, end in [
    ("### 1.1 正式样品与编号", "### 1.2 实验时间线"),
    ("### 2.3 筛选结果", "## 3 质粒订购与准备"),
    ("### 3.3 交付与质检", "### 3.4 合作者使用的材料"),
    ("### 5.2 订购序列", "### 5.3 引物准备"),
    ("### 9.10 送测产物来源", "## 10 首次Sanger测序"),
    ("### 10.2 首次测序引物", "### 10.3 实验结果"),
    ("### 12.2 最终引物", "### 12.3 核对方法"),
    ("## 附录A DNA定量", "## 附录B PCR加样表"),
    ("## 附录B PCR加样表", "## 附录C pegRNA序列"),
    ("## 附录C pegRNA序列", "## 附录D 资料目录"),
]:
    for table in tables(section(source, start, end)):
        assert table in appendix, f"源表格变更：{start}"

for start, end in [
    ("### 3.7 质粒提取", "### 3.8 质粒使用记录"),
    ("### 9.8 E、H产物纯化", "### 9.9 E、H再次扩增"),
]:
    assert section(source, start, end) in appendix

original_results = section(source, "### 13.2 读取质量", "### 13.7 本轮完成情况")
original_results = re.sub(r"^### 13\.\d+ ", "#### ", original_results, flags=re.M)
assert original_results in appendix

for phrase in [
    "2026年10月12日", "共40份样品", "C组转染PE2与pU6空载体", "样品末尾1、2代表两块细胞板",
    "DMEM 4500 μL", "血清500 μL", "三抗50 μL", "C6362221G0", "#132775", "#132777",
    "B528412", "B687002", "A610029", "A600305", "B518162", "AA0902-A", "AF0802-A", "AE0101",
    "100 μg/mL", "1%琼脂粉", "PE2、pU6各用6支20 mL试管", "每管5 mL", "220 rpm培养14 h",
    "每种30 mL", "PE2均分9份", "pU6均分6份", "P1 250 μL、P2 250 μL、MP3 125 μL", "EBG处理一次",
    "洗脱体积待补", "1.5×10⁶个/mL", "每档5孔", "纯HeLa 1孔", "仅转染试剂1孔", "PE2加空pU6 3孔",
    "15 μL细胞悬液加485 μL", "375 ng", "125 ng", "GoldenTran-DM 1 μL", "40.85 μL", "64.15 μL",
    "1.25 μL", "3.75 μL", "2.36 μL", "2.64 μL", "将DNA液加入转染试剂液", "约24 h后",
    "9月19日上午", "CB 200 μL", "70°C孵育10 min", "异丙醇100 μL", "IR 500 μL", "WB 600 μL",
    "12,000 rpm", "65至70°C预热EB 50 μL", "29至131 ng/μL", "每管50 μL", "2×Mix 25 μL",
    "共48管", "95°C 3 min", "共30循环", "2%琼脂糖", "120 V", "D主要产物约100 bp，取消测序",
    "F首轮、E和H第二轮产物", "由生工纯化", "2180510844", "2180512413", "返回60条读段", "返回30条读段",
    "共90条读段", "目标主峰分别为A、G、T", "作为后续复核线索", "留待后续定量验证",
]:
    assert phrase in body, phrase
assert not any(p in body for p in ["三次生物学重复", "60份样品", "72 h", "三代测序", "编辑成功", "“", "”", "？"])
assert len(re.sub(r"\s", "", body)) <= 3600
for number in range(1, 6):
    assert f"附件{number}" in body
    assert f"## 附件{number} " in appendix

for text in [body, appendix]:
    assert not re.search(r"/Users/|file://|sandbox:/|kmaycial", text)
    width = None
    for line in text.splitlines():
        if line.startswith("|"):
            size = len(line.strip("|").split("|"))
            if width is None:
                width = size
            assert size == width
        else:
            width = None

images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", appendix)
assert len(images) == len(set(images)) == 9
source_images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", source)
assert images == source_images
assets = images + ["附件/B518162_ZH_P.pdf"]
asset_hashes = {}
for rel in assets:
    old, new = BASE / rel, HERE / rel
    new.parent.mkdir(parents=True, exist_ok=True)
    if new.exists():
        assert sha(new) == sha(old)
    else:
        shutil.copy2(old, new)
    asset_hashes[rel] = sha(new)
    assert sha(old) == sha(new)

archive_path = HERE / "TFM_手抄记录_正文与附件.zip"
members = [BODY.name, APPENDIX.name] + assets
with ZipFile(archive_path, "x", compression=ZIP_DEFLATED) as archive:
    for rel in members:
        archive.write(HERE / rel, rel)
with ZipFile(archive_path) as archive:
    assert archive.testzip() is None
    assert archive.namelist() == members
    for rel in members:
        assert archive.read(rel) == (HERE / rel).read_bytes()

count = len(re.sub(r"\s", "", body))
source_count = len(re.sub(r"\s", "", source))
report = {
    "status": "PASS",
    "scope": "手抄压缩、关键事实、附件原文及图片一致性；未新增实验或重新分析测序",
    "body_nonwhitespace_characters": count,
    "source_nonwhitespace_characters": source_count,
    "reduction_percent": round((1 - count / source_count) * 100, 1),
    "source_unchanged_sha256": sha(SOURCE),
    "body_sha256": sha(BODY),
    "appendix_sha256": sha(APPENDIX),
    "copied_assets": asset_hashes,
    "archive": {"name": archive_path.name, "members": len(members), "crc_and_bytes_verified": True, "sha256": sha(archive_path)},
}
(HERE / "核对结果.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: report[key] for key in ["status", "body_nonwhitespace_characters", "reduction_percent", "archive"]}, ensure_ascii=False, indent=2))
