import { repositoryRoot } from "../../../../code/scripts/repository_root.mjs";
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';

const work = path.dirname(fileURLToPath(import.meta.url));
const root = repositoryRoot(import.meta.url);
const out = path.join(root, '湿实验/PCR与测序/交付文件/PCR条码设计_20260831');
const qaDir = path.join(work, '工作簿核验');
const d = JSON.parse(await fs.readFile(path.join(out, 'design_release.json'), 'utf8'));
await fs.mkdir(qaDir, { recursive: true });
const wb = Workbook.create();
const names = ['开始这里','订购引物40','位点与扩增4','Barcode20','PCR样品60','混样计算60','送样文库12','送样引物60','参考序列8','全长QC40','配对QC20','证据与参数'];
const sheets = Object.fromEntries(names.map(n => [n, wb.worksheets.add(n)]));
const C = { ink:'#17354A', teal:'#0B6E75', pale:'#EAF4F4', blue:'#2356A8', input:'#FFF2CE', light:'#F3F6FA', warning:'#FFF1DA', red:'#FBE8E6', green:'#E4F2E7' };
const allTables = [];
function col(n) { let s=''; for (n++; n; n=Math.floor((n-1)/26)) s=String.fromCharCode(65+(n-1)%26)+s; return s; }
function table(name, headers, rows, widths, height=36) {
  const sh=sheets[name], end=col(headers.length-1), last=rows.length+1;
  sh.showGridLines=false;
  const r=sh.getRange(`A1:${end}${last}`);
  r.values=[headers,...rows];
  r.format.font={name:'Calibri',size:11};
  r.format.verticalAlignment='center';
  r.format.wrapText=true;
  r.format.rowHeight=height;
  sh.tables.add(`A1:${end}${last}`,true,`TFMTable${allTables.length+1}`);
  sh.getRange(`A1:${end}1`).format={fill:C.ink,font:{bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:44};
  widths.forEach((w,i)=>{sh.getRange(`${col(i)}1:${col(i)}${last}`).format.columnWidthPx=w;});
  sh.freezePanes.freezeRows(1); sh.freezePanes.freezeColumns(1);
  allTables.push({name,headers,rows:last,columns:headers.length});
  return sh;
}
function fmt(sh,range,nf) { sh.getRange(range).setNumberFormat(nf); }
function dna(sh,range) { fmt(sh,range,'@'); sh.getRange(range).format.wrapText=false; sh.getRange(range).format.font={name:'Menlo',size:10}; }
function input(sh,range) { sh.getRange(range).format.fill=C.input; sh.getRange(range).format.font={color:C.blue}; }
function setFormulas(sh,column,formulas) { sh.getRange(`${column}2:${column}${formulas.length+1}`).formulas=formulas.map(x=>[x]); }

const order=table('订购引物40',
 ['引物ID','位点','方向','全长(nt)','完整订购DNA序列 5′→3′','生工搭桥 5′→3′','inline barcode 5′→3′','基因组结合核心 5′→3′','核心Tm(°C)','核心GC(%)','Barcode ID','建议纯化与修饰','当前状态'],
 d.oligos.map(o=>[o.oligo_id,o.locus,o.direction,null,null,o.bridge,o.barcode,o.genomic_core,o.genomic_core_Tm_C,o.genomic_core_GC_percent,o.barcode_id,'PAGE；无必需5′修饰',o.qc_status]),
 [150,85,65,75,725,340,130,270,90,90,100,250,240],36);
 setFormulas(order,'E',d.oligos.map((_,i)=>`=F${i+2}&G${i+2}&H${i+2}`));
 setFormulas(order,'D',d.oligos.map((_,i)=>`=LEN(E${i+2})`));
 dna(order,'E2:H41'); fmt(order,'D2:D41','0'); fmt(order,'I2:J41','0.00');
 order.getRange('E2:E41').format.fill=C.pale;

const referenceRows=d.loci.flatMap(locus=>['WT','EDIT'].map(label=>{
 const r=d.references[locus],s=label==='WT'?r.amplicon_WT:r.amplicon_programmed_edit;
 return [`${locus}_${label}`,locus,label,s,null,`${r.chromosome}:${r.amplicon_start}-${r.amplicon_end}`,r.accession,'GRCh38.p14 正链',r.edit_amplicon_position_1,r.programmed_edit_plus];
}));
const reference=table('参考序列8', ['参考ID','位点','等位类型','完整基因组amplicon 5′→3′（不含桥和barcode）','长度(bp)','基因组区间：1-based闭区间','NCBI accession','方向与版本','编辑位置(amplicon 1-based)','正链目标编辑'],referenceRows,[140,85,80,810,80,285,140,165,160,290],100);
setFormulas(reference,'E',referenceRows.map((_,i)=>`=LEN(D${i+2})`));
fmt(reference,'E2:E9','0'); fmt(reference,'I2:I9','0');
fmt(reference,'D2:D9','@');
reference.getRange('D2:D9').format.font={name:'Menlo',size:10};

const locus=table('位点与扩增4',
 ['位点','正链目标编辑','扩增区间(1-based闭区间)','基因组F核心 5′→3′','基因组R核心 5′→3′','F核心Tm(°C)','R核心Tm(°C)','Tm差(°C)','基因组长度(bp)','含barcode/不含桥(bp)','含barcode+桥(bp)','编辑R1周期','编辑R2周期','PE150名义重叠(bp)','编辑在amplicon中(1-based)','编辑距F 3′(bp)','编辑距R 3′(bp)','F结合坐标 5′→3′','R结合坐标 5′→3′','NCBI accession','Primer-BLAST结果','位点注意事项'],
 d.loci.map(g=>{const r=d.references[g];return [g,r.programmed_edit_plus,`${r.chromosome}:${r.amplicon_start}-${r.amplicon_end}`,r.forward,r.reverse,r.Tm_F,r.Tm_R,null,null,null,null,null,null,null,r.edit_amplicon_position_1,r.edit_bases_after_forward_3prime,r.edit_bases_before_reverse_3prime,`${r.forward_genomic_5prime}→${r.forward_genomic_3prime}`,`${r.reverse_genomic_5prime}→${r.reverse_genomic_3prime}`,r.accession,'本轮条件下仅报告真实目标产物',g==='DNMT1'?'R2编辑周期139；优先保留R1高质量证据。核心存在弱5nt末端互补。':g==='EMX1'?'R1编辑周期139；R2周期97。':g==='FANCF'?'原设计T>G等价于正链A>C；TGG→GGG仍为NGG。':'HEK3是位点名；扩增参考与基因组正链一致。'];}),
 [85,285,285,270,260,115,115,90,135,165,155,110,110,165,190,125,125,230,230,135,270,370],65);
for(let i=0;i<4;i++){
 const r=i+2, rr=i*2+2;
 for(const [c,f] of Object.entries({H:`=ABS(F${r}-G${r})`,I:`='参考序列8'!E${rr}`,J:`=I${r}+2*'证据与参数'!C2`,K:`=J${r}+'证据与参数'!C3+'证据与参数'!C4`,L:`=O${r}+'证据与参数'!C2`,M:`=I${r}-O${r}+1+'证据与参数'!C2`,N:`=2*'证据与参数'!C5-J${r}`})) locus.getRange(`${c}${r}`).formulas=[[f]];
}
dna(locus,'D2:E5'); fmt(locus,'F2:H5','0.00'); fmt(locus,'I2:Q5','0');

const barcode=table('Barcode20',
 ['Codebook ID','位点','Barcode ID','F端barcode 5′→3′','R端barcode 5′→3′','长度(nt/端)','GC(每端)','F最小Hamming','R最小Hamming','F最小编辑距离','R最小编辑距离','逐周期碱基比例（等摩尔时）','匹配规则'],
 d.codebook.map(b=>[b.codebook_id,b.locus,b.barcode_id,b.F_tag_5to3,b.R_tag_5to3,8,0.5,b.F_min_Hamming,b.R_min_Hamming,b.F_min_Levenshtein,b.R_min_Levenshtein,'前8周期每种碱基20–40%','双端必须命中同一行；默认零错配']),
 [160,85,100,170,170,110,110,135,135,145,145,280,300],38);
dna(barcode,'D2:E21');fmt(barcode,'F2:F21','0');fmt(barcode,'G2:G21','0%');fmt(barcode,'H2:K21','0');

const mapping=table('PCR样品60',
 ['PCR样品ID','送样文库ID','位点','生物学重复','组别/预测等级','对应GenScript构建','原始pegRNA rank','TFM predicted_efficiency','Codebook ID','F端barcode','R端barcode','F引物ID','R引物ID','PCR板孔位','实际gDNA编号（填写）','实际对照处理/备注（填写）'],
 d.samples.map(s=>[s.sample_id,s.library_id,s.locus,s.biorep,`${s.group} / ${s.level}`,s.synthesis_name,s.original_rank,s.predicted_efficiency,s.codebook_id,s.barcode_F,s.barcode_R,s.forward_oligo_id,s.reverse_oligo_id,s.PCR_plate_well,null,null]),
 [175,190,85,100,150,445,130,180,155,125,125,165,165,110,180,260],40);
fmt(mapping,'D2:D61','0');fmt(mapping,'G2:G61','0');fmt(mapping,'H2:H61','0.0000');dna(mapping,'J2:K61');input(mapping,'O2:P61');
mapping.getRange('D2:D61').format.horizontalAlignment='center';

const library=table('送样文库12',
 ['送样文库ID','位点','生物学重复','组数','基因组长度(bp)','送样长度：不含桥(bp)','胶图长度：含桥(bp)','推荐模式','原始read pairs额度','理想均分pairs/组','目标fmol/组（填写）','混样总体积(µL)','生工index（回填）','混样状态','送样备注','实际管号（填写）'],
 d.libraries.map(l=>[l.library_id,l.locus,l.biorep,5,l.genomic_amplicon_length,l.sequenced_insert_length,l.full_pcr_product_length,'PE150',40000,null,null,null,null,null,l.submission_note,null]),
 [190,85,100,70,130,160,155,100,145,160,170,150,200,230,440,170],100);
fmt(library,'C2:G13','0');fmt(library,'I2:J13','0');fmt(library,'K2:L13','0.00');input(library,'K2:K13');input(library,'M2:M13');input(library,'P2:P13');
library.getRange('H2:H13').format.horizontalAlignment='center';
setFormulas(library,'J',d.libraries.map((_,i)=>`=I${i+2}/D${i+2}`));
setFormulas(library,'L',d.libraries.map((_,i)=>`=IF(COUNTIFS('混样计算60'!$B$2:$B$61,A${i+2},'混样计算60'!$K$2:$K$61,"可混样")=5,SUMIFS('混样计算60'!$I$2:$I$61,'混样计算60'!$B$2:$B$61,A${i+2}),"")`));
setFormulas(library,'N',d.libraries.map((_,i)=>`=IF(COUNTIF('混样计算60'!$B$2:$B$61,A${i+2})<>5,"样品数异常",IF(COUNTIFS('混样计算60'!$B$2:$B$61,A${i+2},'混样计算60'!$K$2:$K$61,"可混样")=5,"5组合格，可混样","待5组全部通过"))`));
library.getRange('N2:N13').conditionalFormats.add('containsText',{text:'5组合格',format:{fill:C.green}});

const mix=table('混样计算60',
 ['PCR样品ID','送样文库ID','位点','双链PCR全长(bp)','实测浓度(ng/µL)','可用体积(µL)','摩尔浓度(fmol/µL)','每组目标量(fmol)','建议取样体积(µL)','目标单条带QC','混样检查','定量/稀释/回收备注（填写）'],
 d.samples.map(s=>[s.sample_id,s.library_id,s.locus,s.full_pcr_product_length,null,null,null,null,null,'待测',null,null]),
 [175,190,85,155,155,135,170,165,175,150,210,300],40);
fmt(mix,'D2:D61','0');fmt(mix,'E2:I61','0.00');input(mix,'E2:F61');input(mix,'J2:J61');input(mix,'L2:L61');
mix.getRange('J2:J61').dataValidation={rule:{type:'list',values:['待测','合格','不合格']}};
setFormulas(mix,'G',d.samples.map((_,i)=>`=IF(AND(ISNUMBER(E${i+2}),E${i+2}>0),E${i+2}*1000000/('证据与参数'!$C$6*D${i+2}),"")`));
setFormulas(mix,'H',d.samples.map(s=>{const r=d.libraries.findIndex(l=>l.library_id===s.library_id)+2;return `=IF(ISBLANK('送样文库12'!K${r}),"",'送样文库12'!K${r})`;}));
setFormulas(mix,'I',d.samples.map((_,i)=>`=IF(AND(ISNUMBER(H${i+2}),H${i+2}>0,ISNUMBER(G${i+2}),G${i+2}>0),H${i+2}/G${i+2},"")`));
setFormulas(mix,'K',d.samples.map((_,i)=>{const r=i+2;return `=IF(OR(LEN(E${r}&"")=0,LEN(F${r}&"")=0,LEN(H${r}&"")=0),"待填实测值",IF(OR(NOT(ISNUMBER(E${r})),NOT(ISNUMBER(F${r})),NOT(ISNUMBER(H${r}))),"输入须为数字",IF(OR(E${r}<=0,F${r}<=0,H${r}<=0),"数值须>0",IF(J${r}<>"合格","待胶图QC/勿混样",IF(I${r}>F${r},"可用体积不足","可混样")))))`;}));
mix.getRange('K2:K61').conditionalFormats.add('cellIs',{operator:'equal',formula:'"可混样"',format:{fill:C.green}});
mix.getRange('K2:K61').conditionalFormats.add('containsText',{text:'不足',format:{fill:C.red}});
mix.getRange('K2:K61').conditionalFormats.add('containsText',{text:'须',format:{fill:C.red}});

const submit=table('送样引物60',
 ['送样文库ID','PCR样品ID','F送样填写序列 5′→3′（仅去生工桥）','R送样填写序列 5′→3′（仅去生工桥）','WT参考ID','EDIT参考ID','编辑周围41nt WT（正链）','编辑周围41nt EDIT（正链）','不含桥的产物长度(bp)','组别','已加生工新搭桥','分析接口要求'],
 d.samples.map(s=>[s.library_id,s.sample_id,s.submission_F_without_bridge,s.submission_R_without_bridge,s.amplicon_ref_id_WT,s.amplicon_ref_id_edit,s.target_41nt_WT,s.target_41nt_edit,s.sequenced_insert_length,s.group,'是','先拆双端barcode再分析编辑；完整raw FASTQ需保留前8nt']),
 [190,175,350,350,140,145,430,430,180,95,145,330],44);
dna(submit,'C2:D61');dna(submit,'G2:H61');fmt(submit,'I2:I61','0');

const oqc=table('全长QC40',
 ['引物ID','位点','方向','全长(nt)','窗口发卡最高Tm(°C)','窗口/全长自二聚Tm(°C)','3′锚点自配对Tm(°C)','自配对3′精确互补(nt)','完整序列最大同聚物(nt)','全长DNA发卡ΔG@60°C(kcal/mol)','发卡末3nt配对数','全长同二聚ΔG@60°C(kcal/mol)','同二聚−两单体和ΔG@60°C(kcal/mol)','同二聚末端配对计数','计算状态'],
 d.oligos.map(o=>[o.oligo_id,o.locus,o.direction,o.length_nt,o.primer3_hairpin_window60_max_Tm_C,o.primer3_self_dimer_window60_full_partner_max_Tm_C,o.primer3_3prime_anchor60_vs_full_self_Tm_C,o.self_exact_terminal_complement_nt,o.max_full_homopolymer,o.DNA_full_hairpin_60C_MFE_kcal_mol,o.DNA_full_hairpin_terminal3_paired_bases,o.DNA_full_homodimer_60C_MFE_kcal_mol,o.DNA_homodimer_minus_monomers_MFE_60C,o.DNA_full_homodimer_terminal3_interstrand_pairs,'通过声明阈值；非wet验证']),
 [155,85,70,85,150,180,175,180,190,190,150,210,210,175,230],42);
fmt(oqc,'D2:D41','0');fmt(oqc,'E2:G41','0.00');fmt(oqc,'H2:I41','0');fmt(oqc,'J2:J41','0.00');fmt(oqc,'K2:K41','0');fmt(oqc,'L2:M41','0.00');fmt(oqc,'N2:N41','0');

const pqc=table('配对QC20',
 ['Codebook ID','窗口/全伙伴二聚Tm(°C)','F 3′对R锚点Tm(°C)','R 3′对F锚点Tm(°C)','两端最大精确互补(nt)','全长异二聚ΔG@60°C(kcal/mol)','异二聚−两单体和ΔG@60°C(kcal/mol)','末端配对计数','计算结论与注意事项'],
 d.pair_metrics.map(p=>[`${p.locus}_${p.barcode_id}`,p.primer3_pair_dimer_window60_full_partner_max_Tm_C,p.primer3_F_anchor60_vs_full_R_end_Tm_C,p.primer3_R_anchor60_vs_full_F_end_Tm_C,p.full_pair_exact_terminal_complement_nt,p.DNA_full_heterodimer_60C_MFE_kcal_mol,p.DNA_heterodimer_minus_monomers_MFE_60C,p.DNA_full_heterodimer_terminal3_interstrand_pairs,p.locus==='DNMT1'?'通过；核心自带弱5nt末端互补。各版最大末端Tm≤22.82°C；小试检查引物二聚体。':'通过声明计算阈值；弱结构并不等于已验证PCR无风险。']),
 [165,185,175,175,190,210,220,150,465],56);
fmt(pqc,'B2:D21','0.00');fmt(pqc,'E2:E21','0');fmt(pqc,'F2:G21','0.00');fmt(pqc,'H2:H21','0');

const evidenceRows=[
 ['设计常量','inline barcode长度(nt/端)',8,'每个F、R端均8nt；这些常量由本方案固定','design_release.json'],
 ['设计常量','生工F桥长度(nt)',33,d.bridge_F,'HI-GEAS指南第1页'],
 ['设计常量','生工R桥长度(nt)',34,d.bridge_R,'HI-GEAS指南第1页'],
 ['读长预算','PE150单端长度(nt)',150,'实际测序使用匹配桥接流程；原始R1/R2从barcode开始','reply.txt；HI-GEAS指南'],
 ['混样换算','双链DNA每bp平均摩尔质量(g/mol)',660,'fmol/µL = ng/µL × 10^6 / (660 × 完整PCR长度bp)；用于相对等摩尔混合','常规双链DNA近似；同位点五组长度完全一致'],
 ['测序额度','每库原始read pairs',40000,'生工答复R1与R2各4万；不将两端算成8万独立分子','/Users/kmaycial/Desktop/reply.txt'],
 ['读深提示','每库组数',5,'理想均分约8000 raw pairs/组，实际受混样与质控影响','用户当前实验方案'],
 ['读深提示','复杂核型细胞指南建议reads',10000,'指南第5页建议超过1万；本方案每组8千raw低于该建议。此数不是通用统计效能阈值。','用户HI-GEAS指南第5页'],
 ['计算工具','Primer3-py版本',d.calculation_parameters.primer3_version,'基因组结合核心Tm；带尾二级结构用≤60nt窗口和3′锚点补充筛查','https://libnano.github.io/primer3-py/'],
 ['计算条件','Primer3盐及寡核苷酸浓度','50 / 1.5 / 0.6 / 50','单价盐mM / Mg mM / dNTP mM / 有效oligo nM；为设计假设，非PCR反应配方','https://primer3.org/manual.html'],
 ['计算条件','全长结构模型','ViennaRNA 2.7.2；DNA Mathews2004','完整60–66nt DNA；60°C、1.021 M参考盐，不是RNA默认模型，也未按PCR Mg/浓度标定。ΔG单位kcal/mol。','https://viennarna.readthedocs.io/en/latest/eval/params/io.html'],
 ['筛选阈值','基因组核心Tm与均一性','59–62°C；成对差≤1°C','同位点五个barcode版本保持完全相同的3′核心；实际效率需同gDNA小试','本地Primer3输出；design_release.json'],
 ['筛选阈值','全长带尾结构','窗口hairpin≤48°C；dimer≤45°C；end≤35°C','最长精确3′互补≤5nt；出现5nt时要求endTm≤25°C；全长DNA发卡ΔG60≥−3；强末端结合构象另筛。阈值属于本轮经验性计算规则。','design_release.json/calculation_parameters/limits'],
 ['人工核查','DNMT1弱5nt互补','最高末端Tm 22.82°C','5nt互补已存在于基因组核心；保留该对以兼顾特异性与读段长度，小试关注二聚体。','配对QC20；核验证据/primerblast_summary.json'],
 ['数据库核查','Primer-BLAST','4/4仅报告真实目标产物','人类RefSeq基因组；潜在产物≤3000bp；50k hits、E=30000、word7；按accession+坐标识别真实靶区。','https://www.ncbi.nlm.nih.gov/tools/primer-blast/'],
 ['数据库核查','Primer-BLAST mismatch口径','显示总3、末5nt内3；ignore6','网页表单value=2为零基选项索引；正式结果显示为3。搜索覆盖F/R、F/F、R/R。搜索阴性不等于HeLa实验特异性保证。','核验证据/primerblast_summary.json'],
 ['来源核查','项目与已合成构建','16/16 pegRNA+7T按构建名核对','4个真实WT上下文与留存NCBI正链FASTA全长一致；8条PCR核心对18个圆形质粒无完整精确匹配。','湿实验/引导RNA设计/分析过程/selected_tfm_gradient16.json；GenScript FASTA；2个已发质粒'],
 ['已知注释修正','FANCF PAM','TGG→GGG仍为NGG','只修正解释；已合成programmed edit不变。原设计T>G等价于GRCh38正链A>C。','源设计序列逐碱基核查'],
 ['条码可拆分性','每端最小距离','Hamming≥5；Levenshtein≥4','双端联合白名单。默认每端0错配；可选每端1替换救回；不进行indel纠错，不收不一致组合。','分析脚本/demux_inline.py'],
 ['模拟测试','WT/EDIT正确分组',120,'12库×5组×2等位的理想read pairs；全部正确。模拟不是实测数据。','核验证据/computational_validation.json'],
 ['模拟测试','单替换 / indel / 异配组合','5760 / 9600 / 240','单替换严格模式拒绝、1错配模式正确救回；indel测试无错误组归属；异配双端全部拒绝。','分析脚本/test_demux.py'],
 ['低多样性','barcode只平衡前8周期','后续仍是低多样性amplicon','由生工按实际上机平台配置PhiX/多样性混合与外部index。无条件推定固定PhiX百分比不适用。','https://knowledge.illumina.com/instrumentation/general/instrumentation-general-reference_material-list/000001527'],
 ['库间区分','外部index建议','建议生工使用UDI','inline barcode跨生物学重复重用，只在正确分库后唯一，不能独立识别库间串样；UDI可帮助过滤异常外部index配对。','https://knowledge.illumina.com/library-preparation/general/library-preparation-general-reference_material-list/000001928'],
 ['桥接接口','桥外保留 / 桥内barcode','5′-bridge-barcode-core-3′','R1开始读F标签、R2开始读R标签。禁止在标签内侧重新做基因特异扩增后丢弃原标签。','https://support-docs.illumina.com/SHARE/AdapterSequences/Content/OligoSeqsMultiplexOligo.htm'],
 ['订购规格','寡核苷酸纯化','建议统一PAGE','40条完整oligo长度60–66nt；参考>60nt长寡核苷酸PAGE建议。无必需5′磷酸化或其他修饰。','https://www.idtdna.com/page/products/oem-services/page-and-hplc-purification'],
 ['分析口径','编辑效率','按每组可判定目标read pairs','逐组报告WT、仅精确编辑、编辑伴额外变化、indel、其他替换及过滤计数；保存完整allele表，不以Top20展示表作分母。','https://docs.crispresso.com/latest/parameters.html'],
 ['待验证','实际HeLa基因型 / PCR性能','未实测；未做SNP数据库筛查','参考基因组不能证明细胞亚系primer binding site无变异。需要同一未编辑gDNA上测试每个位点5个完整带尾pair。','本方案证据边界'],
 ['待填写','CTRL具体处理','用户按真实实验回填','CTRL只作为样品标签；未假定空载体、未转染或其他处理。蓝字淡黄格为实测/记录输入。','PCR样品60；送样文库12；混样计算60'],
 ...d.primerblast.map(b=>['存档结果',b.locus,b.result_status,`读取时间UTC ${b.retrieved_utc}；目标产物${b.reported_product_lengths[0]}bp`,b.local_html]),
 ...d.source_evidence.map(s=>['来源校验',path.basename(s.path),s.sha256??'未取得完整文件hash',s.note,s.path]),
 ...d.loci.map(g=>['参考基因组',g,d.references[g].accession,`${d.references[g].chromosome}:${d.references[g].context_start}-${d.references[g].context_end}；正链`,d.references[g].NCBI_reference_url]),
];
const es=table('证据与参数',['类别','项目','记录/数值','口径、范围或限制','证据链接/来源路径'],evidenceRows,[115,270,490,625,640],78);
es.getRange('C2:C9').setNumberFormat('0');
for(let i=0;i<evidenceRows.length;i++){
 const longest=Math.max(...evidenceRows[i].map(x=>String(x??'').length));
 if(longest>220) es.getRange(`A${i+2}:E${i+2}`).format.rowHeight=135;
}

const start=sheets['开始这里'];start.showGridLines=false;
const startWidths=[125,280,135,145,145,145,145,265];
startWidths.forEach((w,i)=>{start.getRange(`${col(i)}1:${col(i)}25`).format.columnWidthPx=w;});
start.getRange('A1:H25').format.wrapText=true;start.getRange('A1:H25').format.rowHeight=42;
start.getRange('A1:H25').format.font={name:'Calibri',size:11};
start.getRange('A1:H25').format.verticalAlignment='center';
start.getRange('A1:H1').merge();start.getRange('A1').values=[['TFM · HeLa Prime Editing | PCR + 双端 inline barcode']];
start.getRange('A1:H1').format={fill:C.ink,font:{bold:true,color:'#FFFFFF',size:17},rowHeight:42};
start.getRange('A2:H2').merge();start.getRange('A2').values=[['计算设计完成｜FANCF · DNMT1 · HEK3 · EMX1｜需在实际 HeLa gDNA 上做小试，尚无本套引物的wet-lab验证。']];
start.getRange('A2:H2').format.fill=C.warning;
start.getRange('A3:H3').values=[['PCR样品',null,'送样文库',null,'完整引物',null,'理想raw pairs/组',null]];
start.getRange('B3').formulas=[["=COUNTA('PCR样品60'!A2:A61)"]];
start.getRange('D3').formulas=[["=COUNTA('送样文库12'!A2:A13)"]];
start.getRange('F3').formulas=[["=COUNTA('订购引物40'!A2:A41)"]];
start.getRange('H3').formulas=[["='送样文库12'!J2"]];
start.getRange('A3:H3').format.fill=C.pale;fmt(start,'B3','0');fmt(start,'D3','0');fmt(start,'F3','0');fmt(start,'H3','#,##0');
start.getRange('A3:H3').format.horizontalAlignment='center';
for(const c of ['B','D','F','H']) start.getRange(`${c}3`).format.font={size:17,bold:true,color:C.teal};
start.getRange('A5:H5').values=[['位点','正链目标编辑','基因组(bp)','含barcode/无桥(bp)','完整PCR(bp)','编辑R1周期','编辑R2周期','PE150名义重叠(bp)']];
start.getRange('A5:H5').format={fill:C.teal,font:{bold:true,color:'#FFFFFF'},rowHeight:44};
for(let i=0;i<4;i++){
 const r=i+6,lr=i+2,g=d.loci[i];
 start.getRange(`A${r}:H${r}`).values=[[g,d.references[g].programmed_edit_plus,null,null,null,null,null,null]];
 ['I','J','K','L','M','N'].forEach((c,k)=>{start.getRange(`${col(k+2)}${r}`).formulas=[[`='位点与扩增4'!${c}${lr}`]];});
}
fmt(start,'C6:H9','0');
const notes=[
 ['引物结构','5′-生工搭桥-8nt barcode-基因组核心-3′。订购使用“订购引物40”的完整DNA列；送样填写去桥版本见“送样引物60”。'],
 ['长度口径','本方案推荐PE150：插入片段219–236bp，两个150nt读段名义重叠64–81bp。胶图所见完整产物286–303bp包含67nt搭桥。'],
 ['读深约束','R1、R2各4万=每库4万对。5组理想均分每组8000对，质控后更少；低于指南对复杂核型细胞建议的>1万reads。不能当成8000个独立DNA分子。'],
 ['避免组别混淆','每个位点5对barcode；跨B1/B2/B3轮换映射。R1读取F标签，R2读取R标签本身（不是其反向互补）；双端必须命中同一样品。'],
 ['订购与小试','40条长DNA引物建议统一PAGE纯化；先用同一未编辑HeLa gDNA测试各位点5个完整带尾pair，检查正确尺寸单条带、二聚体及阴性对照。'],
 ['Tm与结构','初始退火依据3′基因组核心Tm。带尾结构已做窗口检查及完整DNA模型筛查；DNMT1核心存在弱5nt末端互补，需在小试中关注二聚体。'],
 ['混样操作','60个PCR产物各自扩增、纯化、定量后，按完整PCR长度算fmol/µL。填写“送样文库12”的每组目标fmol，再填写“混样计算60”的实测值与胶图QC。'],
 ['定量公式','fmol/µL=浓度(ng/µL)×10^6/(660×完整PCR长度bp)；取样体积=目标fmol/摩尔浓度。相同位点五组片段等长，等质量也对应等摩尔。'],
 ['12库送样','生工添加外部index，区分12库；我们inline barcode区分每库5组。备注已加生工新搭桥、不打断、保留含barcode的原始R1/R2，附60行组别映射。'],
 ['测序分析','先外部index分库，再双端barcode分组，随后比对WT/EDIT参考。R1/R2合并或联合判定后每对只计一次，报告完整allele表与逐步过滤计数。'],
 ['实际记录','“PCR样品60”黄色格填写实际gDNA编号及CTRL处理；本表未假定对照类型。生物学重复为B1/B2/B3；R1/R2只表示双端reads。'],
 ['证据边界','4个真实上下文与参考匹配、16个合成插入匹配；最终4对在本次Primer-BLAST条件下仅报告真实靶区。HeLa变异/拷贝数、PCR等位偏好和产率尚未实测。'],
 ['TFM目标','H/MH/ML/L来自模型预测，CTRL为对照；定量比较应保留三个独立生物学重复，读段数量不能替代生物学重复。'],
 ['文件使用','顺序：订购引物40 → PCR样品60 → 混样计算60/送样文库12 → 送样引物60。详细序列、参数、来源与可重跑拆分脚本随交付文件保存。'],
];
notes.forEach(([label,text],i)=>{const r=i+11;start.getRange(`A${r}`).values=[[label]];start.getRange(`B${r}:H${r}`).merge();start.getRange(`B${r}`).values=[[text]];start.getRange(`A${r}`).format.font={bold:true,color:C.ink};if(i%2===0)start.getRange(`A${r}:H${r}`).format.fill=C.light;start.getRange(`A${r}:H${r}`).format.rowHeight=i===2?62:48;});
start.freezePanes.freezeRows(3);

// Read formulas from the live workbook, not a second hardcoded calculation.
for(let i=0;i<40;i++) assert.equal(order.getRange(`E${i+2}`).values[0][0],d.oligos[i].sequence);
assert.equal(start.getRange('B3').values[0][0],60);
assert.equal(start.getRange('D3').values[0][0],12);
assert.equal(start.getRange('F3').values[0][0],40);
assert.equal(start.getRange('H3').values[0][0],8000);
for(let i=0;i<4;i++){
 const r=i+2,ref=d.references[d.loci[i]];
 assert.equal(locus.getRange(`I${r}`).values[0][0],ref.product_length);
 assert.equal(locus.getRange(`J${r}`).values[0][0],ref.sequenced_insert_length);
 assert.equal(locus.getRange(`K${r}`).values[0][0],ref.full_pcr_product_length);
 assert.equal(locus.getRange(`N${r}`).values[0][0],ref.nominal_PE150_overlap);
}
assert.equal(mix.getRange('K2').values[0][0],'待填实测值');
assert.equal(library.getRange('N2').values[0][0],'待5组全部通过');
const formulaTests=[];
library.getRange('K2').values=[[100]];
mix.getRange('E2:F6').values=Array.from({length:5},()=>[10,20]);
mix.getRange('J2:J6').values=Array.from({length:5},()=>['合格']);
assert.equal(mix.getRange('K2').values[0][0],'可混样');
const expected=100/(10*1e6/(660*303));
assert.ok(Math.abs(mix.getRange('I2').values[0][0]-expected)<1e-10);
assert.ok(Math.abs(library.getRange('L2').values[0][0]-5*expected)<1e-10);
assert.equal(library.getRange('N2').values[0][0],'5组合格，可混样');
formulaTests.push('normal equimolar conversion and 5-way pooling PASS');
for(const [v,result] of [[0,'数值须>0'],[-1,'数值须>0'],['文字','输入须为数字']]){
 mix.getRange('E2').values=[[v]]; assert.equal(mix.getRange('K2').values[0][0],result);
}
mix.getRange('E2').values=[[10]];
for(const [v,result] of [[0,'数值须>0'],[-1,'数值须>0'],['文字','输入须为数字']]){
 library.getRange('K2').values=[[v]];assert.equal(mix.getRange('K2').values[0][0],result);
}
library.getRange('K2').values=[[100]];
for(const v of [0,-1]){mix.getRange('F2').values=[[v]];assert.equal(mix.getRange('K2').values[0][0],'数值须>0');}
mix.getRange('F2').values=[[0.1]];
assert.equal(mix.getRange('K2').values[0][0],'可用体积不足');
mix.getRange('F2').values=[[20]];mix.getRange('J2').values=[['不合格']];
assert.equal(mix.getRange('K2').values[0][0],'待胶图QC/勿混样');
formulaTests.push('zero, negative, text, insufficient volume, failed gel QC PASS');
// Test values must not be delivered as measurements.
library.getRange('K2').clear({applyTo:'contents'});
mix.getRange('E2:F6').clear({applyTo:'contents'});
mix.getRange('J2:J6').values=Array.from({length:5},()=>['待测']);
assert.equal(mix.getRange('K2').values[0][0],'待填实测值');
assert.equal(library.getRange('N2').values[0][0],'待5组全部通过');

const errorValues=Object.values(sheets).flatMap(sh=>sh.getUsedRange().values.flat()).filter(x=>typeof x==='string' && /^#(REF!|DIV\/0!|VALUE!|NAME\?|N\/A|NUM!)/.test(x));
assert.equal(errorValues.length,0);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:300},maxChars:3000});
await fs.writeFile(path.join(qaDir,'formula_error_scan.ndjson'),errors.ndjson??JSON.stringify(errors));
console.log('ERROR_SCAN',errorValues.length,errors.ndjson??JSON.stringify(errors));
const summary=await wb.inspect({kind:'sheet,table',maxChars:4000,tableMaxRows:2,tableMaxCols:4});
await fs.writeFile(path.join(qaDir,'workbook_inspection.json'),JSON.stringify(summary,null,2));
await fs.writeFile(path.join(qaDir,'live_formula_validation.json'),JSON.stringify({status:'PASS',formulaTests,oligo_formula_values_checked:40,input_cells_restored_to_blank:true},null,2));

