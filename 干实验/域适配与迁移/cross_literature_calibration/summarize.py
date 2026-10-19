"""Generate descriptive results from measurements without prewritten success claims."""

import argparse
import json
from pathlib import Path

import pandas as pd


def generate_report(df_metrics, report_path, json_path):
    grouped = (
        df_metrics.groupby(["method", "k"])
        .agg(
            n_seeds=("seed", "nunique"),
            spearman=("spearman", "mean"),
            spearman_std=("spearman", "std"),
            mae=("mae", "mean"),
            mae_std=("mae", "std"),
            slope=("calibration_slope", "mean"),
            intercept=("calibration_intercept", "mean"),
        )
        .reset_index()
    )
    lines = [
        "# 跨文献动态标定实验结果",
        "",
        "各方法使用同一固定评估集。目标校准样本按位点独立、与标签无关地挑选，并随 k 嵌套增加。",
        "排序相关性反映排序能力；绝对误差和斜率、截距反映数值标定。斜率的理想值为 1，截距为 0。",
        "零样本 TabPFN 使用固定模型种子，只计算一次。其余种子控制校准样本选择；神经网络的源域初始化也随种子变化，其标准差同时包含初始化变化。",
        "",
        "| 方法 | k | 种子数 | Spearman 均值 | 标准差 | MAE 均值 | 斜率 | 截距 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in grouped.itertuples():
        std = f"{r.spearman_std:.4f}" if pd.notna(r.spearman_std) else "—"
        lines.append(
            f"| {r.method} | {r.k} | {r.n_seeds} | {r.spearman:.4f} | {std} | {r.mae:.4f} | {r.slope:.4f} | {r.intercept:.4f} |"
        )
    zero = grouped[grouped.method == "zero_shot_source"]
    if not zero.empty:
        base = zero.iloc[0]
        lines.extend(["", "## 与零样本预测的差异", ""])
        for r in grouped[grouped.method == "in_context_policy"].itertuples():
            lines.append(
                f"- k={r.k}：MAE 变化 {r.mae - base.mae:+.4f}，Spearman 变化 {r.spearman - base.spearman:+.4f}，斜率 {r.slope:.4f}。"
            )
    lines.extend(
        [
            "",
            "这些结果对应所记录的数据划分、源样本池和模型配置。是否实现有效标定，应结合误差下降、斜率/截距变化和比较方法共同判断。",
            "",
        ]
    )
    Path(report_path).write_text("\n".join(lines))
    rows = json.loads(grouped.to_json(orient="records"))
    Path(json_path).write_text(
        json.dumps(
            {"status": "completed", "total_records": len(df_metrics), "summary_table": rows},
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--results-dir", type=Path, required=True)
    p.add_argument("--reports-dir", type=Path, required=True)
    args = p.parse_args()
    args.reports_dir.mkdir(parents=True, exist_ok=True)
    generate_report(
        pd.read_csv(args.results_dir / "calibration_metrics.csv"),
        args.reports_dir / "CALIBRATION_REPORT.md",
        args.reports_dir / "summary.json",
    )
