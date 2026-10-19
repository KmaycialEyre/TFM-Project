import { repositoryRoot } from "../../../../code/scripts/repository_root.mjs";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const inputPath = `${repositoryRoot(import.meta.url)}/湿实验/引导RNA设计/交付文件/第一轮替换筛选_20260821/pe2_generator_tasks_runx1_replacement_screen.xlsx`;
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));

for (const [sheetId, range] of [
  ["PE2_Tasks", "A1:G4"],
  ["Target_Selection", "A5:N8"],
  ["Sources", "A1:E12"],
]) {
  const result = await workbook.inspect({
    kind: "table",
    sheetId,
    range,
    include: "values,formulas",
    tableMaxRows: 20,
    tableMaxCols: 16,
    tableMaxCellChars: 500,
    maxChars: 24000,
  });
  console.log(result.ndjson);
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "formula error scan",
  maxChars: 4000,
});
console.log(errors.ndjson);
