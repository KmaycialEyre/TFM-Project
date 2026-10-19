"""CSV validation and lightweight UI rows; no model imports."""
from __future__ import annotations

import csv
import io
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for source in (ROOT / "src", ROOT / "research/team"):
    sys.path.insert(0, str(source))

MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
DESIGN_DEFAULTS = {"pbs_lengths": "7-15", "rt_overhang_lengths": "3-19",
                   "max_edit_distance": 25, "max_edit_length": 40}


def design_input(payload):
    """Validate one browser design and serialize the existing generator contract."""
    from pipelines.generator_ranker.generator.core import parse_editseq, GenerationError

    if not isinstance(payload, dict):
        raise ValueError("请填写一项编辑任务。")
    if set(payload) - {"name", "editseq", *DESIGN_DEFAULTS}:
        raise ValueError("设计参数包含不支持的字段。")
    if not isinstance(payload.get("editseq"), str):
        raise ValueError("请输入带编辑标记的 DNA 序列。")
    sequence = "".join(payload["editseq"].split()).upper()
    if not sequence or len(sequence) > 10000:
        raise ValueError("编辑序列不能为空，且最长 10,000 个字符。")
    name = payload.get("name", "")
    if not isinstance(name, str) or len(name.strip()) > 80:
        raise ValueError("任务名称最长 80 个字符。")
    design = {"name": name.strip() or "编辑任务", "editseq": sequence}
    counts = []
    for field, label in (("pbs_lengths", "PBS 长度"), ("rt_overhang_lengths", "RTT 编辑后延伸长度")):
        value = payload.get(field, DESIGN_DEFAULTS[field])
        if not isinstance(value, str) or len(value) > 200:
            raise ValueError(f"{label}请填写一个长度、范围或长度列表。")
        value = re.sub(r"\s+", "", value).replace("，", ";").replace(",", ";").replace("；", ";")
        if re.fullmatch(r"\d{1,3}-\d{1,3}", value):
            start, stop = map(int, value.split("-"))
            if not 1 <= start <= stop <= 100:
                raise ValueError(f"{label}需在 1～100 之间，范围从小到大。")
            values = list(range(start, stop + 1))
        elif re.fullmatch(r"\d{1,3}(;\d{1,3})*", value):
            values = list(dict.fromkeys(map(int, value.split(";"))))
            if not all(1 <= v <= 100 for v in values):
                raise ValueError(f"{label}需在 1～100 之间。")
        else:
            raise ValueError(f"{label}格式有误，例如 13、7-15 或 7;9;11。")
        design[field] = ";".join(map(str, values))
        counts.append(len(values))
    if math.prod(counts) > 256:
        raise ValueError("PBS 与 RTT 的长度组合最多 256 种，请缩小长度范围。")
    for field, label in (("max_edit_distance", "最大编辑距离"), ("max_edit_length", "最大编辑长度")):
        value = payload.get(field, DESIGN_DEFAULTS[field])
        if isinstance(value, bool) or not isinstance(value, (int, str)) or not re.fullmatch(r"\d{1,3}", str(value)) or not 1 <= int(value) <= 100:
            raise ValueError(f"{label}需为 1～100 的整数。")
        design[field] = int(value)
    try:
        parsed = parse_editseq(sequence, max_edit_length=design["max_edit_length"])
    except GenerationError as exc:
        messages = {
            "invalid_edit_brackets": "请用一组圆括号标出编辑位置，例如 (A/G)、(+AT) 或 (-AT)。",
            "invalid_dna": "DNA 序列请使用 A、C、G、T，编辑标记放在圆括号内。",
            "unequal_replacement_lengths": "替换前后的碱基数需相同；插入用 (+AT)，删除用 (-AT)。",
            "declared_edit_absent": "替换前后的序列相同，请填写实际修改。",
            "unchanged_edit_flank_inside_brackets": "请将两端未发生变化的碱基移到括号外。",
            "invalid_edit_token": "编辑标记格式有误：替换 (A/G)、插入 (+AT)、删除 (-AT)。",
            "edit_too_long": "本次编辑超过设定的最大编辑长度，请调整参数。",
            "insufficient_flanking_sequence": "请在编辑标记左右各保留至少 99 个碱基，建议各 100 个以上。",
        }
        raise ValueError(messages.get(exc.code, "编辑序列格式有误，请检查编辑标记。")) from exc
    design["editseq"] = parsed.normalized_editseq
    buffer = io.StringIO()
    fields = ["editseq", *DESIGN_DEFAULTS]
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerow({key: design[key] for key in fields})
    return design, buffer.getvalue().encode("utf-8")


