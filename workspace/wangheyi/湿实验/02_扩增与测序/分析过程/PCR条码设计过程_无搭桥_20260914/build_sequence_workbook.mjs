import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = path.resolve("../../../../../..");
const releaseDir = path.join(root, "workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_无搭桥_20260914");
const processDir = path.join(root, "workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_无搭桥_20260914");
const qaDir = path.join(processDir, "工作簿核验");
const manifestPath = path.join(processDir, "design_release_no_bridge.json");
const manifest = JSON.parse(await fs.readFile(manifestPath, "utf8"));
await fs.mkdir(qaDir, { recursive: true });

assert.equal(manifest.validation.status, "PASS_COMPUTATIONAL_ONLY");
assert.equal(manifest.oligos.length, 40);
assert.equal(manifest.pair_metrics.length, 20);

const oligos = new Map(manifest.oligos.map(o => [o.oligo_id, o]));
const workbook = Workbook.create();
const sheet = workbook.worksheets.add("合法引物对20");
const headers = [
  "引物对ID",
  "位点",
  "Barcode ID",
  "Forward完整订购序列 5′→3′（barcode+核心；无bridge）",
  "Reverse完整订购序列 5′→3′（barcode+核心；无bridge）",
  "F长度(nt)",
  "R长度(nt)",
  "PCR产物长度(bp，含双端barcode；无bridge)",
];
sheet.getRange("A1:H1").values = [headers];

const rows = [];
for (const locus of manifest.loci) {
  for (let i = 1; i <= 5; i++) {
    const barcodeId = `BC${i}`;
    const forward = oligos.get(`${locus}_${barcodeId}_F`);
    const reverse = oligos.get(`${locus}_${barcodeId}_R`);
    assert.ok(forward && reverse);
    rows.push([
      `${locus}_${barcodeId}`,
      locus,
      barcodeId,
      forward.sequence,
      reverse.sequence,
      null,
      null,
      manifest.references[locus].customer_pcr_product_length,
    ]);
  }
}
sheet.getRange("A2:H21").values = rows;
sheet.getRange("F2").formulas = [["=LEN(D2)"]];
sheet.getRange("F2:F21").fillDown();
sheet.getRange("G2").formulas = [["=LEN(E2)"]];
sheet.getRange("G2:G21").fillDown();
const widthsPx = [120, 70, 80, 360, 380, 75, 75, 250];
for (let i = 0; i < widthsPx.length; i++) {
  const col = String.fromCharCode(65 + i);
  sheet.getRange(`${col}1:${col}21`).format.columnWidthPx = widthsPx[i];
}

const allSequences = [];
for (let i = 0; i < rows.length; i++) {
  const row = i + 2;
  const locus = sheet.getRange(`B${row}`).values[0][0];
  const barcodeId = sheet.getRange(`C${row}`).values[0][0];
  const f = sheet.getRange(`D${row}`).values[0][0];
  const r = sheet.getRange(`E${row}`).values[0][0];
  const flen = sheet.getRange(`F${row}`).values[0][0];
  const rlen = sheet.getRange(`G${row}`).values[0][0];
  const productLength = sheet.getRange(`H${row}`).values[0][0];
  for (const sequence of [f, r]) {
    assert.match(sequence, /^[ACGT]+$/);
    assert.ok(!sequence.includes("ACACTCTTTCCCTACACGACGCTCTTCCGATCT"));
    assert.ok(!sequence.includes("GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCT"));
    allSequences.push(sequence);
  }
  assert.equal(f, oligos.get(`${locus}_${barcodeId}_F`).sequence);
  assert.equal(r, oligos.get(`${locus}_${barcodeId}_R`).sequence);
  assert.equal(flen, f.length);
  assert.equal(rlen, r.length);
  assert.equal(productLength, manifest.references[locus].product_length + 16);
}
assert.equal(rows.length, 20);
assert.equal(allSequences.length, 40);
assert.equal(new Set(allSequences).size, 40);
assert.equal(Math.min(...allSequences.map(x => x.length)), 27);
assert.equal(Math.max(...allSequences.map(x => x.length)), 33);

const errorScan = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!",
  options: { useRegex: true, maxResults: 100 },
  maxChars: 2000,
});
await fs.writeFile(path.join(qaDir, "sequence_workbook_formula_error_scan.ndjson"), errorScan.ndjson ?? JSON.stringify(errorScan));

const outputPath = path.join(releaseDir, "PCR合法引物对_无搭桥_含产物长度_20260914.xlsx");
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);

const imported = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const importedSheet = imported.worksheets.getItem("合法引物对20");
for (let i = 0; i < rows.length; i++) {
  const row = i + 2;
  assert.equal(importedSheet.getRange(`D${row}`).values[0][0], rows[i][3]);
  assert.equal(importedSheet.getRange(`E${row}`).values[0][0], rows[i][4]);
  assert.equal(importedSheet.getRange(`H${row}`).values[0][0], rows[i][7]);
}
const preview = await imported.render({ sheetName: "合法引物对20", range: "A1:H21", scale: 0.8, format: "png" });
await fs.writeFile(path.join(qaDir, "合法引物对20_导出核对.png"), new Uint8Array(await preview.arrayBuffer()));
await fs.writeFile(path.join(qaDir, "sequence_workbook_validation.json"), JSON.stringify({
  status: "PASS",
  primer_pairs_checked: 20,
  legal_DNA_sequences_checked: 40,
  unique_sequences: 40,
  length_nt_range: [27, 33],
  PCR_product_length_bp_values: [...new Set(rows.map(row => row[7]))].sort((a, b) => a - b),
  supplier_bridge_sequences_present: false,
  exported_values_reimported_and_checked: true,
}, null, 2));

console.log(JSON.stringify({
  status: "PASS",
  outputPath,
  primerPairs: 20,
  legalSequences: 40,
  PCRProductLengthsBp: [...new Set(rows.map(row => row[7]))].sort((a, b) => a - b),
}, null, 2));
