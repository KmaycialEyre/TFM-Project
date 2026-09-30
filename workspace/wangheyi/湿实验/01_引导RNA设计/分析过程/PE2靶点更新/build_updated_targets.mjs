import fs from "node:fs/promises";
import {
  FileBlob,
  SpreadsheetFile,
} from "/Users/kmaycial/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const inputPath = "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/第一轮替换筛选_20260821/pe2_generator_tasks_runx1_replacement_screen.xlsx";
const outputDir = "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/第一轮替换核验_20260821";
const outputPath = `${outputDir}/pe2_generator_tasks_runx1_replacement_validated_v2.xlsx`;

await fs.mkdir(outputDir, { recursive: true });

const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);
const taskSheet = workbook.worksheets.getItem("PE2_Tasks");
const selection = workbook.worksheets.getItem("Target_Selection");
const sources = workbook.worksheets.getItem("Sources");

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
const hek4 = "GTCCATGCCTGCAGGGTCTGGAACCCAGGTAGCCAGAGACCCGCTGGTCTTCTTTCCCCTCCCCTGCCCTCCCCTCCCTTCAAGATGGCTGACAAAGGCCGGGCTGGGTGGAAGGAAGGGAGGAAGGGCGAGGCAGAGGGTCCAAAGCAGGATGACAGGCAGGGGCACCGCGGCGCCCCGGTGGCACTGCGGCTGGAGGT(G/T)GGGGTTAAAGCGGAGACTCTGGTGCTGTGTGACTACAGTGGGGGCCCTGCCCTCTCTGAGCCCCCGCCTCCAGGCCTGTGTGTGTGTCTCCGTTCGGGTTGAAAGGAGCCCGGGAAAAAGGCCCCAGAAGGAGTCTGGTTTTGGACGTCTGACCCCACCCCTCCCGCTTAGGGCTTCTGATCCCCCAGGGTGATTTCAC";

function validateEditSeq(name, value, expectedRef, expectedAlt) {
  const match = value.match(/\(([ACGT]+)\/([ACGT]+)\)/);
  if (!match) throw new Error(`${name}: missing edit notation`);
  if (match[1] !== expectedRef || match[2] !== expectedAlt) {
    throw new Error(`${name}: unexpected edit ${match[1]}/${match[2]}`);
  }
  const unedited = value.replace(match[0], match[1]);
  if (!/^[ACGT]+$/.test(unedited) || unedited.length !== 400) {
    throw new Error(`${name}: expected a 400-bp uppercase DNA context`);
  }
}

validateEditSeq("HEK3", hek3, "T", "A");
validateEditSeq("EMX1", emx1, "G", "T");
validateEditSeq("HEK4", hek4, "G", "T");
if (!hek4.includes("GGCACTGCGGCTGGAGGT(G/T)G")) {
  throw new Error("HEK4: edit is not at the published +2 position in the spacer");
}

for (const existingTable of taskSheet.tables.items) {
  existingTable.delete();
}
taskSheet.getRange("A1:G200").clear({ applyTo: "contents" });
taskSheet.getRange("A1:G4").values = [
  headers,
  [hek3, "7-15", "3-19", 25, 40, "false", "true"],
  [emx1, "7-15", "3-19", 25, 40, "false", "true"],
  [hek4, "7-15", "3-19", 25, 40, "false", "true"],
];
const taskTable = taskSheet.tables.add("A1:G4", true, "PE2TasksValidatedV2Table");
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
taskSheet.getRange("A2:A4").format.font = {
  name: "Courier New",
  size: 9,
  color: "#1F2937",
};
taskSheet.getRange("A2:A4").format.wrapText = true;
taskSheet.getRange("B2:G4").format.horizontalAlignment = "center";
taskSheet.getRange("A1:A4").format.columnWidth = 105;
taskSheet.getRange("B1:C4").format.columnWidth = 21;
taskSheet.getRange("D1:E4").format.columnWidth = 20;
taskSheet.getRange("F1:G4").format.columnWidth = 20;
taskSheet.getRange("A1:G1").format.rowHeight = 34;
taskSheet.getRange("A2:G4").format.rowHeight = 72;