def read_input(path: Path):
    import pandas as pd
    from tfm_pe.data.unified.features import F1_SEQUENCE_V1_COLUMNS
    from pipelines.generator_ranker.feature_encoding import CATEGORICAL_DNA_WIDTHS

    raw = path.read_bytes()
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("CSV 不能为空，且需小于 10 MB。")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("请将 CSV 保存为 UTF-8 编码。") from exc
    parsed = list(csv.reader(io.StringIO(text), strict=True))
    if len(parsed) < 2 or not parsed[0]:
        raise ValueError("CSV 需要列名和至少一条数据。")
    if len(set(parsed[0])) != len(parsed[0]):
        raise ValueError("CSV 包含重复列名。")
    if any(len(row) != len(parsed[0]) for row in parsed[1:] if row):
        raise ValueError("CSV 各行列数不一致，请检查引号与逗号。")
    frame = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    if not 1 <= len(frame) <= MAX_ROWS:
        raise ValueError(f"CSV 需包含 1～{MAX_ROWS} 条数据。")
    if "editseq" in frame and not set(F1_SEQUENCE_V1_COLUMNS).issubset(frame):
        from pipelines.generator_ranker.task_csv import load_generator_tasks
        from pipelines.generator_ranker.generator.core import parse_editseq
        # Bound task expansion before the original parser constructs ranges.
        if len(frame) > 20:
            raise ValueError("一次最多上传 20 项编辑任务。")
        for column in ("pbs_lengths", "rt_overhang_lengths"):
            for value in frame.get(column, []):
                import re
                numbers = [int(v) for v in re.findall(r"\d+", value)]
                if len(numbers) > 100 or any(v > 100 for v in numbers):
                    raise ValueError(f"{column} 需使用 1～100 范围内的长度。")
        try:
            tasks = load_generator_tasks(path)
            for task in tasks:
                if len(task.request.editseq) > 10000:
                    raise ValueError("编辑序列最长 10,000 个字符。")
                parse_editseq(task.request.editseq, max_edit_length=task.config.max_edit_length)
        except ValueError as exc:
            raise ValueError(f"编辑任务格式有误：{exc}") from exc
        return "tasks", frame
    required = [*F1_SEQUENCE_V1_COLUMNS, "canonical_target_74", "spacer", "pbs", "rtt"]
    missing = [c for c in required if c not in frame]
    if missing:
        raise ValueError("缺少评分列：" + ", ".join(missing[:8]) + ("…；请参考示例 CSV。" if len(missing) > 8 else "。"))
    for column in F1_SEQUENCE_V1_COLUMNS:
        if column in CATEGORICAL_DNA_WIDTHS:
            width = CATEGORICAL_DNA_WIDTHS[column]
            valid = frame[column].map(lambda x: len(x) <= width and set(x.upper()) <= set("ACGT"))
        else:
            frame[column] = frame[column].map(lambda x: {"true": "1", "false": "0"}.get(x.lower(), x))
            def numeric(value):
                try:
                    return value == "" or math.isfinite(float(value))
                except ValueError:
                    return False
            valid = frame[column].map(numeric)
        if not valid.all():
            raise ValueError(f"第 {int(valid[~valid].index[0]) + 2} 行的 {column} 格式有误。")
        if column not in CATEGORICAL_DNA_WIDTHS:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    for column in ("canonical_target_74", "spacer", "pbs", "rtt"):
        frame[column] = frame[column].str.strip().str.upper()
        valid = frame[column].map(lambda x: bool(x) and set(x) <= set("ACGT") and len(x) <= 10000)
        if column == "canonical_target_74":
            valid &= frame[column].str.len() == 74
        if not valid.all():
            raise ValueError(f"{column} 序列有误，请使用 A/C/G/T；canonical_target_74 需为 74 位。")
    if "rna_id" in frame:
        if frame.rna_id.str.strip().eq("").any() or frame.rna_id.duplicated().any():
            raise ValueError("rna_id 需非空且不重复。")
        if frame.rna_id.str.len().gt(100).any():
            raise ValueError("rna_id 最长 100 个字符。")
    return "features", frame


def preview(frame, mode):
    rows = []
    for index, row in frame.reset_index(drop=True).iterrows():
        rows.append({"index": int(index), "name": str(row.get("rna_id", f"RNA-{index+1:03d}")),
                     "spacer": str(row.get("spacer", "")), "editseq": str(row.get("editseq", "")),
                     "pbs_length": len(str(row.get("pbs", ""))),
                     "rtt_length": len(str(row.get("rtt", ""))), "score": None})
    return rows
