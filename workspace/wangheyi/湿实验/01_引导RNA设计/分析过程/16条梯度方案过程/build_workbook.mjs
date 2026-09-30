import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectDir = "/Users/kmaycial/Downloads/agent/TFM Project";
const payloadPath = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_tfm_gradient16.json");
const auditPath = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/combined_pegrna_candidate_audit.json");
const outputDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/最终16条梯度方案_20260823");
const outputPath = path.join(outputDir, "TFM_HeLa_PE2_final_pegRNA_gradient16.xlsx");
const previewDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/16条梯度方案过程/预览图");

const payload = JSON.parse(await fs.readFile(payloadPath, "utf8"));
const audit = JSON.parse(await fs.readFile(auditPath, "utf8"));

const levelCode = { "高": "H", "中高": "MH", "中低": "ML", "低": "L" };
const levelRank = { "高": 1, "中高": 2, "中低": 3, "低": 4 };
const selected = payload.selected_records.map((row) => ({
  ...row,
  panel_id: `${row.locus}-${levelCode[row.gradient_level]}`,
  predicted_tier_rank: levelRank[row.gradient_level],
}));
const locusSummaries = payload.locus_summaries;
const auditByLocus = new Map(audit.summaries.map((row) => [row.locus, row]));

const workbook = Workbook.create();
const finalSheet = workbook.worksheets.add("最终16条");
const sequenceSheet = workbook.worksheets.add("克隆与全长序列");
const qcSheet = workbook.worksheets.add("靶区与QC");
const compareSheet = workbook.worksheets.add("位点筛选比较");
const analysisSheet = workbook.worksheets.add("TFM验证方案");
const manifestSheet = workbook.worksheets.add("实验记录模板");
const sourceSheet = workbook.worksheets.add("来源与边界");

const palette = {
  navy: "#17324D",
  blue: "#2F75B5",
  teal: "#1F7A8C",
  green: "#D9EAD3",
  greenText: "#27632A",
  amber: "#FFF2CC",
  amberText: "#8A5A00",
  red: "#F4CCCC",
  redText: "#9C0006",
  lightBlue: "#DCEAF7",
  lightTeal: "#DDEFF0",
  lightGray: "#F4F6F8",
  gray: "#E7E6E6",
  dark: "#243444",
  white: "#FFFFFF",
};

function titleBand(sheet, range, text) {
  const target = sheet.getRange(range);
  target.merge();
  target.values = [[text]];
  target.format = {
    fill: palette.navy,
    font: { bold: true, color: palette.white, size: 16 },
    horizontalAlignment: "left",
    verticalAlignment: "center",
  };
  target.format.rowHeight = 34;
}

function noteBand(sheet, range, text, color = palette.lightBlue) {
  const target = sheet.getRange(range);
  target.merge();
  target.values = [[text]];
  target.format = {
    fill: color,
    font: { color: palette.dark, italic: true, size: 10 },
    wrapText: true,
    verticalAlignment: "center",
  };
  target.format.rowHeight = 42;
}

function sectionBand(sheet, range, text) {
  const target = sheet.getRange(range);
  target.merge();
  target.values = [[text]];
  target.format = {
    fill: palette.lightTeal,
    font: { bold: true, color: palette.navy, size: 11 },
    verticalAlignment: "center",
  };
  target.format.rowHeight = 24;
}

function headerStyle(range) {
  range.format = {
    fill: palette.blue,
    font: { bold: true, color: palette.white, size: 10 },
    wrapText: true,
    horizontalAlignment: "center",
    verticalAlignment: "center",
    borders: { preset: "outside", style: "thin", color: "#8FA9C1" },
  };
  range.format.rowHeight = 36;
}

function setColumnWidths(sheet, widths) {
  for (const [col, width] of Object.entries(widths)) {
    sheet.getRange(`${col}:${col}`).format.columnWidth = width;
  }
}

function boolZh(value) {
  return value ? "是" : "否";
}

function editLabel(row) {
  return `${row.original_allele}>${row.edited_allele}（生成器定向）`;
}

function scoresText(values) {
  return values.map((value) => Number(value).toFixed(3)).join(" / ");
}

function ranksText(values) {
  return values.join(" / ");
}

