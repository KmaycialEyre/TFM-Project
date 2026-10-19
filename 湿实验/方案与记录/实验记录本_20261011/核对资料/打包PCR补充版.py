"""核对当前版本，生成带图片的交付包，保留先前交付文件。"""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

BASE = Path(__file__).resolve().parent.parent
MD = BASE / "TFM_湿实验原始记录本_PCR补充版.md"
ARCHIVE = BASE / "TFM_湿实验原始记录本_PCR补充版_含图片.zip"

result = subprocess.run(
    [sys.executable, str(BASE / "核对资料/核对记录本.py"), MD.name],
    capture_output=True, text=True,
)
if result.returncode:
    sys.stderr.write(result.stderr)
    raise SystemExit(result.returncode)
audit = json.loads(result.stdout)
assert audit["status"] == "PASS"

images = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", MD.read_text(encoding="utf-8"))
files = [MD.name] + images
assert len(set(files)) == len(files) == 10
with ZipFile(ARCHIVE, "x", compression=ZIP_DEFLATED) as archive:
    for name in files:
        archive.write(BASE / name, name)
with ZipFile(ARCHIVE) as archive:
    assert archive.testzip() is None
    assert archive.namelist() == files
    for name in files:
        assert archive.read(name) == (BASE / name).read_bytes()

audit["archive"] = {
    "name": ARCHIVE.name,
    "member_count": len(files),
    "markdown_count": 1,
    "image_count": len(images),
    "crc_and_bytes_verified": True,
    "sha256": hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
}
(BASE / "核对资料/PCR补充版核对结果.json").write_text(
    json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"status": "PASS", "markdown": MD.name, **audit["archive"]}, ensure_ascii=False, indent=2))
