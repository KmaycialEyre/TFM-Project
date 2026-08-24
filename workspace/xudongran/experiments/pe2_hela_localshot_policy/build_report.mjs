import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [inputJson, outputXlsx, previewDir] = process.argv.slice(2);
if (!inputJson || !outputXlsx || !previewDir) {
  throw new Error("usage: node build_report.mjs REPORT_DATA.json OUTPUT.xlsx PREVIEW_DIR");
}

const report = JSON.parse(await fs.readFile(inputJson, "utf8"));
const workbook = Workbook.create();

const sheets = [
  ["Summary", report.summary],
  ["Validation", report.validation],
  ["Shortlist", report.shortlist],
  ["Oligos", report.oligos],
  ["Top10", report.top10],
  ["Primers", report.primers],
  ["RetrievalQC", report.retrievalQc],
  ["InputTasks", report.inputTasks],
];

const percentNames = new Set([
  "top_score",
  "bottom_score",
  "predicted_efficiency",
  "spearman",
  "kendall_tau",
  "locus_mean_spearman",
  "mae",
  "rmse",
  "prediction_min",
  "prediction_max",
]);
const integerNames = new Set([
  "source_task_row",
  "candidate_count",
  "unique_spacers",
  "rank",
  "shortlist_order",
  "pbs_length",
  "rt_overhang_length",
  "rtt_length",
  "rows",
  "loci",
  "k",
  "context_budget",
  "hela_shots",
  "source_floor",
  "source_query",
  "source_shot_xy",
]);
const longTextNames = new Set([
  "editseq",
  "design_id",
  "pegrna",
  "extension",
  "spacer_oligo_forward",
  "spacer_oligo_reverse",
  "extension_oligo_forward",
  "extension_oligo_reverse",
  "value",
  "metric",
  "request_id",
  "primer_set_id",
  "left_primer",
  "right_primer",
]);

function excelColumn(index) {
  let value = index + 1;
  let result = "";
  while (value > 0) {
    value -= 1;
    result = String.fromCharCode(65 + (value % 26)) + result;
    value = Math.floor(value / 26);
  }
  return result;
}

for (let sheetIndex = 0; sheetIndex < sheets.length; sheetIndex += 1) {
  const [name, rows] = sheets[sheetIndex];
  if (!Array.isArray(rows) || rows.length === 0) {
    throw new Error(`${name} has no report rows`);
  }
  const headers = Object.keys(rows[0]);
  const values = [headers, ...rows.map((row) => headers.map((key) => row[key] ?? null))];
  const sheet = workbook.worksheets.add(name);
  sheet.showGridLines = false;
  const endColumn = excelColumn(headers.length - 1);
  const range = sheet.getRange(`A1:${endColumn}${values.length}`);
  range.values = values;
  const table = sheet.tables.add(`A1:${endColumn}${values.length}`, true, `${name}Table`);
  table.style = "TableStyleMedium2";
  sheet.freezePanes.freezeRows(1);
  sheet.getRange(`A1:${endColumn}1`).format = {
    fill: "#1F4E78",
    font: { bold: true, color: "#FFFFFF" },
    wrapText: true,
    verticalAlignment: "center",
  };
  sheet.getRange(`A1:${endColumn}1`).format.rowHeight = 32;
  for (let column = 0; column < headers.length; column += 1) {
    const header = headers[column];
    const body = sheet.getRangeByIndexes(1, column, Math.max(rows.length, 1), 1);
    if (percentNames.has(header)) body.format.numberFormat = "0.0000";
    if (integerNames.has(header)) body.format.numberFormat = "0";
    let width = Math.min(28, Math.max(11, header.length + 2));
    if (longTextNames.has(header)) width = header === "editseq" ? 60 : 42;
    if (["spacer", "pbs", "rtt"].includes(header)) width = 24;
    sheet.getRangeByIndexes(0, column, values.length, 1).format.columnWidth = width;
  }
  const bodyRange = sheet.getRangeByIndexes(1, 0, rows.length, headers.length);
  bodyRange.format.wrapText = true;
  bodyRange.format.verticalAlignment = "center";
  bodyRange.format.autofitRows();
  if (name === "Validation") {
    const selectedColumn = headers.indexOf("selected");
    if (selectedColumn >= 0) {
      sheet
        .getRangeByIndexes(1, selectedColumn, rows.length, 1)
        .conditionalFormats.add("cellIs", {
          operator: "equal",
          formula: 1,
          format: { fill: "#C6EFCE", font: { bold: true, color: "#006100" } },
        });
    }
  }
}

await fs.mkdir(previewDir, { recursive: true });
const summaryCheck = await workbook.inspect({
  kind: "table",
  sheetId: "Summary",
  range: "A1:R5",
  include: "values,formulas",
  tableMaxRows: 5,
  tableMaxCols: 18,
  maxChars: 6000,
});
console.log(summaryCheck.ndjson);
const errorScan = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errorScan.ndjson);
for (const [name] of sheets) {
  const preview = await workbook.render({
    sheetName: name,
    autoCrop: "all",
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    `${previewDir}/${name}.png`,
    new Uint8Array(await preview.arrayBuffer()),
  );
}
await fs.mkdir(path.dirname(outputXlsx), { recursive: true });
const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputXlsx);
console.log(JSON.stringify({ outputXlsx, previewDir, sheets: sheets.map(([name]) => name) }));
