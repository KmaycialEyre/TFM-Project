import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/kmaycial/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const referencePath = "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/设计任务_20260821/pe2_generator_tasks_filled.xlsx";
const outputDir = "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/第一轮替换筛选_20260821";
const outputPath = `${outputDir}/pe2_generator_tasks_runx1_replacement_screen.xlsx`;

await fs.mkdir(outputDir, { recursive: true });

const input = await FileBlob.load(referencePath);
const workbook = await SpreadsheetFile.importXlsx(input);
const taskSheet = workbook.worksheets.getItemAt(0);

// Render and inspect the supplied workbook before changing it.
const referenceInspect = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 6000,
  tableMaxRows: 8,
  tableMaxCols: 8,
  tableMaxCellChars: 120,
});
const referencePreview = await workbook.render({
  sheetName: "PE2_Tasks",
  autoCrop: "all",
  scale: 1,
  format: "png",
});
await fs.writeFile(
  `${outputDir}/reference_PE2_Tasks.png`,
  new Uint8Array(await referencePreview.arrayBuffer()),
);

const headers = [
  "editseq",
  "pbs_lengths",
  "rt_overhang_lengths",
  "max_edit_distance",
  "max_edit_length",
  "include_nicking",
  "include_ngs_primers",
];

const hek3 = "AACCTTGGAGAGTTTTAAGCAAGGGCTGATGTGGGCTGCCTAGAAAGGCATGGATGAGAGAAGCCTGGAGACAGGGATCCCAGGGAAACGCCCATGCAATTAGTCTATTTCTGCTGCAAGTAAGCATGCATTTGTAGGCTTGATGCTTTTTTTCTGCTTCTCCAGCCCTGGCCTGGGTCAATCCTTGGGGCCCAGACTGAGCACG(T/A)GATGGCAGAGGAAAGGAAGCCCTGCTTCCTCCAGAGGGCGTCGCAGGACAGCTTTTCCTAGACAGGGGCTAGTATGTGCAGCTCCTGCACCGGGATACTGGTTGACAAGTTTGGCTGGGCTGGAAGCCAGCACCTAGGGAGGTCCCTGGAAGGGGCCAGCCTCACCAGGAGAGGAGGGACCTGGCCCTTCAGGG";
const emx1 = "TCAGTCTTCCCATCAGGCTCTCAGCTCAGCCTGAGTGTTGAGGCCCCAGTGGCTGCTCTGGGGGCCTCCTGAGTTTCTCATCTGTGCCCCTCCCTCCCTGGCCCAGGTGAAGGTGTGGTTCCAGAACCGGAGGACAAAGTACAAACGGCAGAAGCTGGAGGAGGAAGGGCCTGAGTCCGAGCAGAAGAAGAAG(G/T)GCTCCCATCACATCAACCGGTGGCGCATTGCCACGAAGCAGGCCAATGGGGAGGACATCGATGTCACCTCCAATGACTAGGGTGGGCAACCACAAACCCACGAGGGCAGAGTGCTGCTTGCTGCTGGCCAGGCCCCTGCGTGGGCCCAAGCTGGACTCTGGCCACTCCCTGGCCAGGCTTTGGGGAGGCCTGGAGTCATGGCCCCA";
const rnf2 = "ATTAGATTTCAACGTAGGAATTTTGGTGGGACACATACATTCAGACCATAGCACTTCCCTTCCAAATACTAAAATTGTTTTTCTCTCTTCTTTATTTCCAGCAATGTCTCAGGCTGTGCAGACAAACGGAACTCAACCATTAAGCAAAACATGGGAACTCAGTTTATATGAGTTACAACGAACACCTCA(G/T)GTAATGACTAAGATGACTGCCAAGGGGCATATGAGACGTGTAAACTGGGATACATTTTTAGAACATGAAAACTTAAATAGAACATAGAGTAATAATAAATTTATATTCAAGCATTCCTGACTTCTGTATGTTGGCTAACACTTTATTCATTGATTGAACAAATAATCTGAATACTCTATACAAGCTTTTGTGGTAGGTACTGGGTGAACA";

for (const existingTable of taskSheet.tables.items) {
  existingTable.delete();
}
taskSheet.getRange("A1:G200").clear({ applyTo: "contents" });
taskSheet.getRange("A1:G4").values = [
  headers,
  [hek3, "7-15", "3-19", 25, 40, "false", "true"],
  [emx1, "7-15", "3-19", 25, 40, "false", "true"],
  [rnf2, "7-15", "3-19", 25, 40, "false", "true"],
];
const taskTable = taskSheet.tables.add("A1:G4", true, "PE2TasksReplacementTable");
taskTable.style = "TableStyleMedium2";

