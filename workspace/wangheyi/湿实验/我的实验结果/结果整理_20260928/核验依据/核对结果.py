"""核对原始文件、DNA 定量及新旧 Sanger 读出；只写入本报告的核验目录。"""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import subprocess
import numpy as np
from Bio import SeqIO, Align

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]
WET = SOURCE.parent
OLD = SOURCE / "王赫逸_2180510844_测序结果"
NEW = SOURCE / "王赫逸_2180512413_测序结果"
ANALYSIS = WET / "02_扩增与测序/交付文件/Sanger重测分析_20260928"
BUNDLED_PYTHON = "/Users/kmaycial/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tsv(p):
    with p.open(encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h, delimiter="\t"))


def read_trace(p):
    record = SeqIO.read(p, "abi")
    raw = record.annotations["abif_raw"]
    order = raw["FWO_1"].decode()
    trace = np.array([raw[f"DATA{9 + order.index(b)}"] for b in "ACGT"]).T.astype(float)
    peaks = np.array(raw["PLOC2"])
    values = trace[peaks]
    fractions = values / np.maximum(values.sum(axis=1, keepdims=True), 1)
    return record, raw, trace, peaks, fractions


def mapping(reference, sequence):
    aligner = Align.PairwiseAligner(mode="local", match_score=2, mismatch_score=-2.5,
                                   open_gap_score=-6, extend_gap_score=-1)
    alignment = aligner.align(reference, sequence)[0]
    mapped = {int(i): int(j) for (s, t), (u, v) in zip(*alignment.aligned)
              for i, j in zip(range(s, t), range(u, v))}
    return alignment.score, mapped


