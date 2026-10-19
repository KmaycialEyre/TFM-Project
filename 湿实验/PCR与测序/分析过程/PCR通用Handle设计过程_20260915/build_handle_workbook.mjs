import { repositoryRoot } from "../../../../code/scripts/repository_root.mjs";
import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const processDir = `${repositoryRoot(import.meta.url)}/湿实验/PCR与测序/分析过程/PCR通用Handle设计过程_20260915`;
const outputDir = `${repositoryRoot(import.meta.url)}/湿实验/PCR与测序/交付文件/PCR通用Handle设计_20260915`;
const qaDir = path.join(processDir, "工作簿核验");
const outputPath = path.join(outputDir, "PCR通用Handle引物与混样方案_20260915.xlsx");
const release = JSON.parse(await fs.readFile(path.join(processDir, "handle_release.json"), "utf8"));

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(qaDir, { recursive: true });

const wb = Workbook.create();
const orderSheet = wb.worksheets.add("订购序列8");
const handleSheet = wb.worksheets.add("通用Handle2");
const pcrSheet = wb.worksheets.add("PCR混样20");
const librarySheet = wb.worksheets.add("送样库15");
const noteSheet = wb.worksheets.add("核对说明");

const fontFamily = "Arial";
const headerFill = "#1F4E78";
const subFill = "#D9EAF7";
const borderColor = "#C9D2DB";

function styleHeader(sheet, address) {
  const range = sheet.getRange(address);
  range.format = {
    fill: headerFill,
    font: { name: fontFamily, bold: true, color: "#FFFFFF" },
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: borderColor },
  };
}

function styleBody(sheet, address) {
  const range = sheet.getRange(address);
  range.format.font = { name: fontFamily, size: 10 };
  range.format.verticalAlignment = "center";
  range.format.wrapText = true;
  range.format.borders = { preset: "all", style: "thin", color: borderColor };
}

function setWidths(sheet, widths) {
  for (const [address, width] of Object.entries(widths)) {
    sheet.getRange(address).format.columnWidth = width;
  }
}

// 1) The only eight unique oligos to order.
const orderHeaders = [
  "引物ID", "位点", "方向", "Universal handle (5′→3′)", "间隔序列",
  "基因特异核心 (5′→3′)", "完整订购序列 (5′→3′)", "总长度(nt)",
  "核心Tm(°C)", "核心GC(%)", "基因组扩增区(bp)", "PCR1完成产物(bp)",
  "纯化", "计算核对"
];
orderSheet.getRange("A1:N1").values = [orderHeaders];
const orderValues = release.oligos.map((item) => [
  item.primer_id,
  item.locus,
  item.direction,
  item.universal_handle,
  item.spacer,
  item.genomic_core,
  null,
  null,
  item.core_Tm_C,
  item.core_GC_percent,
  release.loci[item.locus].genomic_product_length_bp,
  release.loci[item.locus].PCR1_complete_product_length_bp,
  item.purification,
  "通过；真实gDNA小试待做",
]);
orderSheet.getRange(`A2:N${orderValues.length + 1}`).values = orderValues;
for (let row = 2; row <= orderValues.length + 1; row += 1) {
  orderSheet.getRange(`G${row}`).formulas = [[`=D${row}&E${row}&F${row}`]];
  orderSheet.getRange(`H${row}`).formulas = [[`=LEN(G${row})`]];
}
orderSheet.getRange("I2:J9").format.numberFormat = "0.00";
styleHeader(orderSheet, "A1:N1");
styleBody(orderSheet, "A2:N9");
orderSheet.freezePanes.freezeRows(1);
orderSheet.tables.add("A1:N9", true, "OrderOligos8");
setWidths(orderSheet, {
  "A:A": 16, "B:B": 11, "C:C": 8, "D:D": 38, "E:E": 10,
  "F:F": 30, "G:G": 62, "H:H": 12, "I:J": 13, "K:L": 15,
  "M:M": 10, "N:N": 22,
});