taskSheet.showGridLines = false;
taskSheet.freezePanes.freezeRows(1);
taskSheet.getRange("A1:G1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF", size: 11 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "thin", color: "#17365D" },
};
taskSheet.getRange("A2:G4").format = {
  font: { color: "#1F2937", size: 10 },
  verticalAlignment: "center",
  borders: {
    insideHorizontal: { style: "thin", color: "#D9E2F3" },
    bottom: { style: "thin", color: "#B4C6E7" },
  },
};
taskSheet.getRange("A2:A4").format.font = { name: "Courier New", size: 9, color: "#1F2937" };
taskSheet.getRange("A2:A4").format.wrapText = true;
taskSheet.getRange("B2:G4").format.horizontalAlignment = "center";
taskSheet.getRange("A1:A4").format.columnWidth = 105;
taskSheet.getRange("B1:C4").format.columnWidth = 21;
taskSheet.getRange("D1:E4").format.columnWidth = 20;
taskSheet.getRange("F1:G4").format.columnWidth = 20;
taskSheet.getRange("A1:G1").format.rowHeight = 34;
taskSheet.getRange("A2:G4").format.rowHeight = 72;

const selection = workbook.worksheets.add("Target_Selection");
selection.showGridLines = false;
selection.freezePanes.freezeRows(5);
selection.getRange("A1:N1").merge();
selection.getRange("A1").values = [["RUNX1 替代靶点筛选（HeLa / PE2）"]];
selection.getRange("A1:N1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF", size: 16 },
  horizontalAlignment: "left",
  verticalAlignment: "center",
};
selection.getRange("A1:N1").format.rowHeight = 32;

selection.getRange("A2:N2").merge();
selection.getRange("A2").values = [[
  "结论：RUNX1 的前 20 名候选 spacer 全含 TTTT，且前 4 名预测分数差仅 0.064。新输入表提供 3 个有 HeLa-PE2 实验记录且 spacer 无 TTTT 的替代位点；先重跑排序，再从中选 1 个进入最终四基因座实验。",
]];
selection.getRange("A2:N2").format = {
  fill: "#D9EAF7",
  font: { color: "#17365D", size: 11 },
  wrapText: true,
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9DC3E6" },
};
selection.getRange("A2:N2").format.rowHeight = 46;

selection.getRange("A4:N4").merge();
selection.getRange("A4").values = [["候选优先级与已完成的生成器预检"]];
selection.getRange("A4:N4").format = {
  fill: "#4472C4",
  font: { bold: true, color: "#FFFFFF", size: 11 },
  verticalAlignment: "center",
};

selection.getRange("A5:N8").values = [
  [
    "优先级",
    "输入行",
    "靶点",
    "文献编辑\n(pegRNA方向)",
    "GRCh38正链编辑",
    "GRCh38坐标\n(1-based)",
    "文献 spacer (5′→3′)",
    "GC%",
    "含TTTT",
    "PAM变化",
    "候选数",
    "不同spacer数",
    "选择判断",
    "HeLa证据",
  ],
  [
    1,
    "task_000001",
    "HEK3",
    "+1 T>A",
    "T>A",
    "chr9:107422356",
    "GGCCCAGACTGAGCACGTGA",
    null,
    null,
    "TGG→TGG（未破坏）",
    765,
    5,
    "首选。经典 benchmark，设计空间大；不直接扰动蛋白编码基因，适合作为效率梯度位点。",
    "Chen 2021：HeLa、PE2；Fig. 5I/5J、7C；Table S3",
  ],
  [
    2,
    "task_000002",
    "EMX1",
    "+5 G>T",
    "G>T",
    "chr2:72933874",
    "GAGTCCGAGCAGAAGAAGAA",
    null,
    null,
    "GGG→GTG（已破坏）",
    765,
    5,
    "次选。设计空间大且编辑破坏 PAM，可减少编辑后再次结合；需确认本实验 HeLa 亚系基因型。",
    "Chen 2021：HeLa、PE2；Fig. 5I/S5L、7C；Table S3",
  ],
  [
    3,
    "task_000003",
    "RNF2",
    "+1 C>A",
    "G>T（互补链 C>A）",
    "chr1:185087640",
    "GTCATCTTAGTCATTACCTG",
    null,
    null,
    "AGG→AGG（未破坏）",
    459,
    3,
    "探索性备选。文献验证充分且 spacer 干净；设计空间较小，RNF2 为功能基因，短期编辑实验仍应监测生长偏倚。",
    "Chen 2021：HeLa、PE2；Fig. 7C；Table S3",
  ],
];

