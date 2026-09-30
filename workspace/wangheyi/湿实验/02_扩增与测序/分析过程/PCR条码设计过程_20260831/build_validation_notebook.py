"""Create a lean audit notebook and execute its plain-Python cells in order.

nbformat/nbclient/ipykernel are not installed in this environment. The emitted
v4 notebook is structurally checked and its code cells are executed in one
fresh Python namespace. A Jupyter-kernel round-trip is explicitly unverified.
"""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
OUT = ROOT/"workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831"
TARGET = OUT/"分析脚本/PCR_Barcode_核验.ipynb"
MANIFEST_SHA = hashlib.sha256((OUT/"design_release.json").read_bytes()).hexdigest()


def md(text):
    return {"cell_type":"markdown","metadata":{},"source":text.splitlines(keepends=True)}


def code(text):
    return {"cell_type":"code","metadata":{},"source":text.splitlines(keepends=True),"execution_count":None,"outputs":[]}


cells = [
md("""# PCR + inline barcode 交付核验

## tl;dr

40条完整引物、20对双端barcode、60个PCR样品和12个送样文库通过本notebook的映射、序列、Excel缓存与模拟拆分检查。最终位点：FANCF、DNMT1、HEK3、EMX1。**没有真实测序reads，也没有本套引物的PCR实验结果。**

## Context & Methods

这是交付文件的可重跑质量检查，输入为同一交付目录的`design_release.json`和Excel；不访问互联网、不修改原始项目数据。

### Key Assumptions

- Sangon匹配桥接流程使R1/R2分别从各自8nt barcode开始；原始FASTQ尚未去掉它们。
- 坐标采用GRCh38.p14正链、1-based闭区间。实际HeLa亚系变异尚未测定。
- 4万对/库、5组理想等分为8千对/组；没有把read pairs视作独立gDNA分子。
- 核验参考范围仅为交付中明示的范围；DNA结构阈值不等同于实验证明。

**执行记录：**本环境缺少nbformat、nbclient和ipykernel。所有普通Python单元已在一个新命名空间中顺序执行，输出保存在下方；未进行Jupyter内核/nbconvert往返执行。代码仅需Python标准库；使用Jupyter时从本文件所在`分析脚本/`目录运行即可。

## Data

### 1. 加载固定版本清单
"""),
code(f'''from pathlib import Path
import hashlib
import json
from collections import Counter
import sys
import zipfile
import xml.etree.ElementTree as ET
import posixpath

manifest_path = next((p / "design_release.json" for p in (Path.cwd(), Path.cwd().parent)
                      if (p / "design_release.json").is_file()), None)
assert manifest_path is not None, "请从交付目录或其analysis子目录运行"
release_dir = manifest_path.parent
assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == "{MANIFEST_SHA}", "清单已改动：须重新核验映射和序列"
data = json.loads(manifest_path.read_text())
assert data["status"] == "COMPUTATIONAL_QC_PASS_WET_LAB_PILOT_PENDING"
print(data["release_id"])
print({{"oligos":len(data["oligos"]), "samples":len(data["samples"]), "libraries":len(data["libraries"])}})
print("manifest SHA256:", hashlib.sha256(manifest_path.read_bytes()).hexdigest())
'''),
md("""## Results

### 2. 样品层级、DNA结构与读段预算

逐项验证同位点五组等长、每组跨三个重复使用不同barcode，以及WT/EDIT参考均能被同一对基因组引物覆盖。此处重新计算序列和计数；不把缓存的热力学结果当作重新运行DNA模型。
"""),
code('''def rc(s):
    return s.translate(str.maketrans("ACGT","TGCA"))[::-1]

assert len(data["oligos"])==40 and len({o["sequence"] for o in data["oligos"]})==40
assert len(data["samples"])==60 and len({s["sample_id"] for s in data["samples"]})==60
assert len(data["libraries"])==12
assert sorted(Counter(s["library_id"] for s in data["samples"]).values())==[5]*12
for o in data["oligos"]:
    assert o["sequence"]==o["bridge"]+o["barcode"]+o["genomic_core"]
    assert len(o["sequence"])==o["length_nt"]
    assert Counter(o["barcode"])==Counter("AACCGGTT")
for locus in data["loci"]:
    r=data["references"][locus]
    wt,alt=r["amplicon_WT"],r["amplicon_programmed_edit"]
    assert len(wt)==len(alt)==r["product_length"]
    assert [i+1 for i,(x,y) in enumerate(zip(wt,alt)) if x!=y]==[r["edit_amplicon_position_1"]]
    for seq in (wt,alt):
        assert seq.startswith(r["forward"]) and seq.endswith(rc(r["reverse"]))
    assert r["sequenced_insert_length"]==len(wt)+16
    assert r["full_pcr_product_length"]==len(wt)+83
    assert r["nominal_PE150_overlap"]==300-r["sequenced_insert_length"]
    assert r["edit_cycle_R1"]==8+r["edit_amplicon_position_1"]
    assert r["edit_cycle_R2"]==9+len(wt)-r["edit_amplicon_position_1"]
    for group in ("H","MH","ML","L","CTRL"):
        subset=[s for s in data["samples"] if s["locus"]==locus and s["group"]==group]
        assert len(subset)==3 and len({s["codebook_id"] for s in subset})==3
    print(locus, "genomic/insert/fullPCR:",len(wt),len(wt)+16,len(wt)+83,
          "edit cycles:",r["edit_cycle_R1"],r["edit_cycle_R2"])
print("Mapping and geometry PASS")
'''),
md("""### 3. Excel导出内容与公式缓存

用Python标准库直接读取xlsx中的XML，与独立JSON清单比较40条完整DNA、60个样品映射和关键长度。检查错误缓存及应留空的实验输入。混样公式的空值、非数值、零/负值和体积不足测试记录另存于`核验证据/workbook_formula_validation.json`；测试数据未作为测量值交付。
"""),
code('''workbook_path=release_dir/"TFM_HeLa_PCR_Barcode_设计与送样.xlsx"
ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
rel_ns="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
with zipfile.ZipFile(workbook_path) as archive:
    assert archive.testzip() is None
    shared=[]
    if "xl/sharedStrings.xml" in archive.namelist():
        sr=ET.fromstring(archive.read("xl/sharedStrings.xml"))
        shared=["".join(t.text or "" for t in row.findall(".//s:t",ns)) for row in sr]
    relationships=ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    targets={r.attrib["Id"]:r.attrib["Target"] for r in relationships}
    book=ET.fromstring(archive.read("xl/workbook.xml"))
    sheet_cells={}
    formula_count=0
    for sh in book.findall("s:sheets/s:sheet",ns):
        target=targets[sh.attrib[f"{{{rel_ns}}}id"]]
        target=target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl",target))
        tree=ET.fromstring(archive.read(target))
        values={}
        for c in tree.findall(".//s:sheetData/s:row/s:c",ns):
            typ=c.get("t")
            assert typ!="e", (sh.attrib["name"],c.attrib["r"],ET.tostring(c))
            v=c.find("s:v",ns)
            if typ=="inlineStr":
                value="".join(t.text or "" for t in c.findall(".//s:t",ns))
            elif typ=="s":
                value=shared[int(v.text)]
            else:
                value=v.text if v is not None and v.text is not None else ""
            formula_count += c.find("s:f",ns) is not None
            values[c.attrib["r"]]=value
        sheet_cells[sh.attrib["name"]]=values
assert len(sheet_cells)==12
for i,o in enumerate(data["oligos"],2):
    assert sheet_cells["订购引物40"][f"A{i}"]==o["oligo_id"]
    assert sheet_cells["订购引物40"][f"E{i}"]==o["sequence"]
    assert int(float(sheet_cells["订购引物40"][f"D{i}"]))==o["length_nt"]
for i,s in enumerate(data["samples"],2):
    assert sheet_cells["PCR样品60"][f"A{i}"]==s["sample_id"]
    assert sheet_cells["PCR样品60"][f"B{i}"]==s["library_id"]
    assert sheet_cells["PCR样品60"][f"J{i}"]==s["barcode_F"]
    assert sheet_cells["PCR样品60"][f"K{i}"]==s["barcode_R"]
    assert sheet_cells["送样引物60"][f"C{i}"]==s["submission_F_without_bridge"]
    assert sheet_cells["送样引物60"][f"D{i}"]==s["submission_R_without_bridge"]
    assert sheet_cells["混样计算60"].get(f"E{i}","")==""
    assert sheet_cells["混样计算60"].get(f"F{i}","")==""
    assert sheet_cells["混样计算60"][f"K{i}"]=="待填实测值"
for i in range(2,14):
    assert sheet_cells["送样文库12"].get(f"K{i}","")==""
    assert sheet_cells["送样文库12"][f"N{i}"]=="待5组全部通过"
for i,locus in enumerate(data["loci"],2):
    r=data["references"][locus]
    for column,key in [("I","product_length"),("J","sequenced_insert_length"),("K","full_pcr_product_length"),("L","edit_cycle_R1"),("M","edit_cycle_R2"),("N","nominal_PE150_overlap")]:
        assert int(float(sheet_cells["位点与扩增4"][f"{column}{i}"]))==r[key]
workbook_audit={"status":"PASS","sheets":len(sheet_cells),"formula_cells":formula_count,
                "full_DNA_sequences_checked":40,"sample_maps_checked":60,"cached_formula_errors":0,
                "wet_lab_input_values":"blank, not fabricated"}
print(json.dumps(workbook_audit,ensure_ascii=False,indent=2))
'''),
md("""### 4. 双端barcode错误注入测试

使用人工构造的PE150 read pairs，分别测试真实WT和目标编辑参考。测试只验证软件分类逻辑；没有测试实际测序的错配分布、PCR产率或生物学编辑效率。Barcode indel测试要求无错误组归属，允许拒绝，未声称全部错误均可恢复。
"""),
code('''sys.path.insert(0,str(release_dir/"analysis"))
from test_demux import test_manifest
synthetic_result=test_manifest(manifest_path.resolve())
assert synthetic_result["status"]=="PASS"
assert synthetic_result["perfect_WT_and_edited_pairs"]==120
assert synthetic_result["single_substitution_cases"]==5760
assert synthetic_result["single_barcode_indel_cases"]==9600
assert synthetic_result["discordant_pairs_rejected"]==240
print(json.dumps(synthetic_result,ensure_ascii=False,indent=2))
'''),
md("""### 5. 深度与等摩尔换算的数量级检查

下列0.8保留率、10ng/µL浓度和100fmol目标均为算例，未填入实验工作表。
"""),
code('''raw_pairs_per_library=40000
groups_per_library=5
illustrative_retention=0.8
bp=303
illustrative_ng_per_uL=10
illustrative_target_fmol=100
fmol_per_uL=illustrative_ng_per_uL*1_000_000/(660*bp)
volume_uL=illustrative_target_fmol/fmol_per_uL
assert abs(volume_uL-1.9998)<1e-9
print("ideal raw pairs/group:",raw_pairs_per_library/groups_per_library)
print("illustrative usable pairs/group:",raw_pairs_per_library/groups_per_library*illustrative_retention)
print("illustrative volume for 100 fmol:",round(volume_uL,4),"uL")
print("raw pairs/library for 10000 usable/group at 80% retention:",10000*5/illustrative_retention)
'''),
md("""## Takeaways

- 序列与映射检查、Excel缓存核对及模拟分类测试通过，可作为明确来源和边界的计算设计交付。
- 4万对/库的理想均分为8千对/组，过滤后减少。建议对照实际最低组深度评估数据，不能用全库总reads代替分组深度。
- 全长结构重计算记录在`design_release.json/validation/thermodynamic_recalculation`：40条寡核苷酸、20对配对、700个数值或结构字段一致；本notebook没有重新运行Primer3/ViennaRNA。
- 实际HeLa基因型、PCR等位偏好、产率及CTRL处理仍需要实验/用户记录。3次生物学重复不能被大量技术reads替代。

### 可选Jupyter内核复核

安装`jupyterlab nbformat nbclient ipykernel`后，在`分析脚本/`目录执行：

```bash
python -m jupyter nbconvert --execute --to notebook --output PCR_Barcode_核验_kernel_checked.ipynb PCR_Barcode_核验.ipynb
```

该命令会产生新的核验副本，不覆盖本次交付。普通Python单元的顺序执行与此内核往返是不同的验证层级。
"""),
]