// 2) Handle-only primers used as PCR2 binding regions.
const handleHeaders = ["Handle引物ID", "序列 (5′→3′)", "长度(nt)", "描述性Tm(°C)", "GC(%)", "用途", "计算核对"];
handleSheet.getRange("A1:G1").values = [handleHeaders];
const handleValues = release.handles.map((item) => [
  item.handle_id,
  item.sequence_5to3,
  item.length_nt,
  item.Tm_C_descriptive,
  item.GC_percent,
  "PCR2通用退火区；生工在其5′外侧加入外部index与上机接头",
  "通过；PCR2条件由生工流程确定",
]);
handleSheet.getRange("A2:G3").values = handleValues;
handleSheet.getRange("D2:E3").format.numberFormat = "0.00";
handleSheet.getRange("A6:B12").values = [
  ["关键项", "结论"],
  ["PCR1引物结构", "5′ universal handle +（HEK3_R为AC spacer）+ 3′ gene-specific core"],
  ["PCR2引物", "生工可使用含上述handle退火区的index/adapter引物；handle本身也可单独作为扩增引物"],
  ["组别识别", "不使用inline barcode；由生工给15个文库分配唯一外部index"],
  ["位点识别", "每个文库含4个位点，测序后按参考坐标比对区分"],
  ["混样时点", "4个位点先分别PCR1、纯化和定量，再在同一组别和同一生物学重复内等摩尔混合"],
  ["禁止操作", "不要将4对gene-specific引物直接在同一gDNA反应中做多重PCR；不要在加index前混合5个组别"],
];
styleHeader(handleSheet, "A1:G1");
styleBody(handleSheet, "A2:G3");
styleHeader(handleSheet, "A6:B6");
styleBody(handleSheet, "A7:B12");
handleSheet.freezePanes.freezeRows(1);
handleSheet.tables.add("A1:G3", true, "UniversalHandles2");
setWidths(handleSheet, { "A:A": 18, "B:B": 42, "C:E": 14, "F:G": 40 });

// 3) Twenty PCR1 definitions per biological replicate.
const pcrHeaders = [
  "组别", "效率层级", "位点", "实际合成名称", "原始rank", "预测效率",
  "Forward引物ID", "Reverse引物ID", "基因组扩增区(bp)", "PCR1完成产物(bp)",
  "适用重复", "混样规则"
];
pcrSheet.getRange("A1:L1").values = [pcrHeaders];
const pcrValues = release.PCR1_map_20_per_biorep.map((item) => [
  item.group,
  item.level,
  item.locus,
  item.synthesis_name,
  item.original_rank,
  item.predicted_efficiency,
  item.forward_primer_id,
  item.reverse_primer_id,
  item.genomic_product_length_bp,
  item.PCR1_complete_product_length_bp,
  item.repeated_in_bioreps,
  item.pooling_instruction,
]);
pcrSheet.getRange("A2:L21").values = pcrValues;
pcrSheet.getRange("F2:F21").format.numberFormat = "0.0000";
styleHeader(pcrSheet, "A1:L1");
styleBody(pcrSheet, "A2:L21");
pcrSheet.freezePanes.freezeRows(1);
pcrSheet.tables.add("A1:L21", true, "PCR1Map20");
setWidths(pcrSheet, {
  "A:B": 12, "C:C": 11, "D:D": 34, "E:F": 13, "G:H": 18,
  "I:J": 16, "K:K": 15, "L:L": 42,
});

// 4) Fifteen final libraries after group-wise locus pooling.
const libraryHeaders = [
  "文库ID", "生物学重复", "组别", "效率层级", "混合位点", "成分数",
  "外部index", "read pairs额度", "理论每位点read pairs", "识别逻辑"
];
librarySheet.getRange("A1:J1").values = [libraryHeaders];
const libraryValues = release.libraries_15.map((item) => [
  item.library_id,
  item.biorep,
  item.group,
  item.level,
  item.pooled_loci,
  item.pool_component_count,
  item.external_index,
  item.read_pairs_budget,
  null,
  item.identity_logic,
]);
librarySheet.getRange("A2:J16").values = libraryValues;
for (let row = 2; row <= 16; row += 1) {
  librarySheet.getRange(`I${row}`).formulas = [[`=H${row}/F${row}`]];
}
librarySheet.getRange("H2:I16").format.numberFormat = "0";
styleHeader(librarySheet, "A1:J1");
styleBody(librarySheet, "A2:J16");
librarySheet.freezePanes.freezeRows(1);
librarySheet.tables.add("A1:J16", true, "FinalLibraries15");
setWidths(librarySheet, {
  "A:A": 18, "B:D": 13, "E:E": 34, "F:F": 10, "G:G": 28,
  "H:I": 18, "J:J": 42,
});

