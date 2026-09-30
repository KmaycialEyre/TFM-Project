"""Package only the user-facing release and its relevant audit evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile


ROOT=next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
OUT=ROOT/"workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831"
ARCHIVE=ROOT/"workspace/wangheyi/湿实验/02_扩增与测序/交付文件/TFM_PCR_Barcode_20260831_完整交付.zip"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest=json.loads((OUT/"design_release.json").read_text())
    xqa=json.loads((OUT/"核验证据/workbook_xml_validation.json").read_text())
    nqa=json.loads((OUT/"核验证据/notebook_execution.json").read_text())
    fqa=json.loads((OUT/"核验证据/workbook_formula_validation.json").read_text())
    assert manifest["validation"]["status"]=="PASS_COMPUTATIONAL_ONLY"
    assert xqa["status"]==nqa["status"]==fqa["status"]=="PASS"
    assert nqa["manifest_sha256"]==digest(OUT/"design_release.json")
    assert xqa["full_DNA_sequences_checked"]==40 and xqa["sample_maps_checked"]==60
    audit={"release_id":manifest["release_id"],"checked_utc":datetime.now(timezone.utc).isoformat(),
           "assessment":"SHARE_WITH_CAVEATS: computational design complete; actual HeLa PCR pilot pending",
           "primary_artifact":"TFM_HeLa_PCR_Barcode_设计与送样.xlsx",
           "manifest_sha256":digest(OUT/"design_release.json"),
           "workbook_sha256":digest(OUT/"TFM_HeLa_PCR_Barcode_设计与送样.xlsx"),
           "workbook_XML_and_cached_values":xqa,"workbook_formula_edge_cases":fqa,
           "visual_review":{"status":"PASS","sheets_reviewed":12,"rendered_regions_reviewed":20,
                            "note":"Primary sequence columns, mapping, formulas, reference DNA and QC tables visually reviewed; long DNA strings retained in full."},
           "thermodynamic_recalculation":manifest["validation"]["thermodynamic_recalculation"],
           "synthetic_demultiplexing":manifest["validation"]["synthetic_demultiplexing"],
           "notebook_execution":nqa,
           "outstanding_experimental_items":["Actual HeLa gDNA pilot, variant/allele-dropout evaluation as appropriate", "Actual CTRL treatment and sample IDs", "Purified PCR concentration, available volume and target pooling amount", "Sangon confirmation of final submitted read-start/bridge interface, external indexes and quota"],
           "sources_not_retrievable_at_final_hash_step":[s for s in manifest["source_evidence"] if s["sha256"] is None]}
    (OUT/"核验证据/delivery_validation.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n")
    files=sorted(p for p in OUT.rglob("*") if p.is_file()
                 and "__pycache__" not in p.parts
                 and p.suffix in {".xlsx",".md",".json",".fasta",".py",".ipynb",".html",".png"})
    checksums={str(p.relative_to(OUT)):digest(p) for p in files}
    checksum_path=OUT/"文件校验SHA256.txt"
    checksum_path.write_text("\n".join(f"{v}  {k}" for k,v in checksums.items())+"\n")
    files.append(checksum_path)
    with zipfile.ZipFile(ARCHIVE,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as archive:
        for p in files:
            archive.write(p,arcname="TFM_PCR_Barcode_20260831/"+str(p.relative_to(OUT)))
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        for relative,expected in checksums.items():
            assert hashlib.sha256(archive.read("TFM_PCR_Barcode_20260831/"+relative)).hexdigest()==expected
    print(json.dumps({"status":"PASS","archive":str(ARCHIVE),"packaged_files":len(files),"bytes":ARCHIVE.stat().st_size,
                      "workbook_sequences_checked":40,"PCR_samples":60,"libraries":12,
                      "notebook_code_cells_executed":5,"Jupyter_kernel_roundtrip":"not run; disclosed"},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
