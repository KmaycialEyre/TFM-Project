import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectDir = "/Users/kmaycial/Downloads/agent/TFM Project";
const payloadPath = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_pegrna_best16.json");
const outputDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/16条候选汇总_20260822");
const outputPath = path.join(outputDir, "HeLa_PE2_pegRNA_best16_combined_round1_round2.xlsx");
const previewDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/16条候选汇总过程/预览图");

const payload = JSON.parse(await fs.readFile(payloadPath, "utf8"));
const selected = payload.selection;
const pool = payload.candidate_pool_summary;
const decisions = new Map(payload.locus_decisions.map((item) => [item.locus, item]));

const workbook = Workbook.create();
const summary = workbook.worksheets.add("最终16条");
const sequences = workbook.worksheets.add("克隆与全长序列");
const contexts = workbook.worksheets.add("靶区与设计参数");
const poolSheet = workbook.worksheets.add("候选池决策");
const qcSheet = workbook.worksheets.add("QC与来源");
const manifest = workbook.worksheets.add("实验记录模板");

const palette = {
  navy: "#17324D",
  blue: "#2F75B5",
  teal: "#1F7A8C",
  lightBlue: "#DCEAF7",
  lightTeal: "#DDEFF0",
  green: "#D9EAD3",
  greenText: "#27632A",
  amber: "#FFF2CC",
  amberText: "#8A5A00",
  red: "#F4CCCC",
  redText: "#9C0006",
  gray: "#E7E6E6",
  lightGray: "#F5F7F9",
  dark: "#243444",
  white: "#FFFFFF",
};

function titleBand(sheet, range, text) {
  const r = sheet.getRange(range);
  r.merge();
  r.values = [[text]];
  r.format = {
    fill: palette.navy,
    font: { bold: true, color: palette.white, size: 16 },
    verticalAlignment: "center",
    horizontalAlignment: "left",
  };
  r.format.rowHeight = 34;
}

function noteBand(sheet, range, text) {
  const r = sheet.getRange(range);
  r.merge();
  r.values = [[text]];
  r.format = {
    fill: palette.lightBlue,
    font: { color: palette.dark, italic: true, size: 10 },
    wrapText: true,
    verticalAlignment: "center",
  };
  r.format.rowHeight = 38;
}

function sectionBand(sheet, range, text) {
  const r = sheet.getRange(range);
  r.merge();
  r.values = [[text]];
  r.format = {
    fill: palette.lightTeal,
    font: { bold: true, color: palette.navy, size: 11 },
    verticalAlignment: "center",
  };
  r.format.rowHeight = 24;
}

function headerStyle(range) {
  range.format = {
    fill: palette.blue,
    font: { bold: true, color: palette.white, size: 10 },
    wrapText: true,
    verticalAlignment: "center",
    horizontalAlignment: "center",
    borders: { preset: "outside", style: "thin", color: "#8FA9C1" },
  };
  range.format.rowHeight = 34;
}

function setColumnWidths(sheet, widths) {
  for (const [col, width] of Object.entries(widths)) {
    sheet.getRange(`${col}:${col}`).format.columnWidth = width;
  }
}

function boolZh(value) {
  return value ? "是" : "否";
}

function pct(value) {
  return Number.isFinite(value) ? value : null;
}