def main():
    dna_file = SOURCE / "TFM AGE/gDNA定量.xlsx"
    code = ("import openpyxl,json,sys; w=openpyxl.load_workbook(sys.argv[1],data_only=True); "
            "print(json.dumps(list(w['Sheet1'].values),ensure_ascii=False))")
    sheet = json.loads(subprocess.check_output([BUNDLED_PYTHON, "-c", code, str(dna_file)], text=True))
    assert sheet[0] == ["样品", "第一组", "备注", "第二组", "备注"]
    genes = {"F": "FANCF", "D": "DNMT1", "E": "EMX1", "H": "HEK3"}
    dna = [{"sample": f"{genes[r[0][0]]}-{r[0][1:]}-{p}", "locus": genes[r[0][0]],
            "plate": p, "concentration_ng_uL": r[c], "note": r[c + 1]}
           for r in sheet[1:] for p, c in [(1, 1), (2, 3)]]
    assert len(dna) == len({r["sample"] for r in dna}) == 40
    dna_summary = {g: {str(p): {"n": len(v := [r["concentration_ng_uL"] for r in dna
                                               if r["locus"] == g and r["plate"] == p]),
                                "min": min(v), "max": max(v), "median": float(np.median(v))}
                       for p in [1, 2]} for g in genes.values()}
    old_rows = json.loads((WET / "02_扩增与测序/分析过程/Sanger分析_20260923/traces.json").read_text())
    new_rows = tsv(ANALYSIS / "逐样品指标.tsv")
    assert len(old_rows) == len(list(OLD.glob("*.ab1"))) == 60
    assert len(new_rows) == len(list(NEW.glob("*.ab1"))) == 30
    for row in old_rows:
        assert sha(OLD / row["file"]) == row["sha256"]
    old_f = {r["sample"]: r for r in old_rows if r["direction"] == "F"}
    refs = json.loads((WET / "02_扩增与测序/交付文件/PCR条码设计_20260831/design_release.json").read_text())["references"]
    expected = {r.id.split("_")[0]: str(r.seq) for r in SeqIO.parse(
        WET / "02_扩增与测序/交付文件/单端Sanger测序引物_20260924/预期单端测序序列_WT与EDIT.fasta", "fasta") if "_WT_" in r.id}
    verified = []
    for row in new_rows:
        path = NEW / row["file"]
        assert sha(path) == row["sha256"]
        record, raw, trace, peaks, fractions = read_trace(path)
        seq = str(record.seq)
        ref = refs[row["locus"]]
        e = ref["edit_amplicon_position_1"] - 1
        score, mp = mapping(ref["amplicon_WT"], seq)
        _, extended_mp = mapping(expected[row["locus"]], seq)
        q = mp[e]
        assert extended_mp[e + 12] == q == int(row["target_call_pos1"]) - 1
        assert seq[q] == row["target_called"] == row["WT"]
        assert record.letter_annotations["phred_quality"][q] == int(row["target_Q"])
        candidates = []
        for g, r in refs.items():
            reverse = r["amplicon_WT"].translate(str.maketrans("ACGT", "TGCA"))[::-1]
            for direction, s in [("F", r["amplicon_WT"]), ("R", reverse)]:
                candidates.append((mapping(s, seq)[0], g, direction))
        best = max(candidates)
        assert best[1:] == (row["locus"], "F")
        ai = "ACGT".index(row["ALT"])
        assert np.isclose(100 * fractions[q, ai], float(row["ALT_height_pct"]))
        old_row = old_f[row["sample"]]
        old_record, _, _, _, old_frac = read_trace(OLD / old_row["file"])
        common = [(i, j, int(old_row["map_ref0_call0"][str(i)])) for i, j in mp.items()
                  if 35 <= i < len(ref["amplicon_WT"]) - 20 and abs(i - e) > 10
                  and str(i) in old_row["map_ref0_call0"]]
        for label, fractions0, quality0, indices in [
                ("old", old_frac, old_record.letter_annotations["phred_quality"], [v[2] for v in common]),
                ("new", fractions, record.letter_annotations["phred_quality"], [v[1] for v in common])]:
            ordered = np.sort(fractions0[indices], axis=1)
            mixed = 100 * np.mean(ordered[:, -2] / np.maximum(ordered[:, -1], 1e-8) >= .2)
            assert np.isclose(mixed, float(row[f"{label}_mixed_pct_matched"]))
            assert np.isclose(np.median(np.array(quality0)[indices]), float(row[f"{label}_median_Q_matched"]))
        for pos in ([145] if row["locus"] == "FANCF" else [126] if row["locus"] == "HEK3" else []):
            assert seq[mp[pos - 1]] == "A"
        verified.append({"sample": row["sample"], "sha256": row["sha256"]})
    qcs = {g: {k: float(np.median([float(r[k]) for r in new_rows if r["locus"] == g]))
               for k in ["old_median_Q_matched", "new_median_Q_matched", "old_mixed_pct_matched", "new_mixed_pct_matched"]}
           for g in ["FANCF", "EMX1", "HEK3"]}
    out = {"status": "PASS", "source_root": str(SOURCE),
           "gDNA_unit_and_plate_mapping": "用户于本次对话确认 ng/μL，第一组和第二组对应两板细胞",
           "gDNA_file_sha256": sha(dna_file), "gDNA_records": dna, "gDNA_summary": dna_summary,
           "source_files": {p.name: dict(Counter(f.suffix for f in p.iterdir() if f.is_file() and not f.name.startswith('.')))
                            for p in [OLD, NEW]},
           "old_raw_hashes_matched": 60, "new_raw_hashes_matched": 30,
           "unique_sequenced_samples": len({r["sample"] for r in new_rows}),
           "target_basecall_range": [min(int(r["target_call_pos1"]) for r in new_rows), max(int(r["target_call_pos1"]) for r in new_rows)],
           "target_Q_range": [min(int(r["target_Q"]) for r in new_rows), max(int(r["target_Q"]) for r in new_rows)],
           "new_all_targets_reference_major_base": True, "new_all_loci_and_directions_matched": True,
           "recomputed_paired_quality": qcs, "verified_new_samples": verified,
           "gel_interpretation": "逐图观察条带；原图无完整泳道标签，未从胶图推定各组产量或阴性对照合格率",
           "scope": "细胞样品、DNA定量、扩增与Sanger读出；不将荧光比例作为编辑效率"}
    (HERE / "核验记录.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ["status", "gDNA_summary", "source_files", "unique_sequenced_samples", "target_basecall_range", "target_Q_range", "recomputed_paired_quality"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