selection.getRange("H6").formulas = [[
  '=(LEN(G6)-LEN(SUBSTITUTE(G6,"G",""))+LEN(G6)-LEN(SUBSTITUTE(G6,"C","")))/LEN(G6)',
]];
selection.getRange("H6:H8").fillDown();
selection.getRange("I6").formulas = [[
  '=IF(ISNUMBER(SEARCH("TTTT",G6)),"是","否")',
]];
selection.getRange("I6:I8").fillDown();

selection.getRange("A5:N5").format = {
  fill: "#D9E2F3",
  font: { bold: true, color: "#17365D", size: 10 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "thin", color: "#9FBAD0" },
};
selection.getRange("A6:N8").format = {
  font: { color: "#1F2937", size: 10 },
  verticalAlignment: "top",
  wrapText: true,
  borders: {
    insideHorizontal: { style: "thin", color: "#D9E2F3" },
    bottom: { style: "thin", color: "#B4C6E7" },
  },
};
selection.getRange("A6:L8").format.horizontalAlignment = "center";
selection.getRange("G6:G8").format.font = { name: "Courier New", size: 9, color: "#1F2937" };
selection.getRange("H6:H8").format.numberFormat = "0%";
selection.getRange("A5:N5").format.rowHeight = 42;
selection.getRange("A6:N8").format.rowHeight = 68;

selection.getRange("A10:N10").merge();
selection.getRange("A10").values = [["为什么移除当前 RUNX1 输入"]];
selection.getRange("A10:N10").format = {
  fill: "#C00000",
  font: { bold: true, color: "#FFFFFF", size: 11 },
};
selection.getRange("A11:N11").values = [[
  "当前候选数",
  459,
  "不同 spacer",
  3,
  "前4名分数",
  "0.570 / 0.556 / 0.532 / 0.506",
  "Top1−Top4",
  0.0642,
  "前20含TTTT",
  "20/20",
  "主要风险",
  "U6提前终止；4条效率梯度过窄",
  "数据来源",
  "ranked_candidates_all.csv，source_task_row=2",
]];
selection.getRange("A11:N11").format = {
  fill: "#FCE4D6",
  font: { color: "#7F0000", size: 10 },
  verticalAlignment: "center",
  horizontalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "thin", color: "#E6B8AF" },
};
selection.getRange("A11:N11").format.rowHeight = 50;
selection.getRange("H11").format.numberFormat = "0.0000";

