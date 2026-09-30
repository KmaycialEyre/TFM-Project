import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectDir = "/Users/kmaycial/Downloads/agent/TFM Project";
const selectedPath = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_pegrna_12.json");
const auditPath = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/pegrna_candidate_audit.json");
const outputDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/12条平衡梯度方案_20260822");
const outputPath = path.join(outputDir, "HeLa_PE2_pegRNA_wetlab_selected_12_balanced_gradient_v2.xlsx");
const previewDir = path.join(projectDir, "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/12条实验筛选过程/平衡方案预览图");

const selectedPayload = JSON.parse(await fs.readFile(selectedPath, "utf8"));
const audit = JSON.parse(await fs.readFile(auditPath, "utf8"));
const selected = selectedPayload.selection;

const workbook = Workbook.create();
const summary = workbook.worksheets.add("入选12条");
const seqs = workbook.worksheets.add("克隆与全长序列");
const qc = workbook.worksheets.add("QC审计");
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
  r.format.rowHeight = 32;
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
  r.format.rowHeight = 34;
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
  range.format.rowHeight = 32;
}

function setColumnWidths(sheet, widths) {
  for (const [col, width] of Object.entries(widths)) {
    sheet.getRange(`${col}:${col}`).format.columnWidth = width;
  }
}

function boolZh(value) {
  return value ? "是" : "否";
}

// --------------------------- 入选12条 ---------------------------
summary.showGridLines = false;
titleBand(summary, "A1:P1", "HeLa PE2 pegRNA wet-lab 入选面板（平滑梯度版，排除 RUNX1）");
noteBand(
  summary,
  "A2:P2",
  "结论：FANCF、DNMT1、VEGFA 各保留 4 条平滑梯度；组内最高/最低预测分数比分别为 2.06、1.90、1.37。分数仅用于相对排序，不等同于实际编辑百分比。"
);
summary.getRange("A4:H4").values = [[
  "来源候选", 2844, "非RUNX1硬筛合格", 792, "最终入选", 12, "实验组数（含1个NTC）", 13,
]];
summary.getRange("A4:H4").format = {
  fill: palette.lightTeal,
  font: { bold: true, color: palette.dark },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9EB7B9" },
};
summary.getRange("A4:H4").format.rowHeight = 28;
summary.getRange("A6:P6").merge();
summary.getRange("A6:P6").values = [[
  "选择原则：先通过构建/转录硬筛，再控制相邻分数变化；FANCF 优先比较 PBS/RTT，DNMT1 纳入原始第2名，VEGFA 保留四个 spacer 家族。"
]];
summary.getRange("A6:P6").format = { font: { bold: true, color: palette.teal }, wrapText: true };