const previews=[
 ['开始这里','A1:H24','01_overview'],
 ['订购引物40','A1:E8','02_order_sequences'],['订购引物40','F1:M6','03_order_components'],
 ['位点与扩增4','A1:H5','04_locus_primers'],['位点与扩增4','I1:Q5','05_locus_geometry'],['位点与扩增4','R1:V5','06_locus_specificity'],
 ['Barcode20','A1:M6','07_barcodes'],
 ['PCR样品60','A1:H7','08_sample_sources'],['PCR样品60','I1:P7','09_sample_barcodes'],
 ['混样计算60','A1:L7','10_pooling'],
 ['送样文库12','A1:J5','11_libraries'],['送样文库12','K1:P4','12_library_inputs'],
 ['送样引物60','A1:F5','13_submission_primers'],['送样引物60','G1:L5','14_submission_targets'],
 ['参考序列8','A1:E5','15_references'],
 ['全长QC40','A1:I6','16_full_qc'],['全长QC40','J1:O6','17_full_dna_qc'],
 ['配对QC20','A1:I6','18_pair_qc'],
 ['证据与参数','A1:E8','19_evidence'],['证据与参数','A10:E15','20_methods']
];
for(const [sheetName,range,name] of previews){
 const blob=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(path.join(qaDir,`${name}.png`),new Uint8Array(await blob.arrayBuffer()));
 console.log('RENDERED',name);
}
const outputPath=path.join(out,'TFM_HeLa_PCR_Barcode_设计与送样.xlsx');
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(outputPath);
await fs.rename(`${outputPath}.inspect.ndjson`,path.join(qaDir,'export_inspection.ndjson'));
const imported=await SpreadsheetFile.importXlsx(await FileBlob.load(outputPath));
const io=imported.worksheets.getItem('订购引物40');
for(let i=0;i<40;i++) assert.equal(io.getRange(`E${i+2}`).values[0][0],d.oligos[i].sequence);
await fs.writeFile(path.join(qaDir,'release_export_qa.json'),JSON.stringify({status:'PASS',outputPath,sheets:names,formulaTests,oligo_strings_after_reimport:40,rendered_regions:previews.length},null,2));
console.log(JSON.stringify({status:'PASS',outputPath,sheets:names.length,oligos:40,samples:60,libraries:12,rendered_regions:previews.length},null,2));