selection.getRange("A1").values = [["RUNX1 替代靶点筛选（已核验版；HeLa / PE2）"]];
selection.getRange("A2").values = [[
  "结论：新版生成器输入保留 HEK3、EMX1，并用 HEK4 +2 G>T 替换 RNF2。HEK4 有直接 HeLa–PE2 文献证据，生成器可产生 1,377 个候选、覆盖 9 个 spacer；它位于 DNMT3B 转录起始位点上游约 0.4 kb，适合作为效率 benchmark，但需监测已知近似脱靶与潜在启动子调控效应。",
]];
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
    "首选。经典效率 benchmark，设计空间大；位于非编码区，适合建立 pegRNA 效率梯度。",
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
    "次选。设计空间大且编辑破坏 PAM，可减少编辑后再次结合；该位点改变 EMX1 编码序列，需先确认 HeLa 亚系基因型并评估功能偏倚。",
    "Chen 2021：HeLa、PE2；Fig. 5I/S5L、7C；Table S3",
  ],
  [
    3,
    "task_000003",
    "HEK4",
    "+2 G>T",
    "G>T",
    "chr20:32761968",
    "GGCACTGCGGCTGGAGGTGG",
    null,
    null,
    "GGG→GGG（未破坏）",
    1377,
    9,
    "推荐替代 RNF2。直接 HeLa–PE2 证据、候选空间最大；编辑不在转录本/编码外显子内。距 DNMT3B 转录起点约 0.4 kb，仍需监测启动子效应及已知近似脱靶。",
    "Kwon 2022：HeLa、PE2、HEK4 +2 G>T；Fig. 3、Supplementary Data 3",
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
selection.getRange("A2:N2").format.rowHeight = 58;
selection.getRange("A8:N8").format.fill = "#FFF2CC";
selection.getRange("A18:N18").merge();
selection.getRange("A18").values = [["本版相对上一版的变更"]];
selection.getRange("A18:N18").format = {
  fill: "#ED7D31",
  font: { bold: true, color: "#FFFFFF", size: 11 },
  verticalAlignment: "center",
};
selection.getRange("A19").values = [["移除"]];
selection.getRange("B19:N19").merge();
selection.getRange("B19").values = [[
  "RNF2 +1 C>A 已从生成器输入删除：对应 GRCh38 正链 chr1:185087640 G>T，落在 RNF2 编码外显子末端/剪接敏感区，可能同时改变氨基酸与剪接，不适合用作单纯效率 benchmark。",
]];
selection.getRange("A20").values = [["新增"]];
selection.getRange("B20:N20").merge();
selection.getRange("B20").values = [[
  "HEK4 +2 G>T 已加入：400-bp hg38 上下文与文献 spacer 精确匹配；生成器状态为 ok、无 errors，得到 1,377 个候选、9 个 spacer 和 1 组 NGS 引物。文献 spacer GC=75%、不含 TTTT。",
]];
selection.getRange("A19:N20").format = {
  fill: "#FCE4D6",
  font: { color: "#843C0C", size: 10 },
  wrapText: true,
  verticalAlignment: "center",
  borders: {
    insideHorizontal: { style: "thin", color: "#F4B183" },
    bottom: { style: "thin", color: "#ED7D31" },
  },
};
selection.getRange("A19:A20").format = {
  fill: "#F4B183",
  font: { bold: true, color: "#843C0C", size: 10 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
selection.getRange("A18:N18").format.rowHeight = 24;
selection.getRange("A19:N20").format.rowHeight = 42;

sources.getRange("A1").values = [["来源与序列核验记录（已核验版）"]];
sources.getRange("A2:E30").clear({ applyTo: "contents" });
sources.getRange("A2:E14").values = [
  ["ID", "来源类型", "支持内容", "URL / 本地路径", "核验说明"],
  ["S1", "原始论文", "HeLa 中 HEK3、EMX1 的 PE2 比较", "https://doi.org/10.1016/j.cell.2021.09.018", "Chen et al., Cell 2021"],
  ["S2", "论文补充表 S3", "HeLa、PE2、靶点、编辑、spacer、PBS/RTT", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/bin/mmc3.xlsx", "HEK3、EMX1 条目逐行核对"],
  ["S3", "论文补充表 S5", "HEK3、EMX1、HEK4 测序 amplicon 上下文", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8584034/bin/mmc5.xlsx", "与 GRCh38 正链上下文互相核对"],
  ["S4", "UCSC hg38 API", "HEK3 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr9;start=107422150;end=107422550", "编辑 chr9:107422356 T>A"],
  ["S5", "UCSC hg38 API", "EMX1 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr2;start=72933680;end=72934080", "编辑 chr2:72933874 G>T"],
  ["S6", "UCSC hg38 API", "HEK4 400-bp GRCh38 正链上下文", "https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr20;start=32761767;end=32762167", "编辑 chr20:32761968 G>T；文献 spacer 位于 chr20:32761950-32761969"],
  ["S7", "HeLa 原始论文", "HEK4 +2 G>T 在 HeLa 中的 PE2 与脱靶验证", "https://doi.org/10.1038/s41467-022-35743-y", "Kwon et al., Nat Commun 2022；Fig. 3、Supplementary Data 3"],
  ["S8", "首篇 PE 论文", "HEK4 +2 G>T 为经典 PE2 benchmark", "https://doi.org/10.1038/s41586-019-1711-4", "Anzalone et al., Nature 2019；原始优化在 HEK293T"],
  ["S9", "UCSC GENCODE", "HEK4 与 DNMT3B 转录本位置关系", "https://api.genome.ucsc.edu/getData/track?genome=hg38;track=knownGene;chrom=chr20;start=32761000;end=32763000", "DNMT3B 主转录本起点为 chr20:32762385；编辑位点上游约 417 bp"],
  ["S10", "方法论文", "PRIDICT2 设计/预测范围参考", "https://doi.org/10.1038/s41587-024-02268-2", "本次沿用 PBS 7–15、RT overhang 3–19"],
  ["S11", "本地候选结果", "RUNX1 分数梯度与序列风险核对", "/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv", "2026-08-21 检查；source_task_row=2"],
  ["S12", "本地生成器", "三条输入的解析、候选数、spacer 数与 NGS 引物状态", "/Users/kmaycial/Downloads/agent/TFM Project/src/tfm_pe/generation/pridict2/", "HEK3 765/5；EMX1 765/5；HEK4 1377/9；均 status=ok、无 errors"],
];
sources.getRange("A2:E2").format = {
  fill: "#D9E2F3",
  font: { bold: true, color: "#17365D", size: 10 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  borders: { preset: "outside", style: "thin", color: "#9FBAD0" },
};
sources.getRange("A3:E14").format = {
  font: { color: "#1F2937", size: 10 },
  verticalAlignment: "top",
  wrapText: true,
  borders: {
    insideHorizontal: { style: "thin", color: "#D9E2F3" },
    bottom: { style: "thin", color: "#B4C6E7" },
  },
};
sources.getRange("A2:E2").format.rowHeight = 30;
sources.getRange("A3:E14").format.rowHeight = 48;
sources.getRange("A1:A14").format.columnWidth = 9;
sources.getRange("B1:B14").format.columnWidth = 18;
sources.getRange("C1:C14").format.columnWidth = 34;
sources.getRange("D1:D14").format.columnWidth = 78;
sources.getRange("E1:E14").format.columnWidth = 46;

const taskInspect = await workbook.inspect({
  kind: "region",
  sheetId: "PE2_Tasks",
  range: "A1:G4",
  maxChars: 16000,
});
const selectionInspect = await workbook.inspect({
  kind: "region,formula",
  sheetId: "Target_Selection",
  range: "A1:N20",
  maxChars: 24000,
  options: { maxResults: 100 },
});
const sourcesInspect = await workbook.inspect({
  kind: "region",
  sheetId: "Sources",
  range: "A1:E14",
  maxChars: 18000,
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
  taskInspect,
  selectionInspect,
  sourcesInspect,
  formulaErrorInspect,
}, null, 2));