const summaryHeaders = [
  "面板ID", "基因座", "目标编辑", "效率档", "原始rank", "预测分数\n(0–1)", "spacer（基因组）",
  "spacer GC", "PBS nt", "RTT nt", "PAM破坏", "文献锚定", "U6首位改G", "序列QC", "选择理由", "注意事项",
];
summary.getRange("A8:P8").values = [summaryHeaders];
headerStyle(summary.getRange("A8:P8"));
const summaryRows = selected.map((r) => [
  r.panel_id,
  r.locus,
  r.genomic_edit,
  r.tier,
  r.rank,
  r.predicted_efficiency,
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
summary.getRange("A9:P20").values = summaryRows;
summary.getRange("A9:P20").format = {
  font: { size: 9, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
summary.getRange("E9:E20").format.numberFormat = "0";
summary.getRange("F9:F20").format.numberFormat = "0.000";
summary.getRange("H9:H20").format.numberFormat = "0%";
summary.getRange("I9:J20").format.numberFormat = "0";
summary.getRange("A9:N20").format.horizontalAlignment = "center";
summary.getRange("G9:G20").format.horizontalAlignment = "left";
summary.getRange("O9:P20").format.horizontalAlignment = "left";
summary.getRange("A9:P20").format.rowHeight = 58;
summary.tables.add("A8:P20", true, "SelectedPegRNAs").style = "TableStyleMedium2";
summary.getRange("F9:F20").conditionalFormats.add("dataBar", { color: palette.teal, gradient: true });
summary.getRange("N9:N20").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
summary.getRange("M9:M20").conditionalFormats.add("containsText", {
  text: "是",
  format: { fill: palette.amber, font: { color: palette.amberText } },
});
summary.freezePanes.freezeRows(8);
summary.freezePanes.freezeColumns(2);
setColumnWidths(summary, {
  A: 12, B: 10, C: 10, D: 9, E: 9, F: 12, G: 25, H: 10,
  I: 8, J: 8, K: 10, L: 10, M: 11, N: 10, O: 42, P: 44,
});

const chart = summary.charts.add("bar", {
  chartType: "bar",
  title: "12条入选 pegRNA 的预测分数梯度",
  hasLegend: false,
});
const scoreSeries = chart.series.add("预测分数");
scoreSeries.categoryFormula = "'入选12条'!$A$9:$A$20";
scoreSeries.formula = "'入选12条'!$F$9:$F$20";
scoreSeries.fill = palette.teal;
chart.setPosition("R2", "Z20");
chart.titleTextStyle.fontSize = 12;
chart.hasLegend = false;
chart.xAxis = { axisType: "textAxis", textStyle: { fontSize: 9 } };
chart.yAxis = { numberFormatCode: "0.0", min: 0, max: 0.8 };

// ------------------------- 克隆与全长序列 -------------------------
seqs.showGridLines = false;
titleBand(seqs, "A1:O1", "克隆与全长序列（全部为 5′→3′）");
noteBand(
  seqs,
  "A2:O2",
  "请按本生成器对应的 pU6-pegRNA-GG / BsaI 克隆体系使用这些寡核苷酸。不要把本表 overhang 直接套用到其他 backbone。extension = RTT + PBS；pegRNA = U6 spacer + scaffold + extension。"
);
const seqHeaders = [
  "面板ID", "design_id", "spacer（基因组）", "U6 spacer", "PBS", "RTT", "extension",
  "scaffold", "完整 pegRNA", "spacer oligo F", "spacer oligo R", "extension oligo F",
  "extension oligo R", "PCR GG oligo 1", "PCR GG oligo 2",
];
seqs.getRange("A4:O4").values = [seqHeaders];
headerStyle(seqs.getRange("A4:O4"));
const seqRows = selected.map((r) => [
  r.panel_id, r.design_id, r.spacer, r.spacer_u6, r.pbs, r.rtt, r.extension, r.scaffold,
  r.pegrna, r.spacer_oligo_forward, r.spacer_oligo_reverse, r.extension_oligo_forward,
  r.extension_oligo_reverse, r.pcr_gg_oligo1, r.pcr_gg_oligo2,
]);
seqs.getRange("A5:O16").values = seqRows;
seqs.getRange("A5:O16").format = {
  font: { name: "Aptos Mono", size: 8, color: palette.dark },
  wrapText: true,
  verticalAlignment: "top",
};
seqs.getRange("A5:A16").format = { font: { name: "Aptos", bold: true, size: 9, color: palette.dark }, verticalAlignment: "top" };
seqs.getRange("A5:O16").format.rowHeight = 92;
seqs.tables.add("A4:O16", true, "CloningSequences").style = "TableStyleMedium2";
seqs.freezePanes.freezeRows(4);
seqs.freezePanes.freezeColumns(2);
setColumnWidths(seqs, {
  A: 12, B: 26, C: 24, D: 24, E: 18, F: 34, G: 45, H: 48,
  I: 58, J: 42, K: 42, L: 50, M: 50, N: 58, O: 62,
});

// ----------------------------- QC审计 -----------------------------
qc.showGridLines = false;
titleBand(qc, "A1:H1", "候选合格性与数据质量审计");
noteBand(
  qc,
  "A2:H2",
  "硬筛计数来自 ranked_candidates_all.csv；风险标签可重叠。所有 12 条入选序列又进行了字段拼接、长度、DNA 字母表、oligo 配对和单碱基编辑一致性复核。"
);
qc.getRange("A4:H4").merge();
qc.getRange("A4:H4").values = [["1. 候选池概览"]];
qc.getRange("A4:H4").format = { fill: palette.lightTeal, font: { bold: true, color: palette.navy } };
const groupHeaders = ["source_task_row", "基因座", "候选数", "spacer家族", "硬筛合格", "合格率", "最终入选", "主要风险标签（可重叠）"];
qc.getRange("A5:H5").values = [groupHeaders];
headerStyle(qc.getRange("A5:H5"));
const groupRisk = {
  FANCF: "extension含TTTT: 289；内部BsaI位点: 153；extension首位C: 162",
  RUNX1: "spacer含TTTT: 459（全部）；因此不进入本轮 wet lab",
  DNMT1: "extension首位C: 594；RTT不在10–34 nt: 342",
  VEGFA: "extension首位C: 252；RTT不在10–34 nt: 162",
};
const groupRows = audit.group_summary.map((g) => [
  g.source_task_row, g.locus, g.n_total, g.n_spacers, g.n_hard_pass, null, null, groupRisk[g.locus],
]);
qc.getRange("A6:H9").values = groupRows;
qc.getRange("F6").formulas = [["=E6/C6"]];
qc.getRange("F6:F9").fillDown();
qc.getRange("G6").formulas = [["=COUNTIF('入选12条'!$B$9:$B$20,B6)"]];
qc.getRange("G6:G9").fillDown();
qc.getRange("F6:F9").format.numberFormat = "0.0%";
qc.getRange("A6:G9").format.horizontalAlignment = "center";
qc.getRange("H6:H9").format = { wrapText: true, verticalAlignment: "top" };
qc.getRange("A6:H9").format.rowHeight = 38;
qc.tables.add("A5:H9", true, "CandidateAudit").style = "TableStyleMedium2";

qc.getRange("A11:B11").merge();
qc.getRange("A11:B11").values = [["2. 硬筛规则"]];
qc.getRange("A11:B11").format = { fill: palette.lightTeal, font: { bold: true, color: palette.navy } };
const rules = [
  ["生成器有效性", "outside_validated_range=False；rt_overhang_matches=1；关键序列字段无缺失"],
  ["U6转录风险", "可变区 spacer_u6 与 extension 不含 TTTT"],
  ["克隆风险", "完整 insert 不含额外 BsaI 位点 GGTCTC / GAGACC"],
  ["3′扩展首位", "extension（即 RTT 起点）不以 C 开头"],
  ["长度窗口", "PBS 8–15 nt；RTT 10–34 nt"],
  ["序列组成", "spacer GC 35%–75%；最长同聚核苷酸 ≤5"],
  ["软性排序", "优先平滑分数梯度、文献锚定和较低 HeLa 距离；DNMT1 原始第2名通过硬筛，但保留 GGGG/U6 首位改G风险标记"],
];
qc.getRange("A12:B18").values = rules;
qc.getRange("A12:A18").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
qc.getRange("B12:B18").format = { wrapText: true, verticalAlignment: "top" };
qc.getRange("A12:B18").format.rowHeight = 30;

qc.getRange("D11:H11").merge();
qc.getRange("D11:H11").values = [["3. 数据质量与解释边界"]];
qc.getRange("D11:H11").format = { fill: palette.lightTeal, font: { bold: true, color: palette.navy } };
const dq = [
  ["原始规模", `${audit.shape[0]} 行 × ${audit.shape[1]} 列；design_id 重复 ${audit.design_id_duplicates}；缺失字段 0`],
  ["关键标签错误", "sequence_name 全部为 task_000001，task_row 全部为 1；必须用 source_task_row + design_id 识别候选"],
  ["分组映射", "source_task_row 1/2/3/4 = FANCF/RUNX1/DNMT1/VEGFA"],
  ["模型使用", "baseline 为 HeLa local-shot；本表只把 score 当相对排序，不把 0–1 分数解释为编辑百分比"],
  ["细胞系外推", "不能直接把该排序当作 HepG2 排序；染色质、MMR 状态和目标位点基因型会改变效率"],
  ["尚未覆盖", "本表不替代 off-target 分析、细胞库存基因分型、拷贝数/杂合性核对或实际测序"],
  ["入选序列复核", "12/12：extension=RTT+PBS；pegRNA=U6 spacer+scaffold+extension；四类 oligo 配对一致；单碱基编辑一致"],
];
qc.getRange("D12:E18").values = dq;
qc.getRange("D12:D18").format = { fill: palette.lightGray, font: { bold: true, color: palette.dark } };
qc.getRange("E12:E18").format = { wrapText: true, verticalAlignment: "top" };
qc.getRange("D12:E18").format.rowHeight = 34;

qc.getRange("A20:H20").merge();
qc.getRange("A20:H20").values = [["4. 证据来源"]];
qc.getRange("A20:H20").format = { fill: palette.lightTeal, font: { bold: true, color: palette.navy } };
const sourceHeaders = ["来源", "支持的判断", "URL / 路径"];
qc.getRange("A21:C21").values = [sourceHeaders];
headerStyle(qc.getRange("A21:C21"));
const sources = [
  ["候选结果文件", "全部候选、预测分数、HeLa 距离及克隆序列", "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv"],
  ["Anzalone et al., Nature 2019", "PE2 原理、PBS/RTT 需实验优化、3′ extension 首位避免 C、FANCF/DNMT1 等基准位点", "https://www.nature.com/articles/s41586-019-1711-4"],
  ["Nelson et al., Nature Protocols 2022", "U6 poly(U) 终止风险、extension 首位 C 风险、在准确目标序列上筛选多个 pegRNA", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9799714/"],
  ["Wong et al., Genome Biology 2015", "spacer 中 GGGG 与较低 Cas9 guide 活性相关", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4629399/"],
  ["Mathis et al., Nature Biotechnology 2023", "预测模型可富集高效 pegRNA，但仍需内源位点实验验证", "https://www.nature.com/articles/s41587-022-01613-7"],
  ["Koeppel et al., Nature Biotechnology 2024", "染色质与细胞类型会影响预测和实际效率；包含 HepG2 内源验证", "https://www.nature.com/articles/s41587-024-02268-2"],
  ["Schene et al., Nature Communications 2020", "pU6-pegRNA-GG 载体的 BsaI Golden Gate 克隆实例", "https://www.nature.com/articles/s41467-020-19136-7"],
];
qc.getRange("A22:C28").values = sources;
qc.getRange("A22:C28").format = { wrapText: true, verticalAlignment: "top", font: { size: 9, color: palette.dark } };
qc.getRange("A22:C28").format.rowHeight = 44;
qc.tables.add("A21:C28", true, "EvidenceSources").style = "TableStyleMedium2";
qc.freezePanes.freezeRows(5);
setColumnWidths(qc, { A: 23, B: 55, C: 62, D: 23, E: 66, F: 12, G: 12, H: 62 });

// -------------------------- 实验记录模板 --------------------------
manifest.showGridLines = false;
titleBand(manifest, "A1:H1", "wet-lab 实验记录模板：12条 pegRNA × 3重复 + 1个对照 × 3重复");
noteBand(
  manifest,
  "A2:H2",
  "共 39 个实验单元。NTC 序列未在候选文件中提供；请使用已验证且与当前 backbone 兼容的 non-targeting pegRNA。若资源允许，可另加 mock/no-editor 对照。"
);
const manifestHeaders = ["样本ID", "面板ID", "基因座", "效率档", "重复", "组别", "状态", "记录/排除原因"];
manifest.getRange("A4:H4").values = [manifestHeaders];
headerStyle(manifest.getRange("A4:H4"));
const manifestRows = [];
for (const row of selected) {
  for (let rep = 1; rep <= 3; rep += 1) {
    manifestRows.push([
      `${row.panel_id}_R${rep}`, row.panel_id, row.locus, row.tier, rep, "pegRNA", "待转染", "",
    ]);
  }
}
for (let rep = 1; rep <= 3; rep += 1) {
  manifestRows.push([`NTC_R${rep}`, "NTC", "CONTROL", "对照", rep, "non-targeting", "待转染", "使用实验室已验证的 NTC 序列"]);
}
manifest.getRange("A5:H43").values = manifestRows;
manifest.getRange("A5:H43").format = { font: { size: 9, color: palette.dark }, verticalAlignment: "center" };
manifest.getRange("A5:G43").format.horizontalAlignment = "center";
manifest.getRange("H5:H43").format = { wrapText: true, verticalAlignment: "center" };
manifest.getRange("E5:E43").format.numberFormat = "0";
manifest.tables.add("A4:H43", true, "WetLabManifest").style = "TableStyleMedium2";
manifest.getRange("G5:G43").dataValidation = {
  rule: { type: "list", values: ["待转染", "进行中", "已收样", "已测序", "排除"] },
};
manifest.getRange("G5:G43").conditionalFormats.add("containsText", {
  text: "排除",
  format: { fill: palette.red, font: { color: palette.redText, bold: true } },
});
manifest.getRange("G5:G43").conditionalFormats.add("containsText", {
  text: "已测序",
  format: { fill: palette.green, font: { color: palette.greenText, bold: true } },
});
manifest.freezePanes.freezeRows(4);
manifest.freezePanes.freezeColumns(2);
setColumnWidths(manifest, { A: 18, B: 12, C: 12, D: 10, E: 8, F: 16, G: 12, H: 42 });

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

const inspectSummary = await workbook.inspect({
  kind: "table",
  range: "入选12条!A1:P20",
  include: "values,formulas",
  tableMaxRows: 22,
  tableMaxCols: 16,
  maxChars: 12000,
});
console.log("SUMMARY_INSPECT\n" + inspectSummary.ndjson);

const inspectQc = await workbook.inspect({
  kind: "table",
  range: "QC审计!A5:H9",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 8,
  maxChars: 5000,
});
console.log("QC_INSPECT\n" + inspectQc.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log("FORMULA_ERRORS\n" + errors.ndjson);

for (const [sheetName, range] of [
  ["入选12条", "A1:Z20"],
  ["克隆与全长序列", "A1:O16"],
  ["QC审计", "A1:H28"],
  ["实验记录模板", "A1:H43"],
]) {
  const preview = await workbook.render({ sheetName, range, scale: 1, format: "png" });
  await fs.writeFile(path.join(previewDir, `${sheetName}.png`), new Uint8Array(await preview.arrayBuffer()));
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(`OUTPUT=${outputPath}`);