def main():
    namespace={"__name__":"__main__"}
    previous=Path.cwd()
    os.chdir(OUT)
    execution_count=0
    try:
        for i,cell in enumerate(cells):
            cell["id"]=f"pcrqa{i:03d}"
            if cell["cell_type"]=="code":
                execution_count+=1
                stream=io.StringIO()
                with redirect_stdout(stream):
                    exec(compile("".join(cell["source"]),f"PCR_Barcode_核验.ipynb:cell_{i}","exec"),namespace)
                cell["execution_count"]=execution_count
                cell["outputs"]=[{"output_type":"stream","name":"stdout","text":stream.getvalue().splitlines(keepends=True)}]
                print(stream.getvalue().strip())
    finally:
        os.chdir(previous)
    notebook={"nbformat":4,"nbformat_minor":5,"metadata":{
        "kernelspec":{"display_name":"Python 3 (standard library)","language":"python","name":"python3"},
        "language_info":{"name":"python","version":"3.11"},
        "tfm_execution":{"method":"plain Python code cells executed top-to-bottom in a fresh namespace",
                         "status":"PASS","jupyter_kernel_round_trip":"NOT RUN: nbformat, nbclient, ipykernel unavailable",
                         "manifest_sha256":MANIFEST_SHA}},"cells":cells}
    # Bounded structural validation for the manually scaffolded nbformat v4 file.
    assert len({c["id"] for c in cells})==len(cells)
    for cell in cells:
        assert cell["cell_type"] in {"code","markdown"} and isinstance(cell["metadata"],dict)
        assert isinstance(cell["source"],list) and all(isinstance(s,str) for s in cell["source"])
        if cell["cell_type"]=="code":
            assert isinstance(cell["execution_count"],int) and len(cell["outputs"])==1
            assert cell["outputs"][0]["output_type"]=="stream"
    TARGET.write_text(json.dumps(notebook,ensure_ascii=False,indent=2)+"\n")
    check=json.loads(TARGET.read_text())
    assert check["nbformat"]==4 and len(check["cells"])==len(cells)
    (OUT/"核验证据/workbook_xml_validation.json").write_text(json.dumps(namespace["workbook_audit"],ensure_ascii=False,indent=2)+"\n")
    (OUT/"核验证据/notebook_execution.json").write_text(json.dumps({**notebook["metadata"]["tfm_execution"],"code_cells_executed":execution_count,"structural_validation":"PASS, bounded standard-library validation; nbformat validator not installed"},ensure_ascii=False,indent=2)+"\n")
    shutil.copy2(ROOT/"workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_20260831/工作簿核验/live_formula_validation.json",OUT/"核验证据/workbook_formula_validation.json")
    print("NOTEBOOK",TARGET,"code cells executed",execution_count)


if __name__=="__main__":
    main()
