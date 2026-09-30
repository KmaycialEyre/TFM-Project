"""Freeze the source-checked PCR design and its 60-to-12 sample manifest.

All DNA comes from the project, matched reference FASTAs, or the supplied
HI-GEAS bridge sequences. No wet-lab performance is inferred from these checks.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import re
import shutil
from pathlib import Path

from Bio import SeqIO

from design_genomic_primers import fasta, rc
from design_barcodes import RNA, hamming, lev, oligo_qc, pair_qc
from test_demux import test_manifest


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
WORK = Path(__file__).resolve().parent
OUT = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831"
BF = "ACACTCTTTCCCTACACGACGCTCTTCCGATCT"
BR = "GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCT"
LOCI = ["FANCF", "DNMT1", "HEK3", "EMX1"]
GROUPS = ["H", "MH", "ML", "L", "CTRL"]
LEVELS = {"H":"高", "MH":"中高", "ML":"中低", "L":"低", "CTRL":"对照"}
SAVED_BLAST = {
    "FANCF": ("primerblast_FANCF_3_v3", "20260831T100949Z"),
    "DNMT1": ("primerblast_DNMT1_7_v3", "20260831T093026Z"),
    "HEK3": ("primerblast_HEK3_1", "20260831T061903Z"),
    "EMX1": ("primerblast_EMX1_53_v3", "20260831T101747Z"),
}
REPLY = Path("/Users/kmaycial/Desktop/reply.txt")
GUIDE = Path("/Users/kmaycial/Library/Containers/com.tencent.xinWeChat/Data/Library/Caches/com.tencent.xinWeChat/2.0b4.0.9/c04c6a95e4bc93cd81441d143b0ad342/SaveTemp/1faefc20e14efe02b30fe68cf5ce5d8f/HI-GEAS操作指南-V3(2).pdf")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def max_run(seq):
    return max(len(m.group(0)) for m in re.finditer(r"(.)\1*", seq))


def evidence(path, note):
    path = Path(path)
    return {"path":str(path), "sha256":sha(path), "note":note}


def main():
    OUT.mkdir(exist_ok=True)
    (OUT/"核验证据").mkdir(exist_ok=True)
    (OUT/"分析脚本").mkdir(exist_ok=True)
    raw = json.loads((WORK/"barcode_design.json").read_text())
    source_path = ROOT/"workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_tfm_gradient16.json"
    source = json.loads(source_path.read_text())
    synthesis_path = ROOT/"workspace/wangheyi/湿实验/03_质粒与克隆/金斯瑞订单_C6362221G0/Fasta_Final C6362221G0.txt"
    constructs = fasta(synthesis_path)
    assert len(constructs) == 16
    assert list(raw["panel"]) == LOCI
    assert raw["panel_config_sha256"] == sha(WORK/"provisional_panel.json")
    assert raw["panel"]["EMX1"]["source"]["candidate"] == 53
    plasmids = dict(constructs)
    backbone_paths = list((ROOT/"workspace/wangheyi/湿实验/03_质粒与克隆/金斯瑞订单_C6362221G0/实际发送的质粒").glob("*.dna"))
    assert len(backbone_paths) == 2
    for path in backbone_paths:
        plasmids[path.name] = str(SeqIO.read(path, "snapgene").seq).upper()
    assert len(BF)==33 and len(BR)==34

    refs, pegrows, blastrows, checks = {}, [], [], []
    for locus in LOCI:
        p = raw["panel"][locus]["pair"]
        m = raw["panel"][locus]["metadata"]
        rows = [r for r in source["selected_records"] if r["locus"]==locus]
        assert len(rows)==4
        assert [r["gradient_level"] for r in rows] == ["高","中高","中低","低"]
        assert all(rows[i]["predicted_efficiency"] > rows[i+1]["predicted_efficiency"] for i in range(3))
        ref_path = WORK/f"{locus}_GRCh38_plus.fasta"
        ref_fasta = fasta(ref_path)
        assert len(ref_fasta)==1
        wt = next(iter(ref_fasta.values()))
        alt = m["source_programmed_edit"]
        assert wt == m["source_WT"] and sha(ref_path)==m["reference_fasta_sha256"]
        for ordinal,row in enumerate(rows, 1):
            flip = m["original_project_strand"] == "-"
            swt = rc(row["original_sequence_oriented"]) if flip else row["original_sequence_oriented"]
            salt = rc(row["edited_sequence_oriented"]) if flip else row["edited_sequence_oriented"]
            assert swt == wt and salt == alt
            matches = [name for name,dna in constructs.items()
                       if f"_{locus}-{ordinal}_" in name
                       and (row["pegrna"]+"TTTTTTT" in dna or rc(row["pegrna"]+"TTTTTTT") in dna)]
            assert len(matches)==1, (locus,ordinal,matches)
            pegrows.append({"locus":locus,"group":GROUPS[ordinal-1],"level":LEVELS[GROUPS[ordinal-1]],
                            "synthesis_ordinal":ordinal,"synthesis_name":matches[0],
                            "original_rank":row["rank"],"predicted_efficiency":row["predicted_efficiency"],
                            "design_id":row["design_id"],"pegrna":row["pegrna"],
                            "source_target_strand":row["target_strand"]})
        diff = [i for i,(a,b) in enumerate(zip(wt,alt)) if a!=b]
        assert len(wt)==len(alt) and diff==[m["source_edit_position_1"]-1]
        edit0 = diff[0]
        assert m["context_start"]+edit0 == m["genomic_edit_position_1"]
        s,e = p["forward_start_0"],p["reverse_binding_end_exclusive"]
        amp,amalt = wt[s:e],alt[s:e]
        f,r = p["forward"],p["reverse"]
        assert amp == p["amplicon_WT"] and amalt == p["amplicon_programmed_edit"]
        assert amp.startswith(f) and amp.endswith(rc(r))
        assert amalt.startswith(f) and amalt.endswith(rc(r))
        assert amp.count(f)==1 and amp.count(rc(r))==1
        assert len(amp)==p["product_length"]==p["amplicon_end"]-p["amplicon_start"]+1
        assert m["context_start"]+s == p["amplicon_start"]
        assert p["amplicon_start"]+p["edit_amplicon_position_1"]-1 == m["genomic_edit_position_1"]
        assert p["edit_cycle_R1"] == p["edit_amplicon_position_1"]+8
        assert p["edit_cycle_R2"] == len(amp)-p["edit_amplicon_position_1"]+9
        assert max(p["edit_cycle_R1"],p["edit_cycle_R2"]) <= 139
        assert p["full_pcr_product_length"] == len(amp)+83
        assert p["sequenced_insert_length"] == len(amp)+16
        assert min(p["edit_bases_after_forward_3prime"],p["edit_bases_before_reverse_3prime"]) >= 45
        assert 59 <= p["Tm_F"] <=62 and 59 <= p["Tm_R"] <=62 and abs(p["Tm_F"]-p["Tm_R"])<=1
        exact_plasmid = {}
        for side,core in [("F",f),("R",r)]:
            # Circular plasmids: include the last-to-first boundary as well.
            matched = [name for name,dna in plasmids.items()
                       if core in dna+dna[:len(core)-1] or rc(core) in dna+dna[:len(core)-1]]
            assert not matched, (locus,side,matched)
            exact_plasmid[side] = matched
            assert max_run(core)<=3
        prefix,stamp = SAVED_BLAST[locus]
        req_path,resp_path = WORK/f"{prefix}.request.json",WORK/f"{prefix}_{stamp}.json"
        req,resp = json.loads(req_path.read_text()),json.loads(resp_path.read_text())
        assert req["PRIMER_LEFT_INPUT"]==f and req["PRIMER_RIGHT_INPUT"]==r
        assert req["INPUT_SEQUENCE"]==wt
        txt = "\n".join(resp["text"])
        products = [int(v) for v in re.findall(r"product length\s*=\s*(\d+)",txt)]
        accessions = sorted(set(re.findall(r"\bNC_\d+\.\d+\b",txt)))
        assert products == [len(amp)] and accessions == [m["accession"]], (locus,products,accessions)
        assert re.search(rf"Template\s+{p['forward_genomic_5prime']}\s+\.{{{len(f)}}}\s+{p['forward_genomic_3prime']}",txt)
        assert re.search(rf"Template\s+{p['reverse_genomic_5prime']}\s+\.{{{len(r)}}}\s+{p['reverse_genomic_3prime']}",txt)
        assert "Min total mismatches\n3" in txt and "Min 3' end mismatches\n3" in txt
        assert req["MAX_TARGET_SIZE"]=="3000" and req["HITSIZE"]=="50000"
        assert req["WORD_SIZE"]=="7" and req["EVALUE"]=="30000"
        blast = {"locus":locus,"primer_pair_id":p["id"],"result_status":"Only the intended genomic product was reported under these search conditions",
                 "reported_product_lengths":products,"reported_accessions":accessions,
                 "url":resp["url"],"retrieved_utc":resp["retrieved_utc"],
                 "min_total_mismatches_displayed":3,"min_3prime_mismatches_in_last5_displayed":3,
                 "max_potential_product_bp":3000,"blast_hit_limit":50000,"word_size":7,"evalue":30000,
                 "ignore_mismatch_threshold":6,"database":"RefSeq Reference Genome Database, Homo sapiens",
                 "template_warning_interpretation":"Raw FASTA input causes the actual chromosome target to appear under potentially unintended templates; accession and coordinates were checked explicitly.",
                 "local_html":f"核验证据/PrimerBLAST_{locus}.html","request_sha256":sha(req_path),"result_sha256":sha(resp_path)}
        blastrows.append(blast)
        shutil.copy2(WORK/f"{prefix}_{stamp}.html",OUT/blast["local_html"])
        shutil.copy2(req_path,OUT/"核验证据"/f"PrimerBLAST_{locus}_request.json")
        shutil.copy2(ref_path,OUT/"核验证据"/ref_path.name)
        refs[locus] = {**m,**p,"reference_genome":"GRCh38.p14","coordinate_convention":"plus strand, 1-based closed",
                       "primer3_pair_id":p["id"],"programmed_edit_plus":f"{m['chromosome']}:{m['genomic_edit_position_1']} {m['ref_allele_plus']}>{m['alt_allele_plus']}",
                       "target_41nt_WT":wt[edit0-20:edit0+21],"target_41nt_edit":alt[edit0-20:edit0+21],
                       "target_41nt_annotation":wt[edit0-20:edit0]+f"[{wt[edit0]}>{alt[edit0]}]"+wt[edit0+1:edit0+21],
                       "NCBI_reference_url":f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id={m['accession']}&seq_start={m['context_start']}&seq_stop={m['context_end']}&rettype=fasta&retmode=text",
                       "exact_genomic_core_match_in_18_plasmids":exact_plasmid,
                       "primerblast_result":blast["local_html"]}
        checks.append({"check":f"{locus}: reference, intended SNP, four synthesized inserts, PCR geometry, saved Primer-BLAST", "status":"PASS"})

    assert len(raw["oligos"])==40 and len({o["sequence"] for o in raw["oligos"]})==40
    assert RNA.params_load_DNA_Mathews2004()
    recalculated_metric_count = 0
    oligos = []
    for o in raw["oligos"]:
        recalculated = oligo_qc(o["sequence"])
        assert recalculated is not None, o["oligo_id"]
        for k,v in recalculated.items():
            assert (math.isclose(v,o[k],abs_tol=1e-6) if isinstance(v,(int,float)) else v==o[k]), (o["oligo_id"],k)
            recalculated_metric_count += 1
        assert o["sequence"] == o["bridge"]+o["barcode"]+o["genomic_core"]
        assert o["bridge"] == (BF if o["direction"]=="F" else BR)
        assert len(o["sequence"])==o["length_nt"] and re.fullmatch(r"[ACGT]+",o["sequence"])
        assert Counter(o["barcode"])==Counter("AACCGGTT") and max_run(o["barcode"])<=2
        assert max_run(o["sequence"])<=3
        assert o["primer3_hairpin_window60_max_Tm_C"]<=48
        assert o["primer3_self_dimer_window60_full_partner_max_Tm_C"]<=45
        assert o["primer3_3prime_anchor60_vs_full_self_Tm_C"]<=35
        assert o["DNA_full_hairpin_60C_MFE_kcal_mol"]>=-3.000001
        assert o["self_exact_terminal_complement_nt"]<=5
        if o["self_exact_terminal_complement_nt"]==5:
            assert o["primer3_3prime_anchor60_vs_full_self_Tm_C"]<=25
        delta = o["DNA_full_homodimer_60C_MFE_kcal_mol"]-2*o["DNA_full_hairpin_60C_MFE_kcal_mol"]
        assert not(o["DNA_full_homodimer_terminal3_interstrand_pairs"]>=3 and delta < -6)
        oligos.append({**o,"without_bridge_sequence":o["barcode"]+o["genomic_core"],
                       "genomic_core_Tm_C":refs[o["locus"]]["Tm_"+o["direction"]],
                       "genomic_core_GC_percent":refs[o["locus"]]["GC_percent_"+o["direction"]],
                       "DNA_homodimer_minus_monomers_MFE_60C":delta,
                       "max_full_homopolymer":max_run(o["sequence"]),
                       "recommended_purification":"PAGE（建议统一规格；无必需5′修饰）",
                       "qc_status":"计算筛选通过；HeLa gDNA小试待做"})
    for p in raw["pair_metrics"]:
        stem = f"{p['locus']}_{p['barcode_id']}"
        full_f = next(o["sequence"] for o in oligos if o["oligo_id"]==stem+"_F")
        full_r = next(o["sequence"] for o in oligos if o["oligo_id"]==stem+"_R")
        recalculated = pair_qc(full_f,full_r)
        assert recalculated is not None, stem
        for k,v in recalculated.items():
            assert (math.isclose(v,p[k],abs_tol=1e-6) if isinstance(v,(int,float)) else v==p[k]), (stem,k)
            recalculated_metric_count += 1
        endtm = max(p["primer3_F_anchor60_vs_full_R_end_Tm_C"],p["primer3_R_anchor60_vs_full_F_end_Tm_C"])
        assert endtm<=35 and p["full_pair_exact_terminal_complement_nt"]<=5
        assert p["primer3_pair_dimer_window60_full_partner_max_Tm_C"]<=45
        if p["full_pair_exact_terminal_complement_nt"]==5:
            assert endtm<=25
        assert not(p["DNA_full_heterodimer_terminal3_interstrand_pairs"]>=3 and p["DNA_heterodimer_minus_monomers_MFE_60C"] < -6)
    codebook = []
    for locus in LOCI:
        cb = [b for b in raw["codebook"] if b["locus"]==locus]
        assert len(cb)==5
        metrics = {}
        for side in ("F","R"):
            tags = [b[f"{side}_tag_5to3"] for b in cb]
            assert len(set(tags))==5
            distances = [hamming(a,b) for i,a in enumerate(tags) for b in tags[i+1:]]
            editdist = [lev(a,b) for i,a in enumerate(tags) for b in tags[i+1:]]
            assert min(distances)>=5 and min(editdist)>=4
            assert all(sorted(Counter(t[i] for t in tags).values())==[1,1,1,2] for i in range(8))
            metrics[f"{side}_min_Hamming"] = min(distances)
            metrics[f"{side}_min_Levenshtein"] = min(editdist)
        codebook.extend([{**b,**metrics} for b in cb])

    samples,libraries = [],[]
    for gi,locus in enumerate(LOCI):
        r = refs[locus]
        cb = [b for b in codebook if b["locus"]==locus]
        for ri in range(3):
            library_id = f"LIB_{locus}_B{ri+1}"
            libraries.append({"library_id":library_id,"locus":locus,"biorep":ri+1,"group_count":5,
                              "sequenced_insert_length":r["sequenced_insert_length"],
                              "full_pcr_product_length":r["full_pcr_product_length"],
                              "genomic_amplicon_length":r["product_length"],
                              "recommended_read_mode":"PE150","raw_read_pairs_quota":40000,
                              "ideal_raw_pairs_per_group":8000,"external_index":"由生工分配并回填",
                              "target_fmol_per_group":None,
                              "submission_note":"已加生工新搭桥序列；双端8nt inline barcode，5组等摩尔混样；不打断，保留raw R1/R2及barcode；建议生工使用UDI外部index，先分12库，再按双端barcode拆5组。"})
            for gj,group in enumerate(GROUPS):
                b = cb[(gj+gi+2*ri)%5]
                peg = next((p for p in pegrows if p["locus"]==locus and p["group"]==group),None)
                plus = BF+b["F_tag_5to3"]+r["amplicon_WT"]+rc(b["R_tag_5to3"])+rc(BR)
                fo = next(o for o in oligos if o["oligo_id"]==f"{b['codebook_id']}_F")
                ro = next(o for o in oligos if o["oligo_id"]==f"{b['codebook_id']}_R")
                assert plus.startswith(fo["sequence"]) and plus.endswith(rc(ro["sequence"]))
                assert len(plus)==r["full_pcr_product_length"]
                samples.append({"sample_id":f"{locus}_B{ri+1}_{group}","library_id":library_id,
                                "locus":locus,"biorep":ri+1,"group":group,"level":LEVELS[group],
                                "synthesis_name":peg["synthesis_name"] if peg else "CTRL：按实际对照处理回填",
                                "synthesis_ordinal":peg["synthesis_ordinal"] if peg else None,
                                "original_rank":peg["original_rank"] if peg else None,
                                "predicted_efficiency":peg["predicted_efficiency"] if peg else None,
                                "design_id":peg["design_id"] if peg else None,
                                "barcode_id":b["barcode_id"],"codebook_id":b["codebook_id"],
                                "barcode_F":b["F_tag_5to3"],"barcode_R":b["R_tag_5to3"],
                                "forward_oligo_id":fo["oligo_id"],"reverse_oligo_id":ro["oligo_id"],
                                "genomic_forward":r["forward"],"genomic_reverse":r["reverse"],
                                "submission_F_without_bridge":fo["without_bridge_sequence"],
                                "submission_R_without_bridge":ro["without_bridge_sequence"],
                                "genomic_amplicon_length":r["product_length"],
                                "sequenced_insert_length":r["sequenced_insert_length"],
                                "full_pcr_product_length":r["full_pcr_product_length"],
                                "PCR_plate_well":f"{'ABCDE'[gj]}{gi*3+ri+1}",
                                "actual_gDNA_id":None,"purified_ng_per_uL":None,"available_uL":None,
                                "gel_QC":None,"pilot_QC":None,
                                "amplicon_ref_id_WT":f"{locus}_WT","amplicon_ref_id_edit":f"{locus}_EDIT",
                                "target_41nt_WT":r["target_41nt_WT"],"target_41nt_edit":r["target_41nt_edit"]})
    assert len(samples)==60 and len(libraries)==12
    assert len({s["sample_id"] for s in samples})==len({s["PCR_plate_well"] for s in samples})==60
    assert sorted(Counter(s["library_id"] for s in samples).values())==[5]*12
    for locus in LOCI:
        for group in GROUPS:
            assert len({s["barcode_id"] for s in samples if s["locus"]==locus and s["group"]==group})==3
    checks.extend([{"check":x,"status":"PASS"} for x in [
        "40 unique full-length oligos and 20 matched PCR pairs pass declared computational filters",
        "Eight-base barcodes: 50% GC, 2 of each nucleotide, per-cycle 20-40% balance, Hamming >=5, edit distance >=4",
        "60 sample IDs and PCR plate wells; 12 libraries, 5 groups each; 3 distinct barcode pairs per condition across biological replicates",
        "Exact genomic primer matches absent from 16 synthesis plasmids and 2 supplied circular backbones (not a mismatch-tolerant specificity search)",
    ]])

    source_rows = [evidence(source_path,"16 selected pegRNAs; FANCF PAM-disruption annotation in this source is corrected in the release notes"),
                   evidence(synthesis_path,"16 GenScript construct sequences, matched by locus/ordinal and pegRNA+7T terminator"),
                   evidence(REPLY,"Sangon reply: paired read quota, no fragmentation, bridge-compatible workflow")]
    # The WeChat temporary attachment may become unavailable after reading.
    # Retain the already-rendered page evidence; never invent a PDF checksum.
    if GUIDE.is_file():
        source_rows.append(evidence(GUIDE,"HI-GEAS supplied guide: exact bridge sequences and submission conventions"))
    else:
        source_rows.append({"path":str(GUIDE),"sha256":None,
                            "note":"本轮已阅读；交付时原微信临时路径无法再次访问，未取得完整PDF哈希。第1页留存图像另附，桥接序列与送样口径可复查。"})
    guide_image = WORK/"pdf/higeas-guide-01.png"
    source_rows.append(evidence(guide_image,"Rendered first page of the supplied HI-GEAS guide, retained before attachment path became unavailable"))
    shutil.copy2(guide_image,OUT/"核验证据/HI_GEAS_guide_page1.png")
    source_rows += [evidence(p,"Actual supplied SnapGene backbone") for p in backbone_paths]
    source_rows += [evidence(WORK/n,"Computational source or source-locked final panel") for n in
                    ["barcode_design.json","provisional_panel.json","design_short_primers.py","design_barcodes.py","design_locus_barcodes.py","short_genomic_primer_candidates_v3.json","build_release_data.py","demux_inline.py","test_demux.py"]]
    manifest = {"release_id":"TFM-PCR-INLINE-20260831-v1","status":"COMPUTATIONAL_QC_PASS_WET_LAB_PILOT_PENDING",
                "created_utc":datetime.now(timezone.utc).isoformat(),"species":"Homo sapiens","intended_cells":"HeLa; actual subline genotype not sequenced here",
                "loci":LOCI,"bridge_F":BF,"bridge_R":BR,"barcode_length":8,"architecture_5to3":"Sangon bridge + inline barcode + genomic primer",
                "references":refs,"pegrna_groups":pegrows,"oligos":oligos,"codebook":codebook,
                "pair_metrics":raw["pair_metrics"],"codebook_metrics":raw["codebook_metrics"],
                "samples":samples,"libraries":libraries,"primerblast":blastrows,"source_evidence":source_rows,
                "calculation_parameters":{k:raw[k] for k in ["primer3_version","vienna_version","DNA_parameter_set","DNA_structure_temperature_C","DNA_structure_salt_M","DNA_model_limit","primer3_conditions","limits","window60_limit"]},
                "limitations":["Reference-genome checks cannot establish actual HeLa primer-site alleles, copy number or absence of structural variation.",
                               "No SNP database screen or wet PCR validation has been performed.",
                               "Full-length DNA folding uses 1.021 M reference salt at 60 C, not calibrated PCR Mg/concentration; thresholds are design heuristics.",
                               "DNMT1 genomic cores have 5nt terminal complementarity; selected full pairs have low supplemental end Tm (maximum 22.82 C).",
                               "40000 raw pairs per library yields approximately 8000 per group only under equal pooling; fewer remain after filtering. These are not unique DNA molecules.",
                               "First eight cycles are barcode-balanced under equal pooling; downstream amplicon sequences remain low-diversity.",
                               "Inline codebooks are reused across biological replicates and are unique only within a correctly index-demultiplexed library; they cannot independently identify cross-library index hopping. Ask Sangon to use suitable unique dual indexes and filter invalid external index pairs.",
                               "Control treatment is unspecified and must be recorded; existing high/low labels refer to TFM prediction, not observations.",
                               "FANCF source PAM annotation corrected: TGG to GGG remains NGG. Synthesized intended allele is unchanged."],
                "validation":{"checks":checks,"thermodynamic_recalculation":{"status":"PASS","oligos":40,"matched_pairs":20,"numeric_and_structure_fields_rechecked":recalculated_metric_count,"DNA_parameter_set":RNA.last_parameter_file()}}}
    manifest_path = OUT/"design_release.json"
    write_json(manifest_path,manifest)
    demux = test_manifest(manifest_path.resolve())
    manifest["validation"]["synthetic_demultiplexing"] = demux
    manifest["validation"]["status"] = "PASS_COMPUTATIONAL_ONLY"
    write_json(manifest_path,manifest)
    write_json(OUT/"核验证据/computational_validation.json",manifest["validation"])
    write_json(OUT/"核验证据/primerblast_summary.json",blastrows)
    shutil.copy2(WORK/"demux_inline.py",OUT/"分析脚本/demux_inline.py")
    shutil.copy2(WORK/"test_demux.py",OUT/"分析脚本/test_demux.py")
    fasta_lines = []
    for locus,r in refs.items():
        for label,key in [("WT","amplicon_WT"),("EDIT","amplicon_programmed_edit")]:
            fasta_lines.append(f">{locus}_{label} {r['chromosome']}:{r['amplicon_start']}-{r['amplicon_end']} GRCh38_plus; {r['programmed_edit_plus']}; no_bridges_no_barcodes")
            fasta_lines.extend(r[key][i:i+80] for i in range(0,len(r[key]),80))
    (OUT/"amplicons_WT_and_EDIT.fasta").write_text("\n".join(fasta_lines)+"\n")
    print(json.dumps({"output":str(OUT),"oligos":len(oligos),"samples":len(samples),"libraries":len(libraries),"validation":manifest["validation"]},ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
