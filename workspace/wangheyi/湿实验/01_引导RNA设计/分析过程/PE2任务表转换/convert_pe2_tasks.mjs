import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outputDir = path.resolve("workspace/wangheyi/湿实验/01_引导RNA设计/交付文件/设计任务_20260821");
const previewPath = path.resolve("workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/PE2任务表转换/preview.png");
const outputPath = path.join(outputDir, "pe2_generator_tasks_filled.xlsx");

const rows = [
  [
    "editseq",
    "pbs_lengths",
    "rt_overhang_lengths",
    "max_edit_distance",
    "max_edit_length",
    "include_nicking",
    "include_ngs_primers",
  ],
  [
    "CGATGGATGTGGCGCAGGTAGCGCGCCCACTGCAAGGCCCGGCGCACGGTGGCGGGGTCCCAGGTGCTGACGTAGGTAGTGCTTGAGACCGCCAGAAGCTCGGAAAAGCGATCC(A/C)GGTGCTGCAGAAGGGATTCCATGAGGTGCGCGAAGGCCCTACTTCCGCTTTCACCTTGGAGACGGCGACTCTCTGCGTACTGATTGGAACATCCGCGAAATGATACGCCTCTCTGCAATGCTATTGGTCGAAATGCATGTCAATCTCCCAGCGTCT",
    "7-15",
    "3-19",
    25,
    40,
    "false",
    "true",
  ],
  [
    "TCACAAACAAGACAGGGAACTGGCAGGCACCGAGGCATCTCTGCACCGAGGTGAAACAAGCTGCCATTTCATTACAGGCAAAGCTGAGCAAAAGTAGATATTACAAGACCAGCATGTACTCACCTCTCATGAAGCACTGTGGGTACGAAGGAAATGACTCAAATATGCTGTCTGAAGCC(A/T)TCGCTTCCTCCTGAAAATGCACCCTCTTCTGAAGGCGGGGGACTCAATGATTTCTTTTACCTTCGGAGCGAAAACCAAGACAGGTCACTGTTTCAGCCTCACCCCTCTAGCCCTACATCT",
    "7-15",
    "3-19",
    25,
    40,
    "false",
    "true",
  ],
  [
    "CACAACAGCTTCATGTCAGCCAAGGCCACAAACACCATGTACCACACATGTGAACGGACAGATTGACATGTTAAAAACACAACATCAGTGCATGTTGGGGATTCCTGGTGCCAGAA(A/G)CAGGGGTGACGGGAGGGCAGAACTAGTCCTTAGCAGCTTCCTCCTCCTTTATTTTAGCTGAAGGGAAATAAAAGGAAAAGTCACTCTGGGGAACACGCCCGGTGTCACGCCACTTGACAGGCGAGTAACAGACATGGACCATCAGGAAACATTAACGT",
    "7-15",
    "3-19",
    25,
    40,
    "false",
    "true",
  ],
  [
    "ACTTGGTGCCAAATTCTTCTCCCCTGGGAAGCATCCCTGGACACTTCCCAAAGGACCCCAGTCACTCCAGCCTGTTGGCTGCCGCTCACTTTGATGTCTGCAGGCCAGA(T/G)GAGGGCTCCAGATGGCACATTGTCAGAGGGACACACTGTGGCCCCTGTGCCCAGCCCTGGGCTCTCTGTACATGAAGCAACTCCAGTCCCAAATATGTAGCTGTTTGGGAGGTCAGAAATAGGGGGTCCAGGAGCAAACTCCCCCCACCCCCTTTCCAAAGCCCATTCCCTCTTT",
    "7-15",
    "3-19",
    25,
    40,
    "false",
    "true",
  ],
];

const workbook = Workbook.create();
const sheet = workbook.worksheets.add("PE2_Tasks");

sheet.getRange("A1:G5").values = rows;
const table = sheet.tables.add("A1:G5", true, "PE2GeneratorTasks");
table.style = "TableStyleMedium2";
table.showFilterButton = true;

sheet.showGridLines = false;
sheet.freezePanes.freezeRows(1);

const header = sheet.getRange("A1:G1");
header.format = {
  fill: "#0F766E",
  font: { bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "outside", style: "medium", color: "#0B5F59" },
};
header.format.rowHeightPx = 44;

const data = sheet.getRange("A2:G5");
data.format.verticalAlignment = "center";
data.format.borders = {
  insideHorizontal: { style: "thin", color: "#D7E3E1" },
  bottom: { style: "thin", color: "#D7E3E1" },
};
data.format.rowHeightPx = 88;

sheet.getRange("A2:A5").format.numberFormat = "@";
sheet.getRange("A2:A5").format.wrapText = true;
sheet.getRange("A2:A5").format.horizontalAlignment = "left";
sheet.getRange("B2:C5").format.numberFormat = "@";
sheet.getRange("B2:G5").format.horizontalAlignment = "center";
sheet.getRange("D2:E5").format.numberFormat = "0";
sheet.getRange("F2:G5").format.numberFormat = "@";

sheet.getRange("A1:A5").format.columnWidthPx = 720;
sheet.getRange("B1:B5").format.columnWidthPx = 135;
sheet.getRange("C1:C5").format.columnWidthPx = 175;
sheet.getRange("D1:D5").format.columnWidthPx = 155;
sheet.getRange("E1:E5").format.columnWidthPx = 145;
sheet.getRange("F1:F5").format.columnWidthPx = 145;
sheet.getRange("G1:G5").format.columnWidthPx = 175;

const contentCheck = await workbook.inspect({
  kind: "table",
  range: "PE2_Tasks!A1:G5",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 8,
  tableMaxCellChars: 120,
  maxChars: 8000,
});

const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
  maxChars: 3000,
});

const preview = await workbook.render({
  sheetName: "PE2_Tasks",
  range: "A1:G5",
  scale: 1,
  format: "png",
});
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));

await fs.mkdir(outputDir, { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

const exportedBlob = await FileBlob.load(outputPath);
const exportedWorkbook = await SpreadsheetFile.importXlsx(exportedBlob);
const exportedCheck = await exportedWorkbook.inspect({
  kind: "table",
  range: "PE2_Tasks!A1:G5",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 8,
  tableMaxCellChars: 120,
  maxChars: 8000,
});

console.log(JSON.stringify({
  outputPath,
  previewPath,
  contentCheck: contentCheck.ndjson,
  formulaErrors: formulaErrors.ndjson,
  exportedCheck: exportedCheck.ndjson,
}, null, 2));