// 5) Evidence boundaries and release notes.
noteSheet.getRange("A1:C1").values = [["核对项目", "结论", "含义/证据边界"]];
const noteRows = [
  ["最终唯一订购引物", 8, "4个位点×正反向；同一对在5组和3次重复中复用"],
  ["PCR1反应", 60, "4位点×5组×3生物学重复"],
  ["最终送测文库", 15, "5组×3生物学重复；每库含4个位点"],
  ["inline barcode", "无", "组别由外部index区分，位点由基因组坐标区分"],
  ["扩增区长度", "203–220 bp", "指不含handle/spacer的基因组区段；覆盖programmed edit"],
  ["PCR1完整产物", "270–287 bp", "指含两端handle及HEK3_R的2 nt spacer；不含公司PCR2外加接头"],
  ["HEK3选择", "保留旧核心，R端加AC spacer", "新短候选Primer-BLAST出现2191 bp chr1潜在产物；未采用"],
  ["序列合法性", "PASS", "8条完整序列仅含A/C/G/T，长度52–58 nt"],
  ["全长结构筛选", "PASS_COMPUTATIONAL_ONLY", "Primer3 60 nt窗口 + ViennaRNA DNA Mathews2004；不能替代gDNA小试"],
  ["核心特异性", "保存结果仅报告目标产物", "4对3′ genomic core未改变；特异性结论受参考基因组与检索参数限制"],
  ["等摩尔混样", "PCR1纯化定量后执行", "同一组和同一重复内混合4个位点；按分子数校正，避免等体积偏差"],
  ["HEK3分析剪切", "去除完整R引物", "reverse端必须同时去除handle、AC spacer和genomic core"],
  ["湿实验状态", "PILOT_PENDING", "上机前仍需验证单一主带、阴性对照、产量和混样后位点均衡"],
];
noteSheet.getRange(`A2:C${noteRows.length + 1}`).values = noteRows;
const sourceStart = noteRows.length + 4;
noteSheet.getRange(`A${sourceStart}:C${sourceStart}`).values = [["来源", "地址/文件", "用于支持"]];
const sourceRows = release.references.map((item) => [
  item.name,
  item.url ?? item.local_file,
  item.use,
]);
noteSheet.getRange(`A${sourceStart + 1}:C${sourceStart + sourceRows.length}`).values = sourceRows;
const limitStart = sourceStart + sourceRows.length + 3;
noteSheet.getRange(`A${limitStart}:C${limitStart}`).values = [["局限/操作红线", "内容", "状态"]];
const limitRows = release.limitations.map((item) => ["注意", item, "必须遵守"]);
noteSheet.getRange(`A${limitStart + 1}:C${limitStart + limitRows.length}`).values = limitRows;
styleHeader(noteSheet, "A1:C1");
styleBody(noteSheet, `A2:C${noteRows.length + 1}`);
styleHeader(noteSheet, `A${sourceStart}:C${sourceStart}`);
styleBody(noteSheet, `A${sourceStart + 1}:C${sourceStart + sourceRows.length}`);
styleHeader(noteSheet, `A${limitStart}:C${limitStart}`);
styleBody(noteSheet, `A${limitStart + 1}:C${limitStart + limitRows.length}`);
noteSheet.freezePanes.freezeRows(1);
setWidths(noteSheet, { "A:A": 28, "B:B": 72, "C:C": 58 });

for (const sheet of [orderSheet, handleSheet, pcrSheet, librarySheet, noteSheet]) {
  sheet.showGridLines = false;
  const used = sheet.getUsedRange();
  if (used) used.format.autofitRows();
}

const exported = await SpreadsheetFile.exportXlsx(wb);
await exported.save(outputPath);

// Re-import and validate the actual exported workbook.
const imported = await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const sheetNames = imported.worksheets.items.map((sheet) => sheet.name);
if (sheetNames.join("|") !== "订购序列8|通用Handle2|PCR混样20|送样库15|核对说明") {
  throw new Error(`Unexpected sheet order: ${sheetNames.join("|")}`);
}
const orderRange = imported.worksheets.getItem("订购序列8").getRange("A1:N9");
const orderValuesCheck = orderRange.values;
const exportedSequences = orderValuesCheck.slice(1).map((row) => row[6]);
const expectedSequences = release.oligos.map((item) => item.order_sequence_5to3);
if (JSON.stringify(exportedSequences) !== JSON.stringify(expectedSequences)) {
  throw new Error("Exported order sequences do not match release manifest");
}
const formulaInspect = await imported.inspect({
  kind: "formula",
  sheetId: "订购序列8",
  range: "G2:H9",
  maxChars: 12000,
  options: { maxResults: 40 },
});
const errorInspect = await imported.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 50 },
  maxChars: 12000,
});
const formulaText = formulaInspect.ndjson ?? String(formulaInspect);
const errorText = errorInspect.ndjson ?? String(errorInspect);
if (errorText.includes("#REF!") || errorText.includes("#DIV/0!") || errorText.includes("#VALUE!") || errorText.includes("#NAME?") || errorText.includes("#N/A")) {
  throw new Error(`Formula error found: ${errorText}`);
}

const renders = [];
for (const sheetName of sheetNames) {
  const preview = await imported.render({ sheetName, autoCrop: "all", scale: 0.8, format: "png" });
  const renderPath = path.join(qaDir, `${sheetName}.png`);
  await fs.writeFile(renderPath, new Uint8Array(await preview.arrayBuffer()));
  renders.push(renderPath);
}

const validation = {
  outputPath,
  workbookSizeBytes: (await fs.stat(outputPath)).size,
  sheets: sheetNames,
  orderSequenceCount: exportedSequences.length,
  allOrderSequencesMatchManifest: true,
  orderSequenceLengths: exportedSequences.map((sequence) => sequence.length),
  formulaInspection: formulaText,
  formulaErrorSearch: errorText,
  renders,
};
await fs.writeFile(path.join(qaDir, "workbook_validation.json"), `${JSON.stringify(validation, null, 2)}\n`);
process.stdout.write(`${JSON.stringify(validation, null, 2)}\n`);
