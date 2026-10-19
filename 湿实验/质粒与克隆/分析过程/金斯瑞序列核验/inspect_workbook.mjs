import { repositoryRoot } from "../../../../code/scripts/repository_root.mjs";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const workbookPath = `${repositoryRoot(import.meta.url)}/湿实验/引导RNA设计/交付文件/最终16条梯度方案_20260823/TFM_HeLa_PE2_final_pegRNA_gradient16.xlsx`;
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));

for (const request of [
  { kind: "sheet", include: "id,name", maxChars: 5000 },
  {
    kind: "table",
    range: "'最终16条'!A1:Z25",
    include: "values,formulas",
    tableMaxRows: 25,
    tableMaxCols: 26,
    tableMaxCellChars: 180,
    maxChars: 20000,
  },
  {
    kind: "table",
    range: "'克隆与全长序列'!A1:Z22",
    include: "values,formulas",
    tableMaxRows: 22,
    tableMaxCols: 26,
    tableMaxCellChars: 220,
    maxChars: 30000,
  },
]) {
  const result = await workbook.inspect(request);
  console.log(result.ndjson);
}