// ----------------------------- 最终16条 -----------------------------
summary.showGridLines = false;
titleBand(summary, "A1:S1", "HeLa PE2 pegRNA 最终16条（第一轮 + 第二轮综合筛选）");
noteBand(
  summary,
  "A2:S2",
  "结论：保留 FANCF、DNMT1、VEGFA，并用第二轮 HEK3 补齐第4个位点；每个位点4条。这里的 predicted_efficiency 是生成器模型分数，用于相对排序，不是实际编辑百分比。"
);
summary.getRange("A4:H4").values = [[
  "合并候选", null,
  "硬筛合格", null,
  "最终入选", null,
  "实验单元（含NTC）", null,
]];
summary.getRange("B4").formulas = [["=SUM('候选池决策'!$D$6:$D$12)"]];
summary.getRange("D4").formulas = [["=SUM('候选池决策'!$F$6:$F$12)"]];
summary.getRange("F4").formulas = [["=COUNTA($A$9:$A$24)"]];
summary.getRange("H4").formulas = [["=COUNTA('实验记录模板'!$A$5:$A$55)"]];
summary.getRange("A4:H4").format = {
  fill: palette.lightTeal,
  font: { bold: true, color: palette.dark },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9EB7B9" },
};
summary.getRange("B4:D4").format.numberFormat = "#,##0";
summary.getRange("F4:H4").format.numberFormat = "#,##0";
summary.getRange("A4:H4").format.rowHeight = 28;
summary.getRange("A6:S6").merge();
summary.getRange("A6:S6").values = [[
  "选择原则：先通过序列/构建硬筛，再维持原定4×4结构与平滑组内梯度。全局直接取Top16会集中为EMX1 10条、VEGFA 3条、DNMT1 2条、FANCF 1条，无法回答四个位点的比较问题。"
]];
summary.getRange("A6:S6").format = { font: { bold: true, color: palette.teal }, wrapText: true };
summary.getRange("A6:S6").format.rowHeight = 34;

