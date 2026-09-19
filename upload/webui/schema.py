"""CSV validation and lightweight UI rows; no model imports."""
from __future__ import annotations

import csv
import io
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for source in (ROOT / "src", ROOT / "research/team"):
    sys.path.insert(0, str(source))

MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000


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
