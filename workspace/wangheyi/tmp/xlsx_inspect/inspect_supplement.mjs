import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "../pdfs/s41587-026-03261-7/supplementary_tables_3_5.xlsx";
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const overview = await workbook.inspect({
  kind: "workbook,sheet,table",
  include: "id,name",
  maxChars: 12000,
  tableMaxRows: 8,
  tableMaxCols: 12,
  tableMaxCellChars: 100,
});
console.log("OVERVIEW");
console.log(overview.ndjson);

for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange(true);
  const address = used?.address ?? used?.getAddress?.() ?? null;
  console.log(`SHEET\t${sheet.name}\t${address}`);
  const region = await workbook.inspect({
    kind: "region",
    sheetId: sheet.name,
    range: address ?? "A1:Z20",
    maxChars: 12000,
    tableMaxRows: 10,
    tableMaxCols: 20,
    tableMaxCellChars: 120,
  });
  console.log(region.ndjson);
}