const summaryHeaders = [
  "面板ID", "基因座", "位点类型", "目标编辑", "效率档", "轮次", "原始rank",
  "预测分数\n(0–1)", "HeLa距离\n(越低越近)", "spacer（基因组）", "spacer GC",
  "PBS nt", "RTT nt", "PAM破坏", "文献锚定", "U6首位改G", "序列QC", "选择理由", "注意事项",
];
summary.getRange("A8:S8").values = [summaryHeaders];
headerStyle(summary.getRange("A8:S8"));
const summaryRows = selected.map((r) => [
  r.panel_id,
  r.locus,
  r.locus_type,
  r.genomic_edit,
  r.tier,
  r.round,
  r.rank,
  r.predicted_efficiency,
  r.nearest_hela_squared_distance,
  r.spacer,
  r.spacer_gc,
  r.pbs_length,
  r.rtt_length,
  boolZh(r.pam_disrupted),
  boolZh(r.published_anchor_spacer),
  boolZh(r.u6_5p_g_adjusted),
  r.sequence_qc,
  r.selection_reason,
  r.caveat || "—",
]);
summary.getRange("A9:S24").values = summaryRows;
summary.getRange("A9:S24").format = {
  font: { size: 9, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
summary.getRange("G9:G24").format.numberFormat = "0";
summary.getRange("H9:H24").format.numberFormat = "0.000";
summary.getRange("I9:I24").format.numberFormat = "0.0";
summary.getRange("K9:K24").format.numberFormat = "0%";
summary.getRange("L9:M24").format.numberFormat = "0";
summary.getRange("A9:Q24").format.horizontalAlignment = "center";
summary.getRange("C9:C24").format.horizontalAlignment = "left";
summary.getRange("J9:J24").format.horizontalAlignment = "left";
summary.getRange("R9:S24").format.horizontalAlignment = "left";
summary.getRange("A9:S24").format.rowHeight = 62;
summary.tables.add("A8:S24", true, "SelectedBest16").style = "TableStyleMedium2";
summary.getRange("H9:H24").conditionalFormats.add("dataBar", { color: palette.teal, gradient: true });
summary.getRange("Q9:Q24").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
summary.getRange("P9:P24").conditionalFormats.add("containsText", {
  text: "是",
  format: { fill: palette.amber, font: { color: palette.amberText } },
});
summary.getRange("N9:N24").conditionalFormats.add("containsText", {
  text: "是",
  format: { fill: palette.green, font: { color: palette.greenText } },
});
summary.freezePanes.freezeRows(8);
summary.freezePanes.freezeColumns(2);
setColumnWidths(summary, {
  A: 12, B: 10, C: 22, D: 10, E: 9, F: 9, G: 18, H: 12, I: 13, J: 25,
  K: 10, L: 8, M: 8, N: 10, O: 10, P: 11, Q: 10, R: 43, S: 44,
});

const scoreChart = summary.charts.add("bar", {
  chartType: "bar",
  title: "16条入选 pegRNA 的预测分数",
  hasLegend: false,
});
const scoreSeries = scoreChart.series.add("预测分数");
scoreSeries.categoryFormula = "'最终16条'!$A$9:$A$24";
scoreSeries.formula = "'最终16条'!$H$9:$H$24";
scoreSeries.fill = palette.teal;
scoreChart.setPosition("U2", "AC24");
scoreChart.titleTextStyle.fontSize = 12;
scoreChart.hasLegend = false;
scoreChart.xAxis = { axisType: "textAxis", textStyle: { fontSize: 9 } };
scoreChart.yAxis = { numberFormatCode: "0.0", min: 0, max: 0.8 };

// ------------------------- 克隆与全长序列 -------------------------
sequences.showGridLines = false;
titleBand(sequences, "A1:O1", "克隆与全长序列（全部为 5′→3′）");
noteBand(
  sequences,
  "A2:O2",
  "按当前生成器对应的 pU6-pegRNA-GG / BsaI 体系使用。不要把本表 overhang 直接移植到其他 backbone。extension = RTT + PBS；完整 pegRNA = U6 spacer + scaffold + extension。"
);
const seqHeaders = [
  "面板ID", "design_id", "spacer（基因组）", "U6 spacer", "PBS", "RTT", "extension",
  "scaffold", "完整 pegRNA", "spacer oligo F", "spacer oligo R", "extension oligo F",
  "extension oligo R", "PCR GG oligo 1", "PCR GG oligo 2",
];
sequences.getRange("A4:O4").values = [seqHeaders];
headerStyle(sequences.getRange("A4:O4"));
const seqRows = selected.map((r) => [
  r.panel_id,
  r.design_id,
  r.spacer,
  r.spacer_u6,
  r.pbs,
  r.rtt,
  r.extension,
  r.scaffold,
  r.pegrna,
  r.spacer_oligo_forward,
  r.spacer_oligo_reverse,
  r.extension_oligo_forward,
  r.extension_oligo_reverse,
  r.pcr_gg_oligo1,
  r.pcr_gg_oligo2,
]);
sequences.getRange("A5:O20").values = seqRows;
sequences.getRange("A5:O20").format = {
  font: { name: "Aptos Mono", size: 8, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
sequences.getRange("A5:A20").format = {
  font: { name: "Aptos", bold: true, size: 9, color: palette.dark },
  verticalAlignment: "top",
};
sequences.getRange("A5:O20").format.rowHeight = 96;
sequences.tables.add("A4:O20", true, "CloningSequences16").style = "TableStyleMedium2";
sequences.freezePanes.freezeRows(4);
sequences.freezePanes.freezeColumns(2);
setColumnWidths(sequences, {
  A: 12, B: 27, C: 24, D: 24, E: 18, F: 34, G: 45, H: 48,
  I: 58, J: 42, K: 42, L: 50, M: 50, N: 58, O: 62,
});

// ------------------------- 靶区与设计参数 -------------------------
contexts.showGridLines = false;
titleBand(contexts, "A1:R1", "靶区上下文与设计参数复核");
noteBand(
  contexts,
  "A2:R2",
  "所有16条均满足：original/edited oriented sequence 仅相差1个碱基；wide_initial/wide_mutated target 仅相差1个碱基；outside_validated_range=False；rt_overhang_matches=1。allele列按生成器定向序列报告。"
);
const contextHeaders = [
  "面板ID", "基因座", "靶链", "edit位置", "nick→edit距离", "PAM相对编辑", "原allele",
  "改后allele", "PAM前", "PAM后", "PAM破坏", "PBS GC", "extension GC", "原始RTT",
  "编辑RTT", "canonical target 74", "wide initial target", "wide mutated target",
];
contexts.getRange("A4:R4").values = [contextHeaders];
headerStyle(contexts.getRange("A4:R4"));
const contextRows = selected.map((r) => [
  r.panel_id,
  r.locus,
  r.target_strand,
  r.edit_position,
  r.nick_to_edit_distance,
  r.pam_relative_to_edit,
  r.original_allele,
  r.edited_allele,
  r.pam_before,
  r.pam_after,
  boolZh(r.pam_disrupted),
  r.pbs_gc,
  r.extension_gc,
  r.rtt_original,
  r.rtt,
  r.canonical_target_74,
  r.wide_initial_target,
  r.wide_mutated_target,
]);
contexts.getRange("A5:R20").values = contextRows;
contexts.getRange("A5:R20").format = {
  font: { name: "Aptos Mono", size: 8, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
contexts.getRange("A5:B20").format = { font: { name: "Aptos", size: 9, color: palette.dark }, verticalAlignment: "top" };
contexts.getRange("D5:F20").format.numberFormat = "0";
contexts.getRange("L5:M20").format.numberFormat = "0%";
contexts.getRange("A5:R20").format.rowHeight = 86;
contexts.tables.add("A4:R20", true, "TargetContext16").style = "TableStyleMedium2";
contexts.freezePanes.freezeRows(4);
contexts.freezePanes.freezeColumns(2);
setColumnWidths(contexts, {
  A: 12, B: 10, C: 9, D: 10, E: 12, F: 12, G: 10, H: 10, I: 10, J: 10,
  K: 10, L: 10, M: 12, N: 34, O: 34, P: 58, Q: 76, R: 76,
});

// --------------------------- 候选池决策 ---------------------------
poolSheet.showGridLines = false;
titleBand(poolSheet, "A1:O1", "第一轮 + 第二轮候选池审计与位点决策");
noteBand(
  poolSheet,
  "A2:O2",
  "合并时只计 ranked_candidates_all.csv 与 ranked_candidates_all (2).csv。ranked_candidates_all (1).csv 与第一轮的 design_id/rank/source_task_row 完全一致，仅有≤5×10⁻10的浮点差，因此作为重复导出排除。"
);
sectionBand(poolSheet, "A4:O4", "1. 位点级候选质量与最终决策");
const poolHeaders = [
  "轮次", "source_task_row", "位点", "候选数", "spacer数", "硬筛合格", "合格率",
  "合格spacer", "PAM破坏合格", "文献spacer合格", "最高合格分", "中位合格分",
  "最终入选", "决策", "理由",
];
poolSheet.getRange("A5:O5").values = [poolHeaders];
headerStyle(poolSheet.getRange("A5:O5"));
const poolRows = pool.map((item) => {
  const decision = decisions.get(item.locus);
  return [
    item.round,
    item.source_task_row,
    item.locus,
    item.n_total,
    item.n_spacers,
    item.n_hard_pass,
    null,
    item.n_clean_spacers,
    item.n_pam_disrupted_clean,
    item.n_published_spacer_clean,
    item.score_quantiles_clean["1"] ?? null,
    item.score_quantiles_clean["0.5"] ?? null,
    null,
    decision.decision,
    decision.reason,
  ];
});
poolSheet.getRange("A6:O12").values = poolRows;
poolSheet.getRange("G6").formulas = [["=IFERROR(F6/D6,0)"]];
poolSheet.getRange("G6:G12").fillDown();
poolSheet.getRange("M6").formulas = [["=COUNTIF('最终16条'!$B$9:$B$24,C6)"]];
poolSheet.getRange("M6:M12").fillDown();
poolSheet.getRange("D6:F12").format.numberFormat = "#,##0";
poolSheet.getRange("G6:G12").format.numberFormat = "0.0%";
poolSheet.getRange("H6:J12").format.numberFormat = "#,##0";
poolSheet.getRange("K6:L12").format.numberFormat = "0.000";
poolSheet.getRange("M6:M12").format.numberFormat = "0";
poolSheet.getRange("A6:N12").format.horizontalAlignment = "center";
poolSheet.getRange("O6:O12").format = { wrapText: true, verticalAlignment: "top" };
poolSheet.getRange("A6:O12").format.rowHeight = 54;
poolSheet.tables.add("A5:O12", true, "CandidatePoolDecisions").style = "TableStyleMedium2";
poolSheet.getRange("N6:N12").conditionalFormats.add("containsText", {
  text: "入选",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
poolSheet.getRange("N6:N12").conditionalFormats.add("containsText", {
  text: "剔除",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});
poolSheet.getRange("N6:N12").conditionalFormats.add("containsText", {
  text: "备选",
  format: { fill: palette.amber, font: { color: palette.amberText } },
});

sectionBand(poolSheet, "A14:I14", "2. 主要硬筛失败计数（标签可重叠）");
const failHeaders = [
  "位点", "spacer含TTTT", "extension含TTTT", "内部BsaI", "extension首位C",
  "PBS出8–15", "RTT出10–34", "spacer GC出35–75%", "同聚核苷酸>5",
];
poolSheet.getRange("A15:I15").values = [failHeaders];
headerStyle(poolSheet.getRange("A15:I15"));
const failRows = pool.map((item) => [
  item.locus,
  item.fail_counts.poly_t4_spacer,
  item.fail_counts.poly_t4_extension,
  item.fail_counts.internal_bsai,
  item.fail_counts.extension_starts_c,
  item.fail_counts.pbs_outside_8_15,
  item.fail_counts.rtt_outside_10_34,
  item.fail_counts.spacer_gc_outside_35_75,
  item.fail_counts.homopolymer_gt5,
]);
poolSheet.getRange("A16:I22").values = failRows;
poolSheet.getRange("B16:I22").format.numberFormat = "#,##0";
poolSheet.getRange("A16:I22").format.horizontalAlignment = "center";
poolSheet.tables.add("A15:I22", true, "HardFailCounts").style = "TableStyleMedium2";

sectionBand(poolSheet, "A24:O24", "3. 数据整合与解释边界");
const dqRows = [
  ["第一轮重复导出", "ranked_candidates_all (1).csv 不重复计入；与 ranked_candidates_all.csv 的候选身份完全一致。"],
  ["标签字段异常", "两轮的 sequence_name 均只有 task_000001，task_row 均只有1；分组必须使用 source_task_row + 靶区上下文 + design_id。"],
  ["全局Top16偏倚", "若只按分数取全局Top16，会得到 EMX1 10条、VEGFA 3条、DNMT1 2条、FANCF 1条，破坏4×4设计。"],
  ["第二轮性质", "CSV 是生成器预测输出，不是wet-lab编辑率结果；需要实际测序才能验证排序。"],
  ["HEK3 rank 1", "预测分0.476，但extension/RTT以C开头，按PE设计经验剔除；rank 2成为最高合格项。"],
];
poolSheet.getRange("A25:A29").values = dqRows.map((row) => [row[0]]);
for (let index = 0; index < dqRows.length; index += 1) {
  const row = 25 + index;
  poolSheet.getRange(`B${row}:O${row}`).merge();
  poolSheet.getRange(`B${row}:O${row}`).values = [[dqRows[index][1]]];
}
poolSheet.getRange("A25:A29").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
poolSheet.getRange("B25:O29").format = { wrapText: true, verticalAlignment: "center" };
poolSheet.getRange("A25:O29").format.rowHeight = 32;
poolSheet.freezePanes.freezeRows(5);
poolSheet.freezePanes.freezeColumns(3);
setColumnWidths(poolSheet, {
  A: 12, B: 16, C: 10, D: 11, E: 10, F: 11, G: 10, H: 12, I: 14, J: 14,
  K: 13, L: 13, M: 11, N: 17, O: 58,
});

// ---------------------------- QC与来源 ----------------------------
qcSheet.showGridLines = false;
titleBand(qcSheet, "A1:H1", "序列QC、筛选规则与证据来源");
noteBand(
  qcSheet,
  "A2:H2",
  "本工作簿将构建可行性作为硬门槛，将PAM是否破坏、文献spacer、HeLa模型距离、U6首位调整与GGGG作为排序/风险信息。硬筛无法替代细胞库存基因分型、off-target分析和实际编辑测序。"
);
sectionBand(qcSheet, "A4:B4", "1. 硬筛规则");
const rules = [
  ["生成器有效性", "outside_validated_range=False；rt_overhang_matches=1；关键字段无缺失"],
  ["组件一致性", "extension=RTT+PBS；pegRNA=U6 spacer+scaffold+extension；oligo正反向配对正确"],
  ["编辑一致性", "原始/编辑定向序列及wide target均仅相差1个碱基"],
  ["U6转录风险", "可变区spacer_u6和extension不含TTTT"],
  ["克隆风险", "完整insert不含额外BsaI位点GGTCTC/GAGACC"],
  ["RTT端碱基", "extension（即RTT起点）不以C开头"],
  ["长度窗口", "PBS 8–15 nt；RTT 10–34 nt"],
  ["序列组成", "spacer GC 35%–75%；最长同聚核苷酸≤5"],
];
qcSheet.getRange("A5:B12").values = rules;
qcSheet.getRange("A5:A12").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
qcSheet.getRange("B5:B12").format = { wrapText: true, verticalAlignment: "top" };
qcSheet.getRange("A5:B12").format.rowHeight = 30;

sectionBand(qcSheet, "D4:H4", "2. 最终16条复核结果");
const validationRows = [
  ["候选身份", "16/16 design_id唯一；完整pegRNA唯一"],
  ["DNA字母表", "16/16 所有构建序列仅含A/C/G/T"],
  ["组件拼接", "16/16 extension与完整pegRNA拼接正确"],
  ["oligo配对", "16/16 spacer与extension正反向oligo一致"],
  ["编辑上下文", "16/16 定向全序列和wide target均为单碱基差异"],
  ["硬筛风险", "16/16 无TTTT、无额外BsaI位点、RTT端非C、长度/GC/同聚物合格"],
  ["模型范围", "16/16 outside_validated_range=False 且 rt_overhang_matches=1"],
  ["软风险", "DNMT1-1含GGGG并有U6首位调整；多数位点编辑不破坏PAM，均已逐条标注"],
];
qcSheet.getRange("D5:E12").values = validationRows;
qcSheet.getRange("D5:D12").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
qcSheet.getRange("E5:E12").format = { wrapText: true, verticalAlignment: "top" };
qcSheet.getRange("D5:E12").format.rowHeight = 30;

sectionBand(qcSheet, "A14:H14", "3. 证据来源");
qcSheet.getRange("A15:C15").values = [["ID", "来源与支持判断", "URL / 本地路径"]];
headerStyle(qcSheet.getRange("A15:C15"));
const sourceRows = payload.sources.map((item) => [
  item.id,
  `${item.source}：${item.supports}`,
  item.url_or_path,
]);
const sourceEndRow = 15 + sourceRows.length;
qcSheet.getRange(`A16:C${sourceEndRow}`).values = sourceRows;
qcSheet.getRange(`A16:C${sourceEndRow}`).format = {
  wrapText: true,
  verticalAlignment: "top",
  font: { size: 9, color: palette.dark },
};
qcSheet.getRange(`A16:C${sourceEndRow}`).format.rowHeight = 48;
qcSheet.tables.add(`A15:C${sourceEndRow}`, true, "EvidenceSourcesBest16").style = "TableStyleMedium2";
qcSheet.getRange(`A${sourceEndRow + 2}:H${sourceEndRow + 2}`).merge();
qcSheet.getRange(`A${sourceEndRow + 2}:H${sourceEndRow + 2}`).values = [[
  "进入wet lab前：对实际HeLa亚系做靶区PCR/Sanger或amplicon NGS，确认目标等位基因、杂合性和拷贝数；另做spacer层面的off-target评估。"
]];
qcSheet.getRange(`A${sourceEndRow + 2}:H${sourceEndRow + 2}`).format = {
  fill: palette.amber,
  font: { bold: true, color: palette.amberText },
  wrapText: true,
  verticalAlignment: "center",
};
qcSheet.getRange(`A${sourceEndRow + 2}:H${sourceEndRow + 2}`).format.rowHeight = 36;
qcSheet.freezePanes.freezeRows(4);
setColumnWidths(qcSheet, { A: 18, B: 66, C: 72, D: 20, E: 70, F: 12, G: 12, H: 12 });

// -------------------------- 实验记录模板 --------------------------
manifest.showGridLines = false;
titleBand(manifest, "A1:I1", "wet-lab实验记录模板：16条pegRNA × 3重复 + 1个NTC × 3重复");
noteBand(
  manifest,
  "A2:I2",
  "共51个实验单元。候选文件未提供NTC序列；请使用实验室已验证、与当前backbone兼容的non-targeting pegRNA。若资源允许，可另加mock/no-editor对照。"
);
const manifestHeaders = ["样本ID", "面板ID", "基因座", "目标编辑", "效率档", "重复", "组别", "状态", "记录/排除原因"];
manifest.getRange("A4:I4").values = [manifestHeaders];
headerStyle(manifest.getRange("A4:I4"));
const manifestRows = [];
for (const row of selected) {
  for (let rep = 1; rep <= 3; rep += 1) {
    manifestRows.push([
      `${row.panel_id}_R${rep}`,
      row.panel_id,
      row.locus,
      row.genomic_edit,
      row.tier,
      rep,
      "pegRNA",
      "待转染",
      "",
    ]);
  }
}
for (let rep = 1; rep <= 3; rep += 1) {
  manifestRows.push([
    `NTC_R${rep}`,
    "NTC",
    "CONTROL",
    "—",
    "对照",
    rep,
    "non-targeting",
    "待转染",
    "使用实验室已验证的NTC序列",
  ]);
}
manifest.getRange("A5:I55").values = manifestRows;
manifest.getRange("A5:I55").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
manifest.getRange("A5:H55").format.horizontalAlignment = "center";
manifest.getRange("I5:I55").format = { wrapText: true, verticalAlignment: "center" };
manifest.getRange("F5:F55").format.numberFormat = "0";
manifest.tables.add("A4:I55", true, "WetLabManifestBest16").style = "TableStyleMedium2";
manifest.getRange("H5:H55").dataValidation = {
  rule: { type: "list", values: ["待转染", "进行中", "已收样", "已测序", "排除"] },
};
manifest.getRange("H5:H55").conditionalFormats.add("containsText", {
  text: "排除",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});
manifest.getRange("H5:H55").conditionalFormats.add("containsText", {
  text: "已测序",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
manifest.freezePanes.freezeRows(4);
manifest.freezePanes.freezeColumns(2);
setColumnWidths(manifest, { A: 18, B: 12, C: 12, D: 10, E: 10, F: 8, G: 16, H: 12, I: 42 });

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

const summaryInspect = await workbook.inspect({
  kind: "table",
  range: "最终16条!A1:S24",
  include: "values,formulas",
  tableMaxRows: 26,
  tableMaxCols: 19,
  maxChars: 15000,
});
console.log("SUMMARY_INSPECT\n" + summaryInspect.ndjson);

const poolInspect = await workbook.inspect({
  kind: "table",
  range: "候选池决策!A5:O12",
  include: "values,formulas",
  tableMaxRows: 10,
  tableMaxCols: 15,
  maxChars: 9000,
});
console.log("POOL_INSPECT\n" + poolInspect.ndjson);

const seqInspect = await workbook.inspect({
  kind: "table",
  range: "克隆与全长序列!A4:O7",
  include: "values,formulas",
  tableMaxRows: 5,
  tableMaxCols: 15,
  maxChars: 8000,
});
console.log("SEQUENCE_INSPECT\n" + seqInspect.ndjson);

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log("FORMULA_ERRORS\n" + formulaErrors.ndjson);

for (const [sheetName, range] of [
  ["最终16条", "A1:AC24"],
  ["克隆与全长序列", "A1:O20"],
  ["靶区与设计参数", "A1:R20"],
  ["候选池决策", "A1:O29"],
  ["QC与来源", `A1:H${sourceEndRow + 2}`],
  ["实验记录模板", "A1:I55"],
]) {
  const preview = await workbook.render({ sheetName, range, scale: 1, format: "png" });
  await fs.writeFile(path.join(previewDir, `${sheetName}.png`), new Uint8Array(await preview.arrayBuffer()));
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(`OUTPUT=${outputPath}`);