// ----------------------------- 最终16条 -----------------------------
finalSheet.showGridLines = false;
titleBand(finalSheet, "A1:R1", "TFM wet-lab 验证：最终16条 pegRNA");
noteBand(
  finalSheet,
  "A2:R2",
  "结论：选择 FANCF、DNMT1、HEK3、EMX1；每个位点固定一个 spacer，仅改变 PBS/RTT。四档相对分数约为 1.00 / 0.67–0.77 / 0.24–0.33 / 0.12，高低跨度 8.31–8.57 倍。predicted_efficiency 是模型排序分数，不是实际编辑百分比。"
);
finalSheet.getRange("A4:H4").values = [[
  "位点数", null, "pegRNA数", null, "最小相邻倍数", null, "最小高低倍数", null,
]];
finalSheet.getRange("B4").formulas = [["=COUNTA($A$10:$A$25)/4"]];
finalSheet.getRange("D4").formulas = [["=COUNTA($A$10:$A$25)"]];
finalSheet.getRange("F4").formulas = [["=MIN('位点筛选比较'!$J$6:$J$9)"]];
finalSheet.getRange("H4").formulas = [["=MIN('位点筛选比较'!$K$6:$K$9)"]];
finalSheet.getRange("A4:H4").format = {
  fill: palette.lightTeal,
  font: { bold: true, color: palette.dark },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9EB7B9" },
};
finalSheet.getRange("A4:H4").format.rowHeight = 28;
finalSheet.getRange("B4:D4").format.numberFormat = "0";
finalSheet.getRange("F4:H4").format.numberFormat = "0.00x";
sectionBand(finalSheet, "A7:R7", "最终入选候选（原始 rank 保持生成器全候选排名）");
const finalHeaders = [
  "面板ID", "位点", "效率档", "原始rank", "预测分数", "相对高档", "至下一档倍数",
  "spacer（5′→3′）", "PBS nt", "RTT nt", "PBS GC", "extension GC", "PAM变化",
  "PAM破坏", "HeLa模型距离", "文献spacer", "序列QC", "选择理由",
];
finalSheet.getRange("A9:R9").values = [finalHeaders];
headerStyle(finalSheet.getRange("A9:R9"));
const finalRows = selected.map((row) => [
  row.panel_id,
  row.locus,
  row.gradient_level,
  row.rank,
  row.predicted_efficiency,
  row.relative_to_high,
  null,
  row.spacer,
  row.pbs_length,
  row.rtt_length,
  row.pbs_gc,
  row.extension_gc,
  `${row.pam_before}→${row.pam_after}`,
  boolZh(row.pam_disrupted),
  row.nearest_hela_squared_distance,
  boolZh(row.published_spacer),
  row.soft_clean ? "PASS" : "FAIL",
  row.selection_reason,
]);
finalSheet.getRange("A10:R25").values = finalRows;
for (let index = 0; index < selected.length; index += 1) {
  const row = 10 + index;
  if (index % 4 !== 3) {
    finalSheet.getRange(`G${row}`).formulas = [[`=IF(B${row}=B${row + 1},E${row}/E${row + 1},"")`]];
  }
}
finalSheet.getRange("A10:R25").format = {
  font: { size: 9, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
finalSheet.getRange("A10:G25").format.horizontalAlignment = "center";
finalSheet.getRange("H10:H25").format = { font: { name: "Aptos Mono", size: 9, color: palette.dark }, verticalAlignment: "top" };
finalSheet.getRange("I10:Q25").format.horizontalAlignment = "center";
finalSheet.getRange("R10:R25").format.horizontalAlignment = "left";
finalSheet.getRange("D10:D25").format.numberFormat = "0";
finalSheet.getRange("E10:E25").format.numberFormat = "0.000";
finalSheet.getRange("F10:F25").format.numberFormat = "0%";
finalSheet.getRange("G10:G25").format.numberFormat = "0.00x";
finalSheet.getRange("I10:J25").format.numberFormat = "0";
finalSheet.getRange("K10:L25").format.numberFormat = "0%";
finalSheet.getRange("O10:O25").format.numberFormat = "0.0";
finalSheet.getRange("A10:R25").format.rowHeight = 58;
finalSheet.tables.add("A9:R25", true, "FinalGradient16").style = "TableStyleMedium2";
finalSheet.getRange("E10:E25").conditionalFormats.add("dataBar", { color: palette.teal, gradient: true });
finalSheet.getRange("C10:C25").conditionalFormats.add("containsText", {
  text: "高",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
finalSheet.getRange("C10:C25").conditionalFormats.add("containsText", {
  text: "低",
  format: { fill: palette.amber, font: { color: palette.amberText, bold: true } },
});
finalSheet.getRange("Q10:Q25").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
finalSheet.freezePanes.freezeRows(9);
finalSheet.freezePanes.freezeColumns(2);
setColumnWidths(finalSheet, {
  A: 14, B: 10, C: 9, D: 11, E: 11, F: 11, G: 13, H: 25, I: 8, J: 8,
  K: 10, L: 12, M: 11, N: 10, O: 13, P: 11, Q: 10, R: 46,
  T: 10, U: 11, V: 11, W: 11, X: 11,
});

finalSheet.getRange("T4:X4").values = [["效率档", "FANCF", "DNMT1", "HEK3", "EMX1"]];
finalSheet.getRange("T5:T8").values = [["高"], ["中高"], ["中低"], ["低"]];
const locusStarts = { FANCF: 10, DNMT1: 14, HEK3: 18, EMX1: 22 };
const helperFormulas = [];
for (let levelIndex = 0; levelIndex < 4; levelIndex += 1) {
  helperFormulas.push([
    `=$E$${locusStarts.FANCF + levelIndex}`,
    `=$E$${locusStarts.DNMT1 + levelIndex}`,
    `=$E$${locusStarts.HEK3 + levelIndex}`,
    `=$E$${locusStarts.EMX1 + levelIndex}`,
  ]);
}
finalSheet.getRange("U5:X8").formulas = helperFormulas;
finalSheet.getRange("T4:X8").format = {
  fill: palette.lightGray,
  font: { size: 9, color: palette.dark },
  horizontalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#C9D2D9" },
};
finalSheet.getRange("U5:X8").format.numberFormat = "0.000";
const gradientChart = finalSheet.charts.add("line", finalSheet.getRange("T4:X8"));
gradientChart.title = "四个位点的 TFM 预测梯度";
gradientChart.titleTextStyle.fontSize = 12;
gradientChart.hasLegend = true;
gradientChart.xAxis = { axisType: "textAxis", textStyle: { fontSize: 10 } };
gradientChart.yAxis = { numberFormatCode: "0.0", min: 0, max: 0.8 };
gradientChart.setPosition("T10", "AB25");

// -------------------------- 克隆与全长序列 --------------------------
sequenceSheet.showGridLines = false;
titleBand(sequenceSheet, "A1:R1", "克隆与全长序列（全部为 5′→3′）");
noteBand(
  sequenceSheet,
  "A2:R2",
  "这些 overhang 来自当前生成器假定的 pU6-pegRNA-GG / BsaI 构建体系；更换 backbone 时须重新核对。extension = RTT + PBS；完整 pegRNA = spacer_u6 + scaffold + extension。"
);
const sequenceHeaders = [
  "面板ID", "位点", "档位", "原始rank", "design_id", "spacer", "U6 spacer", "PBS", "RTT",
  "extension", "scaffold", "完整pegRNA", "spacer oligo F", "spacer oligo R",
  "extension oligo F", "extension oligo R", "PCR GG oligo 1", "PCR GG oligo 2",
];
sequenceSheet.getRange("A4:R4").values = [sequenceHeaders];
headerStyle(sequenceSheet.getRange("A4:R4"));
const sequenceRows = selected.map((row) => [
  row.panel_id, row.locus, row.gradient_level, row.rank, row.design_id, row.spacer, row.spacer_u6,
  row.pbs, row.rtt, row.extension, row.scaffold, row.pegrna, row.spacer_oligo_forward,
  row.spacer_oligo_reverse, row.extension_oligo_forward, row.extension_oligo_reverse,
  row.pcr_gg_oligo1, row.pcr_gg_oligo2,
]);
sequenceSheet.getRange("A5:R20").values = sequenceRows;
sequenceSheet.getRange("A5:R20").format = {
  font: { name: "Aptos Mono", size: 8, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
sequenceSheet.getRange("A5:D20").format = { font: { name: "Aptos", size: 9, color: palette.dark }, verticalAlignment: "top" };
sequenceSheet.getRange("A5:D20").format.horizontalAlignment = "center";
sequenceSheet.getRange("D5:D20").format.numberFormat = "0";
sequenceSheet.getRange("A5:R20").format.rowHeight = 94;
sequenceSheet.tables.add("A4:R20", true, "CloningSequencesTFM16").style = "TableStyleMedium2";
sequenceSheet.freezePanes.freezeRows(4);
sequenceSheet.freezePanes.freezeColumns(2);
setColumnWidths(sequenceSheet, {
  A: 14, B: 10, C: 9, D: 11, E: 29, F: 24, G: 24, H: 18, I: 34, J: 46,
  K: 50, L: 62, M: 44, N: 44, O: 52, P: 52, Q: 58, R: 62,
});

// ----------------------------- 靶区与QC -----------------------------
qcSheet.showGridLines = false;
titleBand(qcSheet, "A1:Q1", "靶区上下文与逐条QC");
noteBand(
  qcSheet,
  "A2:Q2",
  "所有16条均满足：序列组件和四条寡核苷酸拼接一致；原始/编辑定向序列及wide target均仅相差1个碱基；outside_validated_range=False；rt_overhang_matches=1。进入wet lab前仍需对实际 HeLa 亚系做靶区分型。"
);
sectionBand(qcSheet, "A4:M4", "1. 每个位点固定的靶区与 spacer");
const contextHeaders = [
  "位点", "来源轮次", "source_task_row", "靶链", "目标编辑", "edit位置", "nick→edit",
  "spacer", "spacer GC", "PAM前", "PAM后", "PAM破坏", "文献spacer",
];
qcSheet.getRange("A5:M5").values = [contextHeaders];
headerStyle(qcSheet.getRange("A5:M5"));
const contextRows = locusSummaries.map((summary) => {
  const row = selected.find((item) => item.locus === summary.locus);
  return [
    row.locus, row.round, row.source_task_row, row.target_strand, editLabel(row), row.edit_position,
    row.nick_to_edit_distance, row.spacer, row.spacer_gc, row.pam_before, row.pam_after,
    boolZh(row.pam_disrupted), boolZh(row.published_spacer),
  ];
});
qcSheet.getRange("A6:M9").values = contextRows;
qcSheet.getRange("A6:M9").format = {
  font: { name: "Aptos Mono", size: 8, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
qcSheet.getRange("A6:G9").format = { font: { name: "Aptos", size: 9, color: palette.dark }, verticalAlignment: "top" };
qcSheet.getRange("A6:G9").format.horizontalAlignment = "center";
qcSheet.getRange("I6:I9").format.numberFormat = "0%";
qcSheet.getRange("A6:M9").format.rowHeight = 42;
qcSheet.tables.add("A5:M9", true, "LocusContextsTFM").style = "TableStyleMedium2";

sectionBand(qcSheet, "A12:Q12", "2. 16条候选的风险门槛复核");
const qcHeaders = [
  "面板ID", "位点", "原始rank", "硬筛", "soft-clean", "U6首位改G", "spacer含GGGG",
  "spacer含TTTT", "extension含TTTT", "内部BsaI", "extension首位C", "最长同聚物",
  "PBS nt", "RTT nt", "范围外", "overhang匹配", "结论",
];
qcSheet.getRange("A13:Q13").values = [qcHeaders];
headerStyle(qcSheet.getRange("A13:Q13"));
const qcRows = selected.map((row) => [
  row.panel_id, row.locus, row.rank, boolZh(row.hard_pass), boolZh(row.soft_clean),
  boolZh(row.u6_5p_g_adjusted), boolZh(row.poly_g4_spacer), boolZh(row.poly_t4_spacer),
  boolZh(row.poly_t4_extension), boolZh(row.internal_bsai), boolZh(row.extension_starts_c),
  row.max_homopolymer_insert, row.pbs_length, row.rtt_length, boolZh(row.outside_validated_range),
  row.rt_overhang_matches, row.soft_clean ? "PASS" : "FAIL",
]);
qcSheet.getRange("A14:Q29").values = qcRows;
qcSheet.getRange("A14:Q29").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
qcSheet.getRange("A14:Q29").format.horizontalAlignment = "center";
qcSheet.getRange("C14:C29").format.numberFormat = "0";
qcSheet.getRange("L14:P29").format.numberFormat = "0";
qcSheet.tables.add("A13:Q29", true, "SequenceQCTFM16").style = "TableStyleMedium2";
qcSheet.getRange("Q14:Q29").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
sectionBand(qcSheet, "A32:Q32", "3. 原始与编辑后上下文序列（生成器输出）");
for (let index = 0; index < locusSummaries.length; index += 1) {
  const summary = locusSummaries[index];
  const row = selected.find((item) => item.locus === summary.locus);
  const start = 34 + index * 5;
  qcSheet.getRange(`A${start}:Q${start}`).merge();
  qcSheet.getRange(`A${start}:Q${start}`).values = [[`${row.locus}｜${editLabel(row)}｜${row.spacer}`]];
  qcSheet.getRange(`A${start}:Q${start}`).format = {
    fill: palette.lightGray,
    font: { bold: true, color: palette.dark },
    verticalAlignment: "center",
  };
  for (const [offset, label, value] of [
    [1, "original_sequence_oriented", row.original_sequence_oriented],
    [2, "edited_sequence_oriented", row.edited_sequence_oriented],
    [3, "wide_initial_target", row.wide_initial_target],
    [4, "wide_mutated_target", row.wide_mutated_target],
  ]) {
    const targetRow = start + offset;
    qcSheet.getRange(`A${targetRow}`).values = [[label]];
    qcSheet.getRange(`A${targetRow}`).format = {
      fill: palette.lightTeal,
      font: { bold: true, color: palette.navy, size: 9 },
      wrapText: true,
      verticalAlignment: "center",
    };
    qcSheet.getRange(`B${targetRow}:Q${targetRow}`).merge();
    qcSheet.getRange(`B${targetRow}:Q${targetRow}`).values = [[value]];
    qcSheet.getRange(`B${targetRow}:Q${targetRow}`).format = {
      font: { name: "Aptos Mono", size: 8, color: palette.dark },
      wrapText: true,
      verticalAlignment: "center",
    };
    qcSheet.getRange(`A${targetRow}:Q${targetRow}`).format.rowHeight = 38;
  }
}
qcSheet.freezePanes.freezeRows(13);
qcSheet.freezePanes.freezeColumns(2);
setColumnWidths(qcSheet, {
  A: 14, B: 10, C: 11, D: 10, E: 11, F: 12, G: 13, H: 13, I: 15, J: 11,
  K: 14, L: 12, M: 8, N: 8, O: 9, P: 12, Q: 10,
});

// -------------------------- 位点筛选比较 --------------------------
compareSheet.showGridLines = false;
titleBand(compareSheet, "A1:O1", "六个位点比较与最终四个位点决策");
noteBand(
  compareSheet,
  "A2:O2",
  "HEK3 替代 VEGFA。选择标准依次为：正常可构建 → 同一 spacer 内四档梯度清楚且不过度接近零分 → 高档无明显序列缺陷 → HeLa/文献 benchmark 依据 → 尽量降低功能性与 spacer 差异的混杂。"
);
sectionBand(compareSheet, "A4:O4", "1. 最终入选四个位点");
const chosenHeaders = [
  "位点", "候选总数", "硬筛合格", "合格spacer", "高", "中高", "中低", "低",
  "原始rank（高→低）", "最小相邻倍数", "高低倍数", "PAM破坏", "固定spacer",
  "文献/HeLa依据", "选择理由",
];
compareSheet.getRange("A5:O5").values = [chosenHeaders];
headerStyle(compareSheet.getRange("A5:O5"));
const chosenRows = locusSummaries.map((summary) => {
  const audited = auditByLocus.get(summary.locus);
  return [
    summary.locus,
    audited.n_total,
    audited.n_hard_pass,
    audited.n_clean_spacers,
    summary.predicted_scores[0],
    summary.predicted_scores[1],
    summary.predicted_scores[2],
    summary.predicted_scores[3],
    ranksText(summary.original_ranks),
    null,
    null,
    boolZh(summary.pam_disrupted),
    summary.spacer,
    summary.literature_status,
    summary.locus_reason,
  ];
});
compareSheet.getRange("A6:O9").values = chosenRows;
for (let row = 6; row <= 9; row += 1) {
  compareSheet.getRange(`J${row}`).formulas = [[`=MIN(E${row}/F${row},F${row}/G${row},G${row}/H${row})`]];
  compareSheet.getRange(`K${row}`).formulas = [[`=E${row}/H${row}`]];
}
compareSheet.getRange("A6:O9").format = { font: { size: 9, color: palette.dark }, wrapText: true, verticalAlignment: "top" };
compareSheet.getRange("A6:M9").format.horizontalAlignment = "center";
compareSheet.getRange("N6:O9").format.horizontalAlignment = "left";
compareSheet.getRange("B6:D9").format.numberFormat = "#,##0";
compareSheet.getRange("E6:H9").format.numberFormat = "0.000";
compareSheet.getRange("J6:K9").format.numberFormat = "0.00x";
compareSheet.getRange("A6:O9").format.rowHeight = 72;
compareSheet.tables.add("A5:O9", true, "ChosenLociTFM").style = "TableStyleMedium2";

sectionBand(compareSheet, "A12:O12", "2. 未入选位点及原因");
compareSheet.getRange("A13:D13").values = [["位点", "最佳同-spacer原始rank", "对应分数", "决策"]];
headerStyle(compareSheet.getRange("A13:D13"));
const alternativeRows = payload.alternative_loci.map((row) => [
  row.locus,
  row.best_same_spacer_ranks.length ? ranksText(row.best_same_spacer_ranks) : "—",
  row.scores.length ? scoresText(row.scores) : "—",
  row.decision,
]);
compareSheet.getRange("A14:D16").values = alternativeRows;
compareSheet.getRange("A14:D16").format = { font: { size: 9, color: palette.dark }, wrapText: true, verticalAlignment: "center" };
compareSheet.getRange("A14:D16").format.horizontalAlignment = "center";
compareSheet.tables.add("A13:D16", true, "AlternativeLociTFM").style = "TableStyleMedium2";
compareSheet.getRange("E13:O13").merge();
compareSheet.getRange("E13:O13").values = [["原因"]];
headerStyle(compareSheet.getRange("E13:O13"));
for (let index = 0; index < payload.alternative_loci.length; index += 1) {
  const row = 14 + index;
  compareSheet.getRange(`E${row}:O${row}`).merge();
  compareSheet.getRange(`E${row}:O${row}`).values = [[payload.alternative_loci[index].reason]];
  compareSheet.getRange(`E${row}:O${row}`).format = {
    wrapText: true,
    verticalAlignment: "center",
    font: { size: 9, color: palette.dark },
    fill: index % 2 === 0 ? "#B9E0F2" : palette.white,
    borders: { preset: "outside", style: "thin", color: "#5AC8FA" },
  };
  compareSheet.getRange(`A${row}:O${row}`).format.rowHeight = 46;
}
compareSheet.getRange("D14:D16").conditionalFormats.add("containsText", {
  text: "排除",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});
compareSheet.getRange("D14:D16").conditionalFormats.add("containsText", {
  text: "未入选",
  format: { fill: palette.amber, font: { color: palette.amberText, bold: true } },
});

sectionBand(compareSheet, "A19:H19", "3. 两轮候选池硬筛概览");
compareSheet.getRange("A20:H20").values = [[
  "轮次", "位点", "候选数", "spacer数", "硬筛合格", "合格率", "合格spacer", "最高合格分",
]];
headerStyle(compareSheet.getRange("A20:H20"));
const auditOrder = ["FANCF", "DNMT1", "VEGFA", "HEK3", "EMX1", "HEK4", "RUNX1"];
const auditRows = auditOrder.map((locus) => {
  const row = auditByLocus.get(locus);
  return [
    row.round, row.locus, row.n_total, row.n_spacers, row.n_hard_pass, null,
    row.n_clean_spacers, row.score_quantiles_clean?.["1"] ?? null,
  ];
});
compareSheet.getRange("A21:H27").values = auditRows;
for (let row = 21; row <= 27; row += 1) {
  compareSheet.getRange(`F${row}`).formulas = [[`=IFERROR(E${row}/C${row},0)`]];
}
compareSheet.getRange("A21:H27").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
compareSheet.getRange("A21:H27").format.horizontalAlignment = "center";
compareSheet.getRange("C21:E27").format.numberFormat = "#,##0";
compareSheet.getRange("F21:F27").format.numberFormat = "0.0%";
compareSheet.getRange("G21:G27").format.numberFormat = "0";
compareSheet.getRange("H21:H27").format.numberFormat = "0.000";
compareSheet.tables.add("A20:H27", true, "CandidateAuditTFM").style = "TableStyleMedium2";
compareSheet.freezePanes.freezeRows(5);
compareSheet.freezePanes.freezeColumns(1);
setColumnWidths(compareSheet, {
  A: 11, B: 13, C: 12, D: 12, E: 11, F: 11, G: 11, H: 11, I: 24, J: 13,
  K: 12, L: 11, M: 25, N: 45, O: 58,
});

// ----------------------------- TFM验证方案 -----------------------------
analysisSheet.showGridLines = false;
titleBand(analysisSheet, "A1:N1", "TFM 排序验证：预设分析方案与结果汇总模板");
noteBand(
  analysisSheet,
  "A2:N2",
  "主要分析单位是每条 pegRNA 的 3 次独立转染均值，不把同一构建的3个重复当成3个独立候选。比较须在位点内进行；不同位点的绝对编辑率不能直接合并排序。"
);
sectionBand(analysisSheet, "A4:N4", "1. 验证逻辑与预先定义的判定");
const planRows = [
  ["核心问题", "同一位点内，TFM 分数更高的 pegRNA 是否获得更高的 intended-edit fraction？"],
  ["控制混杂", "每个位点固定同一 spacer，仅改变 PBS/RTT；统一编辑器、backbone、剂量、转染批次结构和测序流程。"],
  ["主要终点", "每条 pegRNA 的 intended-edit reads / valid reads；先对3次独立转染取均值。"],
  ["主要统计量", "每个位点4条的 Spearman/Kendall 排序；总体采用位点分层的精确置换（每个位点4!种，共24^4种映射）。"],
  ["强支持", "4个位点均为正向排序；至少3个位点接近完整单调；高档均高于低档；分层精确置换 p<0.05。"],
  ["部分支持", "总体趋势为正，但存在1–2个相邻档位反转；需结合重复方差和编辑率地板判断。"],
  ["不支持", "多个位点高低方向相反、平均秩相关接近0，且差异无法由重复噪声或测序地板解释。"],
  ["解释边界", "此面板对“同-spacer下 PBS/RTT 设计排序”证据最强；仅4个位点，不能单独证明跨位点、跨spacer或跨细胞系泛化。"],
];
analysisSheet.getRange("A5:A12").values = planRows.map((row) => [row[0]]);
analysisSheet.getRange("A5:A12").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark }, verticalAlignment: "center" };
for (let index = 0; index < planRows.length; index += 1) {
  const row = 5 + index;
  analysisSheet.getRange(`B${row}:H${row}`).merge();
  analysisSheet.getRange(`B${row}:H${row}`).values = [[planRows[index][1]]];
  analysisSheet.getRange(`B${row}:H${row}`).format = { wrapText: true, verticalAlignment: "center", font: { size: 9, color: palette.dark } };
  analysisSheet.getRange(`A${row}:H${row}`).format.rowHeight = 34;
}
const kpiLabels = [
  "完整4位点单调排序的随机概率", "排列总数", "相邻有序比较数", "最小预测相邻倍数",
];
for (let index = 0; index < kpiLabels.length; index += 1) {
  const row = 5 + index;
  analysisSheet.getRange(`J${row}:L${row}`).merge();
  analysisSheet.getRange(`J${row}:L${row}`).values = [[kpiLabels[index]]];
}
analysisSheet.getRange("M7").values = [[12]];
analysisSheet.getRange("M5").formulas = [["=(1/24)^4"]];
analysisSheet.getRange("M6").formulas = [["=24^4"]];
analysisSheet.getRange("M8").formulas = [["=MIN('位点筛选比较'!$J$6:$J$9)"]];
analysisSheet.getRange("J5:L8").format = { fill: palette.lightTeal, font: { bold: true, color: palette.dark }, verticalAlignment: "center" };
analysisSheet.getRange("J5:M8").format.borders = { preset: "outside", style: "thin", color: "#9EB7B9" };
analysisSheet.getRange("M5").format.numberFormat = "0.000000%";
analysisSheet.getRange("M6:M7").format.numberFormat = "#,##0";
analysisSheet.getRange("M8").format.numberFormat = "0.00x";
analysisSheet.getRange("J5:M8").format.rowHeight = 30;
analysisSheet.getRange("J10:N12").merge();
analysisSheet.getRange("J10:N12").values = [[
  "若4个位点都呈现完整高→中高→中低→低顺序，在“每个位点四条随机排序且相互独立、无并列”的简化零假设下，概率为 (1/24)^4≈3.0×10⁻6。该结果可强力支持本面板内排序；外部泛化仍需要更多独立位点。"
]];
analysisSheet.getRange("J10:N12").format = {
  fill: palette.amber,
  font: { bold: true, color: palette.amberText },
  wrapText: true,
  verticalAlignment: "center",
};

sectionBand(analysisSheet, "A15:H15", "2. 自动汇总（在“实验记录模板”填入0–1的小数后更新）");
analysisSheet.getRange("A16:H16").values = [[
  "面板ID", "位点", "预测档位rank", "预测分数", "平均编辑率", "SD", "实测rank", "档位完全一致",
]];
headerStyle(analysisSheet.getRange("A16:H16"));
const resultRows = selected.map((row) => [
  row.panel_id, row.locus, row.predicted_tier_rank, row.predicted_efficiency, null, null, null, null,
]);
analysisSheet.getRange("A17:H32").values = resultRows;
for (let index = 0; index < selected.length; index += 1) {
  const row = 17 + index;
  const manifestStart = 5 + index * 3;
  const manifestEnd = manifestStart + 2;
  const blockStart = 17 + Math.floor(index / 4) * 4;
  const blockEnd = blockStart + 3;
  analysisSheet.getRange(`E${row}`).formulas = [[
    `=IF(COUNT('实验记录模板'!$J$${manifestStart}:$J$${manifestEnd})=0,"",AVERAGE('实验记录模板'!$J$${manifestStart}:$J$${manifestEnd}))`,
  ]];
  analysisSheet.getRange(`F${row}`).formulas = [[
    `=IF(COUNT('实验记录模板'!$J$${manifestStart}:$J$${manifestEnd})<2,"",STDEV.S('实验记录模板'!$J$${manifestStart}:$J$${manifestEnd}))`,
  ]];
  analysisSheet.getRange(`G${row}`).formulas = [[
    `=IF(E${row}="","",RANK.EQ(E${row},$E$${blockStart}:$E$${blockEnd},0))`,
  ]];
  analysisSheet.getRange(`H${row}`).formulas = [[`=IF(G${row}="","",IF(G${row}=C${row},"是","否"))`]];
}
analysisSheet.getRange("A17:H32").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
analysisSheet.getRange("A17:H32").format.horizontalAlignment = "center";
analysisSheet.getRange("C17:C32").format.numberFormat = "0";
analysisSheet.getRange("D17:D32").format.numberFormat = "0.000";
analysisSheet.getRange("E17:F32").format.numberFormat = "0.00%";
analysisSheet.getRange("G17:G32").format.numberFormat = "0";
analysisSheet.tables.add("A16:H32", true, "TFMResultSummary").style = "TableStyleMedium2";
analysisSheet.getRange("H17:H32").conditionalFormats.add("containsText", {
  text: "是",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
analysisSheet.getRange("H17:H32").conditionalFormats.add("containsText", {
  text: "否",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});

analysisSheet.getRange("J16:N16").values = [["位点", "实测高/低倍数", "Spearman", "4档命中数", "初步判定"]];
headerStyle(analysisSheet.getRange("J16:N16"));
const locusMetricRows = locusSummaries.map((summary) => [summary.locus, null, null, null, null]);
analysisSheet.getRange("J17:N20").values = locusMetricRows;
for (let index = 0; index < 4; index += 1) {
  const row = 17 + index;
  const blockStart = 17 + index * 4;
  const blockEnd = blockStart + 3;
  analysisSheet.getRange(`K${row}`).formulas = [[
    `=IF(OR(E${blockStart}="",E${blockEnd}="",E${blockEnd}=0),"",E${blockStart}/E${blockEnd})`,
  ]];
  analysisSheet.getRange(`L${row}`).formulas = [[
    `=IF(COUNT(G${blockStart}:G${blockEnd})<4,"",CORREL(C${blockStart}:C${blockEnd},G${blockStart}:G${blockEnd}))`,
  ]];
  analysisSheet.getRange(`M${row}`).formulas = [[`=COUNTIF(H${blockStart}:H${blockEnd},"是")`]];
  analysisSheet.getRange(`N${row}`).formulas = [[
    `=IF(M${row}=4,"完整排序",IF(M${row}=3,"近完整",IF(M${row}="","","未达到")))`,
  ]];
}
analysisSheet.getRange("J17:N20").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
analysisSheet.getRange("J17:N20").format.horizontalAlignment = "center";
analysisSheet.getRange("K17:K20").format.numberFormat = "0.00x";
analysisSheet.getRange("L17:L20").format.numberFormat = "0.00";
analysisSheet.getRange("M17:M20").format.numberFormat = "0";
analysisSheet.tables.add("J16:N20", true, "TFMLocusMetrics").style = "TableStyleMedium2";
analysisSheet.freezePanes.freezeRows(16);
analysisSheet.freezePanes.freezeColumns(2);
setColumnWidths(analysisSheet, {
  A: 16, B: 12, C: 14, D: 12, E: 13, F: 11, G: 11, H: 15,
  J: 11, K: 15, L: 12, M: 13, N: 15,
});

// --------------------------- 实验记录模板 ---------------------------
manifestSheet.showGridLines = false;
titleBand(manifestSheet, "A1:O1", "wet-lab 记录模板：16条 × 3独立重复 + NTC × 3");
noteBand(
  manifestSheet,
  "A2:O2",
  "共51个实验单元。3次重复建议为独立转染/独立培养批次；请随机化孔位并记录批次。intended edit与indel用0–1小数录入，例如12.5%输入0.125。候选文件未提供NTC序列，请使用实验室已验证且与当前backbone兼容的non-targeting pegRNA。"
);
const manifestHeaders = [
  "样本ID", "面板ID", "位点", "效率档", "原始rank", "预测分数", "重复", "转染批次",
  "板/孔", "intended edit", "indel", "valid reads", "转染标记阳性率", "QC状态", "记录/排除原因",
];
manifestSheet.getRange("A4:O4").values = [manifestHeaders];
headerStyle(manifestSheet.getRange("A4:O4"));
const manifestRows = [];
for (const row of selected) {
  for (let rep = 1; rep <= 3; rep += 1) {
    manifestRows.push([
      `${row.panel_id}_R${rep}`, row.panel_id, row.locus, row.gradient_level, row.rank,
      row.predicted_efficiency, rep, "", "", null, null, null, null, "待实验", "",
    ]);
  }
}
for (let rep = 1; rep <= 3; rep += 1) {
  manifestRows.push([
    `NTC_R${rep}`, "NTC", "CONTROL", "对照", null, null, rep, "", "", null, null,
    null, null, "待实验", "使用实验室已验证的NTC序列",
  ]);
}
manifestSheet.getRange("A5:O55").values = manifestRows;
manifestSheet.getRange("A5:O55").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
manifestSheet.getRange("A5:I55").format.horizontalAlignment = "center";
manifestSheet.getRange("J5:N55").format.horizontalAlignment = "center";
manifestSheet.getRange("O5:O55").format = { wrapText: true, verticalAlignment: "center" };
manifestSheet.getRange("E5:E55").format.numberFormat = "0";
manifestSheet.getRange("F5:F55").format.numberFormat = "0.000";
manifestSheet.getRange("G5:G55").format.numberFormat = "0";
manifestSheet.getRange("J5:K55").format.numberFormat = "0.00%";
manifestSheet.getRange("L5:L55").format.numberFormat = "#,##0";
manifestSheet.getRange("M5:M55").format.numberFormat = "0.0%";
manifestSheet.tables.add("A4:O55", true, "WetLabManifestTFM16").style = "TableStyleMedium2";
manifestSheet.getRange("N5:N55").dataValidation = {
  rule: { type: "list", values: ["待实验", "进行中", "已测序", "排除"] },
};
manifestSheet.getRange("N5:N55").conditionalFormats.add("containsText", {
  text: "已测序",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
manifestSheet.getRange("N5:N55").conditionalFormats.add("containsText", {
  text: "排除",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});
manifestSheet.freezePanes.freezeRows(4);
manifestSheet.freezePanes.freezeColumns(2);
setColumnWidths(manifestSheet, {
  A: 18, B: 14, C: 11, D: 10, E: 11, F: 12, G: 8, H: 13, I: 11,
  J: 14, K: 11, L: 12, M: 16, N: 12, O: 45,
});

// ----------------------------- 来源与边界 -----------------------------
sourceSheet.showGridLines = false;
titleBand(sourceSheet, "A1:F1", "数据来源、质量问题与解释边界");
noteBand(
  sourceSheet,
  "A2:F2",
  "本工作簿基于两轮生成器候选重新筛选。文献用于确认位点作为prime-editing benchmark、HeLa可编辑性和常见设计风险；最终效率排序仍必须由本次wet-lab测序验证。"
);
sectionBand(sourceSheet, "A4:F4", "1. 数据质量审计");
const dqRows = [
  ["分析文件", "ranked_candidates_all.csv（第一轮） + ranked_candidates_all (2).csv（第二轮）"],
  ["重复导出", "ranked_candidates_all (1).csv 与第一轮候选身份一致，未重复计入。"],
  ["标签异常", "两轮 sequence_name 均为 task_000001、task_row 均为1；追踪键使用 source_task_row + 靶区上下文 + design_id。"],
  ["数据性质", "predicted_efficiency 是 HeLa 本地模型排序分数，不是实验编辑百分比。"],
  ["最终QC", "16/16 design_id与完整pegRNA唯一；16/16 hard-pass与soft-clean；无U6加G、TTTT、内部BsaI、GGGG spacer或extension首位C。"],
  ["长度范围", `最终 PBS ${payload.checks.pbs_length_range[0]}–${payload.checks.pbs_length_range[1]} nt；RTT ${payload.checks.rtt_length_range[0]}–${payload.checks.rtt_length_range[1]} nt。`],
];
sourceSheet.getRange("A5:B10").values = dqRows;
sourceSheet.getRange("A5:A10").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
sourceSheet.getRange("B5:B10").format = { wrapText: true, verticalAlignment: "top" };
sourceSheet.getRange("A5:B10").format.rowHeight = 38;

sectionBand(sourceSheet, "A13:F13", "2. 主要文献与文件来源");
sourceSheet.getRange("A14:C14").values = [["来源", "支持内容", "URL / 本地路径"]];
headerStyle(sourceSheet.getRange("A14:C14"));
const sourceRows = [
  ["Anzalone et al., Nature 2019", "prime editing原始方法；PBS/RTT筛选、PAM改变和多内源位点benchmark。", "https://pmc.ncbi.nlm.nih.gov/articles/PMC6907074/"],
  ["Chen et al., Cell 2021", "HeLa中PE2/PE4/PEmax与7个内源位点、22个单碱基编辑；提示MMR与细胞背景影响效率。", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/"],
  ["Kim et al., Nucleic Acids Research 2020", "FANCF、DNMT1、EMX1、HEK3等经典PE2位点/编辑与特异性评估。", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7544197/"],
  ["Chow et al., Nature Biomedical Engineering 2021", "pegFinder设计规则；RTT 5′端C与PBS/RTT候选窗口。", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7882013/"],
  ["Liu et al., Nature Biotechnology 2019", "14个实验室HeLa样本存在显著多组学/拷贝数异质性，支持本实验前本地亚系分型。", "https://www.nature.com/articles/s41587-019-0037-y"],
  ["Landry et al., G3 2013", "HeLa为非整倍体且具有亚系特异拷贝数、LOH和变异；参考基因组上下文不能替代本地细胞分型。", "https://pmc.ncbi.nlm.nih.gov/articles/PMC3740412/"],
  ["第一轮候选", "FANCF、RUNX1、DNMT1、VEGFA生成器输出。", "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv"],
  ["第二轮候选", "HEK3、EMX1、HEK4生成器输出。", "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_第2次下载.csv"],
];
sourceSheet.getRange("A15:C22").values = sourceRows;
sourceSheet.getRange("A15:C22").format = { font: { size: 9, color: palette.dark }, wrapText: true, verticalAlignment: "top" };
sourceSheet.getRange("A15:C22").format.rowHeight = 52;
sourceSheet.tables.add("A14:C22", true, "EvidenceSourcesTFM").style = "TableStyleMedium2";

sectionBand(sourceSheet, "A25:F25", "3. 进入wet lab前必须确认");
const boundaryRows = [
  ["HeLa靶区分型", "对4个位点做PCR/Sanger或amplicon NGS，确认目标等位基因、杂合性和局部变异；必要时按亚系序列重设计。"],
  ["系统一致性", "所有16条使用同一PE架构、pegRNA scaffold/backbone、剂量与交付方式。若改用epegRNA/PEmax，属于新的实验条件，需整体一致。"],
  ["脱靶与功能", "本筛选完成构建/序列QC，未替代全基因组off-target评估。EMX1、DNMT1、FANCF为功能基因，避免长期选择造成克隆组成偏倚。"],
  ["统计解释", "三重复用于估计构建内变异；模型独立样本量仍为16条/4个位点。强结果支持本面板内排序，不能直接推出所有位点泛化。"],
];
sourceSheet.getRange("A26:B29").values = boundaryRows;
sourceSheet.getRange("A26:A29").format = { fill: palette.amber, font: { bold: true, color: palette.amberText } };
sourceSheet.getRange("B26:B29").format = { wrapText: true, verticalAlignment: "top" };
sourceSheet.getRange("A26:B29").format.rowHeight = 48;
sourceSheet.freezePanes.freezeRows(4);
setColumnWidths(sourceSheet, { A: 22, B: 76, C: 86, D: 12, E: 12, F: 12 });

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

const inspectOutput = [];
for (const spec of [
  { range: "最终16条!A1:R25", rows: 27, cols: 18 },
  { range: "位点筛选比较!A5:O16", rows: 14, cols: 15 },
  { range: "TFM验证方案!A15:N20", rows: 8, cols: 14 },
  { range: "克隆与全长序列!A4:R7", rows: 5, cols: 18 },
]) {
  const result = await workbook.inspect({
    kind: "table",
    range: spec.range,
    include: "values,formulas",
    tableMaxRows: spec.rows,
    tableMaxCols: spec.cols,
    maxChars: 12000,
  });
  inspectOutput.push(`${spec.range}\n${result.ndjson}`);
}
const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
inspectOutput.push(`FORMULA_ERRORS\n${formulaErrors.ndjson}`);
await fs.writeFile(`${outputPath}.inspect.ndjson`, inspectOutput.join("\n\n"), "utf8");
console.log(inspectOutput.join("\n\n"));

for (const spec of [
  { sheetName: "最终16条", range: "A1:AB25", scale: 0.8 },
  { sheetName: "克隆与全长序列", range: "A1:R20", scale: 0.65 },
  { sheetName: "靶区与QC", range: "A1:Q53", scale: 0.75 },
  { sheetName: "位点筛选比较", range: "A1:O27", scale: 0.8 },
  { sheetName: "TFM验证方案", range: "A1:N32", scale: 0.9 },
  { sheetName: "实验记录模板", range: "A1:O55", scale: 0.8 },
  { sheetName: "来源与边界", range: "A1:F29", scale: 0.9 },
]) {
  const preview = await workbook.render({
    sheetName: spec.sheetName,
    range: spec.range,
    scale: spec.scale,
    format: "png",
  });
  await fs.writeFile(
    path.join(previewDir, `${spec.sheetName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(`OUTPUT=${outputPath}`);