selection.getRange("A13:N13").merge();
selection.getRange("A13").values = [["重跑后如何选最终 4 条 pegRNA"]];
selection.getRange("A13:N13").format = {
  fill: "#70AD47",
  font: { bold: true, color: "#FFFFFF", size: 11 },
};
selection.getRange("A14:N16").values = [
  ["1", "先按 predicted_efficiency 选高/中高/中低/低四档，避免直接拿相邻 Top 4。目标是覆盖明显分数区间。", null, null, null, null, null, null, null, null, null, null, null, null],
  ["2", "四条最好覆盖至少 2 个 spacer；排除 spacer 或完整 extension 中的 TTTT、极端 GC、outside_validated_range=TRUE。", null, null, null, null, null, null, null, null, null, null, null, null],
  ["3", "进入克隆前对本实验所用 HeLa 亚系做靶区 PCR/Sanger 或 amplicon NGS；HeLa 亚系间可有拷贝数和等位差异。", null, null, null, null, null, null, null, null, null, null, null, null],
];
selection.getRange("B14:N14").merge();
selection.getRange("B15:N15").merge();
selection.getRange("B16:N16").merge();
selection.getRange("A14:N16").format = {
  fill: "#E2F0D9",
  font: { color: "#375623", size: 10 },
  wrapText: true,
  verticalAlignment: "center",
  borders: {
    insideHorizontal: { style: "thin", color: "#C6E0B4" },
    bottom: { style: "thin", color: "#A9D18E" },
  },
};
selection.getRange("A14:A16").format = {
  fill: "#A9D18E",
  font: { bold: true, color: "#375623", size: 11 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
selection.getRange("A14:N16").format.rowHeight = 34;

const widths = [9, 14, 11, 18, 20, 22, 28, 9, 10, 20, 11, 14, 42, 35];
for (let i = 0; i < widths.length; i += 1) {
  selection.getRangeByIndexes(0, i, 16, 1).format.columnWidth = widths[i];
}

const sources = workbook.worksheets.add("Sources");
sources.showGridLines = false;
sources.freezePanes.freezeRows(2);
sources.getRange("A1:E1").merge();
sources.getRange("A1").values = [["来源与序列核验记录"]];
sources.getRange("A1:E1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF", size: 15 },
  verticalAlignment: "center",
};
sources.getRange("A1:E1").format.rowHeight = 30;

sources.getRange("A2:E12").values = [
  ["ID", "来源类型", "支持内容", "URL / 本地路径", "核验说明"],
  ["S1", "原始论文", "HeLa 中 PE2/PEmax 系统与多位点比较", "https://doi.org/10.1016/j.cell.2021.09.018", "Chen et al., Cell 2021"],
  ["S2", "论文补充表 S3", "HeLa、PE2、靶点、编辑、spacer、PBS/RTT", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/bin/mmc3.xlsx", "HEK3、EMX1、RNF2 条目逐行核对"],
  ["S3", "论文补充表 S5", "测序 amplicon 上下文", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/bin/mmc5.xlsx", "与 GRCh38 上下文互相核对"],
  ["S4", "UCSC hg38 API", "HEK3 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr9;start=107422150;end=107422550", "编辑 chr9:107422356 T>A"],
  ["S5", "UCSC hg38 API", "EMX1 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr2;start=72933680;end=72934080", "编辑 chr2:72933874 G>T"],
  ["S6", "UCSC hg38 API", "RNF2 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr1;start=185087450;end=185087850", "编辑 chr1:185087640 G>T；对应 pegRNA 方向 C>A"],
  ["S7", "原始论文", "PE3 在 HeLa 中复现 HEK3/RNF2 编辑", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8501948/", "作为跨实验室可编辑性支持；系统不同于本次 PE2"],
  ["S8", "方法论文", "PRIDICT2 设计/预测范围参考", "https://doi.org/10.1038/s41587-024-02268-2", "本次沿用 PBS 7–15、RT overhang 3–19"],
  ["S9", "本地候选结果", "RUNX1 分数梯度与序列风险核对", "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv", "2026-08-21 检查；source_task_row=2"],
  ["S10", "本地生成器", "三条输入可解析、候选数、spacer 数、NGS 引物状态", "/Users/kmaycial/Downloads/agent/TFM Project/src/tfm_pe/generation/pridict2/", "三条 status=ok、无 errors、均生成 1 组 NGS 引物"],
];
sources.getRange("A2:E2").format = {
  fill: "#D9E2F3",
  font: { bold: true, color: "#17365D", size: 10 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9FBAD0" },
};
sources.getRange("A3:E12").format = {
  font: { color: "#1F2937", size: 10 },
  verticalAlignment: "top",
  wrapText: true,
  borders: {
    insideHorizontal: { style: "thin", color: "#D9E2F3" },
    bottom: { style: "thin", color: "#B4C6E7" },
  },
};
sources.getRange("A2:E2").format.rowHeight = 30;
sources.getRange("A3:E12").format.rowHeight = 48;
sources.getRange("A1:A12").format.columnWidth = 9;
sources.getRange("B1:B12").format.columnWidth = 18;
sources.getRange("C1:C12").format.columnWidth = 32;
sources.getRange("D1:D12").format.columnWidth = 78;
sources.getRange("E1:E12").format.columnWidth = 42;

const taskInspect = await workbook.inspect({
  kind: "region",
  sheetId: "PE2_Tasks",
  range: "A1:G4",
  maxChars: 14000,
});
const selectionInspect = await workbook.inspect({
  kind: "region,formula",
  sheetId: "Target_Selection",
  range: "A1:N16",
  maxChars: 18000,
  options: { maxResults: 80 },
});

let formulaErrorInspect = null;
try {
  formulaErrorInspect = await workbook.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
    options: { useRegex: true, maxResults: 100 },
    maxChars: 5000,
  });
} catch (error) {
  formulaErrorInspect = { warning: String(error) };
}

for (const sheetName of ["PE2_Tasks", "Target_Selection", "Sources"]) {
  const preview = await workbook.render({
    sheetName,
    autoCrop: "all",
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    `${outputDir}/preview_${sheetName}.png`,
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const exported = await SpreadsheetFile.exportXlsx(workbook);
await exported.save(outputPath);

console.log(JSON.stringify({
  outputPath,
  referenceInspect,
  taskInspect,
  selectionInspect,
  formulaErrorInspect,
}, null, 2));
