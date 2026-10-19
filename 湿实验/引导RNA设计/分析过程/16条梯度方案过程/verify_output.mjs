import { repositoryRoot } from "../../../../code/scripts/repository_root.mjs";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const outputPath = `${repositoryRoot(import.meta.url)}/湿实验/引导RNA设计/交付文件/最终16条梯度方案_20260823/TFM_HeLa_PE2_final_pegRNA_gradient16.xlsx`;
const input = await FileBlob.load(outputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const sheets = await workbook.inspect({ kind: "sheet", include: "id,name", maxChars: 5000 });
const finalRows = await workbook.inspect({
  kind: "table",
  range: "最终16条!A9:R25",
  include: "values,formulas",
  tableMaxRows: 18,
  tableMaxCols: 18,
  maxChars: 8000,
});
const manifestRows = await workbook.inspect({
  kind: "table",
  range: "实验记录模板!A4:O55",
  include: "values,formulas",
  tableMaxRows: 55,
  tableMaxCols: 4,
  maxChars: 6000,
});
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "exported workbook formula error scan",
});
console.log(`SHEETS\n${sheets.ndjson}`);
console.log(`FINAL_ROWS\n${finalRows.ndjson}`);
console.log(`MANIFEST\n${manifestRows.ndjson}`);
console.log(`ERRORS\n${errors.ndjson}`);

