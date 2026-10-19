import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = "../sra_metadata/deepprime_mmc1/Table S1.xlsx";
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const sheets = await workbook.inspect({
  kind: "sheet",
  include: "id,name",
  maxChars: 12000,
});
console.log("SHEETS");
console.log(sheets.ndjson);

for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange(true);
  const address = used?.address ?? used?.getAddress?.() ?? "A1:Z20";
  console.log(`SHEET\t${sheet.name}\t${address}`);
  const header = await workbook.inspect({
    kind: "region",
    sheetId: sheet.name,
    range: "A1:AZ8",
    maxChars: 16000,
    tableMaxRows: 8,
    tableMaxCols: 52,
    tableMaxCellChars: 140,
  });
  console.log(header.ndjson);
}
