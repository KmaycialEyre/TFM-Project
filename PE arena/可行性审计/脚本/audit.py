"""Bounded source audit. No model inference, fitting, or FASTQ re-quantification.

Run with Python 3 + pandas/numpy/openpyxl. --extract rebuilds XLSX extracts.
All counts describe cached source snapshots; null means not established.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import itertools
import json
import platform

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "原始资料", ROOT / "结果"
OUT.mkdir(exist_ok=True)


def rc(s):
    return s.upper().translate(str.maketrans("ACGT", "TGCA"))[::-1]


def read(name, extracted=False):
    return pd.read_csv((OUT if extracted else RAW) / name,
                       sep="\t" if name.endswith(".tsv") else ",", low_memory=False)


def save(df, name):
    df.to_csv(OUT / name, index=False)


def key(df, cols):
    # JSON avoids ambiguous concatenation. These are audit keys, not approved CO IDs.
    return df[cols].astype(str).apply(lambda x: json.dumps(list(x), ensure_ascii=False), axis=1)


def groups(df, col, candidate_col):
    n = df.groupby(col)[candidate_col].nunique()
    return dict(n_groups=int(len(n)), n_groups_ge2=int((n >= 2).sum()),
                n_candidates_in_ge2=int(n[n >= 2].sum()))


def extract():
    import openpyxl
    for book, sheets in {
        "pridict2_supplement.xlsx": [("2", "pridict2_table2.csv.gz", None),
            ("7", "pridict2_table7.csv.gz", None), ("8", "pridict2_table8.csv.gz", None),
            ("12", "pridict2_table12.csv.gz", 7)],
        "pridict2_diverse_splits.xlsx": [(None, "pridict2_splits.csv.gz", None)]
    }.items():
        wb = openpyxl.load_workbook(RAW / book, read_only=True, data_only=True)
        for sheet, filename, width in sheets:
            ws = wb[sheet] if sheet else wb[wb.sheetnames[0]]
            rows = ws.iter_rows(values_only=True)
            header = next(rows)
            if width is None:
                width = max(i for i, v in enumerate(header) if v is not None) + 1
            data = [r[:width] for r in rows if any(v is not None for v in r[:width])]
            save(pd.DataFrame(data, columns=header[:width]), filename)
        wb.close()


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--extract", action="store_true")
    if args.parse_args().extract:
        extract()
    summary, panels, bridges, transforms = {}, [], [], []
    datasets = {}

    # PRIDICT2 publisher table: explicit source GN19 convention, no invented flank.
    p = read("pridict2_table2.csv.gz", True)
    p["candidate_key"] = p.pegRNA
    checks = []
    for r in p.to_dict("records"):
        w, m = r["wide_initial_target"], r["wide_mutated_target"]
        if not isinstance(w, str) or not isinstance(m, str):
            checks.append((False, False, False, False, False)); continue
        assert w in r["finaloligo"] or rc(w) in r["finaloligo"], "Reported reporter context not recovered in actual oligo"
        ps, pe = ast.literal_eval(r["PBSlocation"])
        ss, se = ast.literal_eval(r["protospacerlocation_only_initial"])
        rs, re = ast.literal_eval(r["RT_mutated_location"])
        target = w[pe-21:pe-21+74]
        gn19 = "G" + target[5:24]  # GenET MFE_Spacer uses G + spacer[1:].
        checks.append((r["spacer"][1:] == w[ss:se] and r["spacer"][0] == "G",
                       rc(r["PBS"]) == w[ps:pe], rc(r["RTT"]) == m[rs:re],
                       len(target) == 74 and rc(r["PBS"]) == target[21-len(r["PBS"]):21]
                       and gn19 == r["spacer"], w[se+1:se+3] == "GG"))
    p[["gn19_ok", "pbs_ok", "rtt_ok", "dp74_core_ok", "ngg"]] = checks
    p["input_core_ok"] = p[["gn19_ok", "pbs_ok", "rtt_ok", "dp74_core_ok", "ngg"]].all(axis=1)
    p["small_edit"] = p.Correction_Length.between(1, 3)
    p["window_pair_key"] = key(p, ["wide_initial_target", "wide_mutated_target"])
    p["guide_tuple"] = key(p, ["spacer", "PBS", "RTT"])
    # Name and graph group are separately reported; neither is declared a genomic locus.
    summary["pridict2"] = dict(rows=len(p), unique_barcodes=p.barcode.nunique(),
        unique_guides=p.pegRNA.nunique(), author_names=p.Name.nunique(),
        author_similarity_components=p.group.nunique(), input_core_ok=int(p.input_core_ok.sum()),
        small_edit_rows=int(p.small_edit.sum()),
        complete_WT99_verified_in_actual_oligo=int(p.wide_initial_target.notna().sum()),
        full_window_groups_ge2=groups(p[p.input_core_ok], "window_pair_key", "candidate_key")["n_groups_ge2"])
    p_conditions = ["HEKaverageedited", "K562averageedited", "K562MLH1dnaverageedited", "AdVaverageedited"]
    for label in p_conditions:
        q = p[p[label].notna()].copy()
        for stage, subset in [("label_present", q), ("DP_P2_core_intersection", q[q.input_core_ok & q.small_edit])]:
            panels.append(dict(source="PRIDICT2_Diverse", context=label, stage=stage,
                n_rows=len(subset), n_candidates=subset.candidate_key.nunique(),
                n_locus_proxy=subset.group.nunique(), locus_unit="author_similarity_component",
                n_names=subset.Name.nunique(), n_source_families=1,
                n_verified_genomic_loci=None,
                **groups(subset, "window_pair_key", "candidate_key")))
        datasets["P2_"+label] = q
    save(p[["barcode", "Name", "group", "candidate_key", "input_core_ok", "small_edit"] + p_conditions],
         "pridict2_row_audit.csv.gz")
    old = read("pridict2_splits.csv.gz", True)
    j = p.merge(old, on="barcode", suffixes=("_publisher", "_repository"), validate="one_to_one")
    version_rows = []
    for c in ["spacer", "PBS", "RTT", "wide_initial_target", "group", "HEKaverageedited", "K562averageedited"]:
        a, b = j[c+"_publisher"], j[c+"_repository"]
        both = a.notna() & b.notna()
        numeric = c.endswith("averageedited")
        changed = (~np.isclose(a[both].astype(float), b[both].astype(float), rtol=0, atol=1e-7)).sum() if numeric else (a[both] != b[both]).sum()
        version_rows.append(dict(field=c, joined_rows=len(j), both_nonmissing=int(both.sum()),
            different_at_1e7_tolerance=int(changed), one_side_missing=int((a.isna()!=b.isna()).sum()),
            max_abs_diff=float((a[both]-b[both]).abs().max()) if numeric else None))
    save(pd.DataFrame(version_rows), "pridict2_version_comparison.csv")
    # Distinct source-preserved genomic/train and physical reporter contexts, not interchangeable.
    summary["pridict2"]["publisher_train_window_matches_repository"] = int(
        j.wide_initial_train.eq(j.wide_initial_target_repository).sum())
    transforms.append(dict(source="PRIDICT2_Diverse", check="GN19_vs_19bp_annotation",
        denominator=29767, simple_success=0, semantic_success=int(p.gn19_ok.sum()),
        meaning="Literal full-spacer comparison versus documented leading-G convention; no model scores"))

    t7 = read("pridict2_table7.csv.gz", True)
    summary["pridict2_table7"] = dict(rows=len(t7), unique_guides=t7.pegRNA_sequence.nunique(),
        coordinate_sites=t7[["chromosome", "position"]].drop_duplicates().shape[0])
    for cell in ["K562", "HEK293T", "HepG2"]:
        a, b = cell+"_edited_percentage_endogenous", cell+"_edited_percentage_reporter"
        v = t7[t7[a].notna() & t7[b].notna()]
        bridges.append(dict(source="PRIDICT2_Table7", relation=cell+"_reporter_to_endogenous",
            n_pairs=len(v), n_designs=v.pegRNA_sequence.nunique(),
            n_sites=v[["chromosome", "position"]].drop_duplicates().shape[0],
            site_unit="reported_genomic_coordinate", n_source_families=1,
            cross_lab_measurement_bridge=False, qualification="paired_readout; context/protocol covariates still required"))
    t8 = read("pridict2_table8.csv.gz", True)
    t12 = read("pridict2_table12.csv.gz", True)
    summary["pridict2_table8"] = dict(rows=len(t8), columns=list(t8.columns))
    summary["pridict2_table12"] = dict(rows=len(t12), columns=list(t12.columns),
        nonmissing_by_column=t12.notna().sum().to_dict())

    # TP53: align actual oligo to target-bearing orientation; full sensor != endogenous context.
    t = read("p53_design.csv")
    tr = []
    for r in t.to_dict("records"):
        pbs = r["PBS"][::-1] if r["PAM_strand"] == "+" else r["PBS"]
        rtt = r["RTT"][::-1] if r["PAM_strand"] == "+" else r["RTT"]
        w = r["WT_sensor"] if r["protospacer"] in r["WT_sensor"] else rc(r["WT_sensor"])
        mut = r["CorrectEdit_sensor"] if w == r["WT_sensor"] else rc(r["CorrectEdit_sensor"])
        o = r["epegRNA_tevopreQ1_full"]
        oriented_o = o if w in o else rc(o)
        i, s = oriented_o.find(w), w.find(r["protospacer"])
        assert i >= 0 and s == 5
        start = i+s-4
        target = oriented_o[start:start+74]
        start99 = i+s-10
        # Do not use Python's negative slice behavior to fabricate missing flanks.
        p99 = start99 >= 0 and len(oriented_o[start99:start99+99]) == 99
        editlen = max(len(str(r["ref_allele"]).replace("-", "")), len(str(r["mut_allele"]).replace("-", "")))
        extension_ok = rtt+pbs == r["PBS_RTT_5to3"] and rtt+pbs in o
        pbs_ok = rc(pbs) == target[21-len(pbs):21]
        rtt_ok = rc(rtt) == mut[22:22+len(rtt)]  # target nick 21 -> sensor nick 22.
        tr.append(dict(peg_id=r["peg_id"], pbs_5to3=pbs, rtt_5to3=rtt,
            target74=target, target99_available=p99, extension_ok=extension_ok,
            pbs_ok=pbs_ok, rtt_sensor_ok=rtt_ok, dp_editlen=editlen,
            dp_core_ok=len(target)==74 and pbs_ok and extension_ok and rtt_ok and 1<=editlen<=3,
            simple_extension_ok=r["RTT"]+r["PBS"] == r["PBS_RTT_5to3"]))
    t = t.merge(pd.DataFrame(tr), on="peg_id", validate="one_to_one")
    t["candidate_key"] = key(t, ["protospacer", "pbs_5to3", "rtt_5to3"])
    t["guide_tuple"] = t.candidate_key
    t["variant_key"] = key(t, ["chr", "start", "end", "ref_allele", "mut_allele"])
    t["coordinate_key"] = key(t, ["chr", "start", "end"])
    t["decision_key"] = key(t, ["WT_sensor", "CorrectEdit_sensor", "variant_key"])
    baseline = read("p53_plasmid_unfiltered.csv").set_index("peg_id")
    repeat_rows = []
    for rep in [1, 2, 3]:
        un = read(f"p53_D16_R{rep}_unfiltered.csv").set_index("peg_id")
        b = read(f"p53_D16_R{rep}_backsub.csv").set_index("peg_id")
        assert b.index.is_unique and un.index.is_unique
        assert set(b.index) == set(t.peg_id)
        b["reconstructed_raw_pct"] = 100*b.correct_edit/b.Reads_aligned_all_amplicons.replace(0, np.nan)
        assert (b.Reads_aligned_all_amplicons == b.WT+b.correct_edit+b.byproduct_all).all()
        assert np.allclose(b.corr_perc[b.Reads_aligned_all_amplicons>0],
                           b.reconstructed_raw_pct.dropna(), atol=1e-10)
        correction = (b.corr_perc-baseline.loc[b.index,"corr_perc"]).clip(lower=0)
        assert np.allclose(correction, b.corr_perc_backsub, atol=1e-8)
        repeat_rows.append(dict(replicate=rep, original_rows=len(un), linked_clean_rows=len(b),
            zero_depth=int(b.Reads_aligned_all_amplicons.eq(0).sum()),
            depth_ge100=int(b.Reads_aligned_all_amplicons.ge(100).sum()),
            ratio_max_error=float((b.corr_perc-b.reconstructed_raw_pct).abs().max()),
            background_subtract_clip_max_error=float((correction-b.corr_perc_backsub).abs().max())))
        t = t.merge(b[["Reads_aligned_all_amplicons", "correct_edit", "corr_perc_backsub"]]
            .rename(columns={c:f"r{rep}_{c}" for c in ["Reads_aligned_all_amplicons", "correct_edit", "corr_perc_backsub"]}),
            left_on="peg_id", right_index=True, validate="one_to_one")
    depths = t[[f"r{i}_Reads_aligned_all_amplicons" for i in [1,2,3]]]
    t["n_reps_ge100"] = depths.ge(100).sum(axis=1)
    t["n_reps_positive_depth"] = depths.gt(0).sum(axis=1)
    # Sensitivity policies, not a claim that authors applied these to every figure.
    for stage, mask in [("any_positive_depth", t.n_reps_positive_depth>=1),
            ("atleast2_reps_ge100", t.n_reps_ge100>=2), ("all3_reps_ge100", t.n_reps_ge100==3),
            ("atleast2_reps_ge100_DP_core", (t.n_reps_ge100>=2)&t.dp_core_ok),
            ("atleast2_reps_ge100_DP_core_and_P2_99", (t.n_reps_ge100>=2)&t.dp_core_ok&t.target99_available)]:
        v = t[mask]
        panels.append(dict(source="TP53", context="A549_D16_no_nutlin", stage=stage,
            n_rows=len(v), n_candidates=v.candidate_key.nunique(), n_locus_proxy=v.coordinate_key.nunique(),
            locus_unit="reported_chr_start_end", n_verified_genomic_loci=None,
            n_variants=v.variant_key.nunique(), n_source_families=1,
            **groups(v, "decision_key", "candidate_key")))
    summary["tp53"] = dict(rows=len(t), source_variant_indices=t.variant_index.nunique(),
        genomic_edit_tuples=t.variant_key.nunique(), coordinate_tuples=t.coordinate_key.nunique(),
        genes=t.gene.nunique(), unique_guides=t.candidate_key.nunique(),
        simple_extension_ok=int(t.simple_extension_ok.sum()), extension_ok=int(t.extension_ok.sum()),
        pbs_ok=int(t.pbs_ok.sum()), rtt_sensor_ok=int(t.rtt_sensor_ok.sum()),
        recovered74=int(t.target74.str.len().eq(74).sum()), target99_available=int(t.target99_available.sum()),
        dp_core_ok=int(t.dp_core_ok.sum()))
    transforms.append(dict(source="TP53", check="RTT_PBS_direction", denominator=len(t),
        simple_success=int(t.simple_extension_ok.sum()), semantic_success=int(t.extension_ok.sum()),
        meaning="Raw RTT+PBS versus strand-aware reconstruction verified in actual oligo and sensor"))
    transforms.append(dict(source="TP53", check="target74", denominator=len(t), simple_success=0,
        semantic_success=int(t.target74.str.len().eq(74).sum()),
        meaning="60nt WT_sensor alone versus oriented full actual oligo; source-specific repair"))
    save(pd.DataFrame(repeat_rows), "tp53_replicate_qc.csv")
    save(t.drop(columns=["epegRNA_tevopreQ1_full"]), "tp53_row_audit.csv.gz")
    datasets["TP53"] = t
    pair = read("p53_sensor_endogenous.csv").dropna(subset=["Mutation"])
    for day in [3,7]:
        v = pair.dropna(subset=[f"Endogenous-D{day}", f"Sensor-D{day}"])
        bridges.append(dict(source="TP53_summary", relation=f"sensor_to_endogenous_D{day}",
            n_pairs=len(v), n_designs=None, n_sites=None, site_unit="mutation_name_only",
            n_source_families=1, cross_lab_measurement_bridge=False,
            qualification="summary lacks exact guide IDs; eight mutations do not establish eight matched designs"))

    # DeepPrime: reconstruct PBS/RTT from the native masked encoding; validate edit operation.
    for code, filename in [("DP_ClinVar", "dp_DeepPrime_dataset_final_Feat8.csv"),
        ("DP_A549_PE2max", "dp_DP_variant_A549_PE2max_Opti_221114.csv"),
        ("DP_293T_PE2", "dp_DP_variant_293T_PE2_Conv_220428.csv")]:
        d = read(filename)
        restored = []
        for r in d.to_dict("records"):
            w, m = r["WT74_On"], r["Edited74_On"]
            lo, hi = 21-r["PBSlen"], 21+r["RTlen"]
            ext = rc(m[lo:hi]); pbs=ext[-r["PBSlen"]:]; rtt=ext[:-r["PBSlen"]]
            ep, length = 20+r["Edit_pos"], r["Edit_len"]
            if r["type_sub"]: product = w[:ep]+m[ep:ep+length]+w[ep+length:]
            elif r["type_ins"]: product = w[:ep]+m[ep:ep+length]+w[ep:]
            else: product = w[:ep]+w[ep+length:]
            good = (len(w)==74 and len(m)==74 and set(m[lo:hi])<=set("ACGT")
                    and rc(pbs)==w[lo:21] and product[lo:hi]==m[lo:hi])
            restored.append((pbs,rtt,product,good,w[25:27]=="GG"))
        d[["pbs_5to3","rtt_5to3","product74_derived","input_core_ok","ngg"]] = restored
        d["candidate_key"] = key(d, ["WT74_On","pbs_5to3","rtt_5to3"])
        d["guide_tuple"] = key(d.assign(spacer=d.WT74_On.str[4:24]),["spacer","pbs_5to3","rtt_5to3"])
        d["decision_key"] = key(d, ["WT74_On","product74_derived"])
        summary[code] = dict(rows=len(d), unique_input_candidates=d.candidate_key.nunique(),
            known_target_windows=d.WT74_On.nunique(), core_valid=int(d.input_core_ok.sum()),
            ngg=int(d.ngg.sum()), folds=d.Fold.value_counts().to_dict(),
            label_nonmissing=int(d.Measured_PE_efficiency.notna().sum()))
        for stage, v in [("all_label_rows",d), ("NGG_core",d[d.ngg & d.input_core_ok]),
                         ("author_Test",d[d.Fold.astype(str)=="Test"])]:
            panels.append(dict(source=code, context=code, stage=stage, n_rows=len(v),
                n_candidates=v.candidate_key.nunique(), n_locus_proxy=v.WT74_On.nunique(),
                locus_unit="WT74_window_not_genomic_locus", n_source_families=1,
                n_verified_genomic_loci=None, **groups(v,"decision_key","candidate_key")))
        datasets[code] = d
        save(d[["No.","candidate_key","decision_key","Fold","input_core_ok","ngg","Measured_PE_efficiency"]], code+"_row_audit.csv.gz")

    # MinsePIE: pooled insertion / guide-frequency endpoint. Never interpret as per-guide p(edit).
    m = read("minsepie_results.tsv")
    small = read("minsepie_screendata.csv")
    batch_scaling=[]
    for target in ["CLYBL","EMX1","FANCF","HEK3"]:
        v=small[(small.target==target)&small.experiment.str.contains("293T")].copy()
        v["rep_mean"]=v[["percIns_R1","percIns_R2","percIns_R3"]].mean(axis=1)
        a=v[~v.experiment.str.endswith("_6")]; b=v[v.experiment.str.endswith("_6")]
        paired=a.merge(b,on=["target","insertion","HA","PBS","spacer"],suffixes=("_1","_2"),validate="one_to_one")
        factor=float((b.percIns/b.rep_mean.replace(0,np.nan)).median())
        reconstructed=float(paired.rep_mean_1.mean()/paired.rep_mean_2.mean())
        batch_scaling.append(dict(target=target,n_observed_shared_designs=len(paired),
            observed_set2_multiplier=factor,ratio_using_all_current_shared_rep_means=reconstructed,
            reconstructed_author_fit=False,reason="Original fitting subset and filtering order not identified; 140 designed common inserts is a literature count"))
        bridges.append(dict(source="MinsePIE",relation=target+"_Set1_to_Set2",n_pairs=len(paired),
            n_designs=len(paired),n_sites=1,site_unit="named_insertion_site",n_source_families=1,
            cross_lab_measurement_bridge=False,qualification="within-study library-batch bridge precedent; exact published fit not yet reproduced"))
    save(pd.DataFrame(batch_scaling),"minsepie_batch_scaling.csv")
    for code, v in [("MinsePIE_supp",m),("MinsePIE_screendata",small)]:
        v = v.copy()
        v["endpoint_key"] = key(v,["experiment","target","insertion"])
        repmean = v[["percIns_R1","percIns_R2","percIns_R3"]].mean(axis=1)
        discrepancy = (v.percIns-repmean).abs()>1e-7
        summary[code] = dict(rows=len(v), insert_sequences=v.insertion.nunique(), target_names=v.target.nunique(),
            experiments=v.experiment.nunique(), endpoint_keys=v.endpoint_key.nunique(),
            nonmissing_labels=int(v.percIns.notna().sum()), short_insert_rows=int(v.insertion.str.len().le(3).sum()),
            replicate_mean_mismatch_rows=int(discrepancy.sum()),
            replicate_mean_max_abs_diff=float((v.percIns-repmean).abs().max()))
        save(v.groupby("experiment").agg(n_rows=("name","size"), n_inserts=("insertion","nunique"),
            n_labels=("percIns","count")).reset_index(), code+"_experiment_counts.csv")
        if code.endswith("screendata"):
            v["candidate_key"] = key(v,["target","insertion","HA","PBS","spacer"])
            v["decision_key"] = v.endpoint_key
            panels.append(dict(source=code,context="12_experiments",stage="relative_endpoint_only",n_rows=len(v),
                n_candidates=v.candidate_key.nunique(),n_locus_proxy=v.target.nunique(),
                locus_unit="named_target",n_source_families=1,n_verified_genomic_loci=None,
                **groups(v,"decision_key","candidate_key")))
            for target in ["FANCF","HEK3"]:
                a=v[(v.target==target)&v.experiment.str.contains("HAP1_PBPE")]
                b=v[(v.target==target)&v.experiment.str.contains("HAP1dMLH1")]
                paired=a.merge(b,on=["target","insertion","HA","PBS","spacer"],validate="one_to_one")
                bridges.append(dict(source="MinsePIE",relation=target+"_HAP1_vs_dMLH1",n_pairs=len(paired),
                    n_designs=len(paired),n_sites=1,site_unit="named_insertion_site",n_source_families=1,
                    cross_lab_measurement_bridge=False,qualification="same-guide biological-context contrast; pooled relative endpoint"))
    # Exact design overlaps are exposure leads, not confirmation of lab/measurement compatibility.
    overlap = []
    for a,b in itertools.combinations(["P2_HEKaverageedited","TP53","DP_ClinVar","DP_A549_PE2max","DP_293T_PE2"],2):
        x,y=datasets[a],datasets[b]
        def gn19_keys(series):
            vals = [json.loads(z) for z in series]
            return {json.dumps(["G"+sp[1:],pb,rt]) for sp,pb,rt in vals}
        overlap.append(dict(source_a=a,source_b=b,key="spacer/PBS/RTT; GN19 collapse is a separate exposure lead",
            shared_exact_keys=len(set(x.guide_tuple)&set(y.guide_tuple)),
            shared_GN19_projection_keys=len(gn19_keys(x.guide_tuple)&gn19_keys(y.guide_tuple))))
    save(pd.DataFrame(overlap), "exact_guide_overlap.csv")
    exposure=[]
    overlap_examples=[]
    for code in ["DP_ClinVar","DP_A549_PE2max","DP_293T_PE2"]:
        d=datasets[code]; train=d[d.Fold.astype(str)!="Test"]; test=d[d.Fold.astype(str)=="Test"]
        corecols=["WT74_On","Edited74_On","PBSlen","RTlen","Edit_pos","Edit_len","RHA_len","type_sub","type_ins","type_del"]
        exact=test.merge(train,on=corecols,suffixes=("_test","_train"))
        for r in exact.to_dict("records"):
            overlap_examples.append(dict(source=code,No_test=r["No._test"],No_train=r["No._train"],
                y_test=r["Measured_PE_efficiency_test"],y_train=r["Measured_PE_efficiency_train"],
                match_rule="WT74/edited74/PBSlen/RTlen/Edit_pos/Edit_len/RHA_len/type"))
        exposure.append(dict(source=code, recipe="b97a1b7 train mode excludes literal Test",
            train_rows=len(train), author_test_rows=len(test),
            test_rows_without_exact_candidate_in_train=int((~test.candidate_key.isin(train.candidate_key)).sum()),
            test_rows_without_exact_WT74_in_train=int((~test.WT74_On.isin(train.WT74_On)).sum()),
            strictly_unseen_all_stages=None,
            reason="weight hashes, other training sources, near-locus identity and selection history not certified"))
    save(pd.DataFrame(exposure),"exposure_audit.csv")
    save(pd.DataFrame(overlap_examples),"deepprime_test_overlap_examples.csv")

    # Explicitly a feasibility matrix. Static reconstruction is not native acceptance.
    matrix=[]
    def matrix_row(source,context,variant,task,label_rows,core_rows,reason,
                   seen="unknown",strict=None,units=None,output="ranking_proxy_pending_endpoint_contract"):
        matrix.append(dict(source=source,context=context,model_variant=variant,task_id=task,
            n_label_rows=label_rows,n_static_core_rows=core_rows,
            n_decision_groups_ge2=units,n_native_accepted_rows=None,n_strictly_unseen_rows=strict,
            exposure_status=seen,output_status=output,qualification_reason=reason,
            asset_state="source_code_or_paper_audited; weight_and_native_inference_pending"))
    for label in p_conditions:
        q=datasets["P2_"+label]; common=q[q.input_core_ok&q.small_edit]
        head="HEK" if label=="HEKaverageedited" else "K562"
        matrix_row("PRIDICT2_Diverse",label,"PRIDICT2_AB_"+head,"B3",len(q),len(q),
            "Diverse designs reused in training; HEK/K562 source labels used, dn/AdV are condition-shift analyses",
            seen="source_design_seen; target_label_use_depends_on_context",output="source_native_score")
        matrix_row("PRIDICT2_Diverse",label,"DeepPrime_base_or_predeclared_FT","B3",len(q),len(common),
            "74/PBS/RTT/GN19/1-3bp static core; exact checkpoint and native feature reproduction pending")
        matrix_row("PRIDICT2_Diverse",label,"PRIDICT2_and_DeepPrime_panel","B1",len(q),len(common),
            "No >=2-guide groups under identical complete reported WT/product windows; loosened construct equality requires evidence",
            strict=0,units=0,output="no_current_strict_B1_groups")
    for code,variant in [("DP_ClinVar","DeepPrime_base_b97a1b7_recipe"),
        ("DP_A549_PE2max","DeepPrime_FT_A549_PE2max_b97a1b7_recipe"),
        ("DP_293T_PE2","DeepPrime_FT_293T_PE2_b97a1b7_recipe")]:
        d=datasets[code]
        matrix_row(code,code,variant,"R0",len(d),int(d.input_core_ok.sum()),
            "Author native folds reproduced as data membership only; no inference performed",seen="own_source_train_and_test_known")
        matrix_row(code,code,"PRIDICT2_AB_HEK_or_K562","B2",len(d),None,
            "NGG rows quantified separately; 74nt native DP table does not by itself certify P2 effective-window/annotation fidelity",
            seen="all_ClinVar_used_in_P2_pretraining" if code=="DP_ClinVar" else "published_external_benchmark; full_asset_history_pending",
            strict=0 if code=="DP_ClinVar" else None)
    tq=t[t.n_reps_ge100>=2]; td=tq[tq.dp_core_ok]
    matrix_row("TP53","A549_D16","DeepPrime_FT_A549_PE2max","B1",len(tq),len(td),
        "True oligo target74 and source-oriented PBS/RTT checked; epegRNA ignored by this variant must be declared; exact and near exposure audit pending",
        units=groups(td,"decision_key","candidate_key")["n_groups_ge2"])
    matrix_row("TP53","A549_D16","PRIDICT2_AB_HEK_and_K562_predeclared_heads","B1",len(tq),None,
        "99nt availability is only a conservative diagnostic; variable-length native effective-window route requires validation",
        units=groups(tq,"decision_key","candidate_key")["n_groups_ge2"])
    matrix_row("TP53","A549_D16","DeepPrime_PRIDICT2_common_panel","B1",len(tq),len(td[td.target99_available]),
        "Conservative sequence-ready subset, not a final shared-eligible panel; do not discard remaining rows solely for <99nt",
        units=groups(td[td.target99_available],"decision_key","candidate_key")["n_groups_ge2"])
    matrix_row("MinsePIE_screendata","12_experiments","MinsePIE_relative_original","B7",len(small),len(small),
        "Sequence inputs available; MMR and structural-reference artifacts still need native checks; task requires declared allowed insert products",
        seen="own_source_training_and_evaluation; deployed_membership_pending",output="relative_insertion_endpoint_only")
    matrix_row("MinsePIE_supp","32_experiments","any_absolute_efficiency_predictor","B2",len(m),0,
        "Pooled insertion/guide-frequency ratio cannot be deterministically inverted to individual candidate p(edit)",
        strict=0,output="incompatible_absolute_ground_truth")
    matrix_row("PRIDICT2_Table7","paired_cells","PRIDICT2_DP_ePRIDICT_separate_variants","B5",146,None,
        "56/56/54 within-study pairs; exact model support differs for 1bp versus 4bp edits; not a cross-lab bridge",
        seen="published_validation_and_model_combination_evidence")
    for variant,why in [
        ("OptiPrime_frozen_background_variant","Background factor/time assets and reused training sources need checkpoint-level audit"),
        ("PrimeNet_author_weight","Actual reporter integration/epigenetic inputs are not supplied by endogenous TP53 coordinates"),
        ("TFM_user_frozen_baseline","Unpublished existing model; same asset/IO/exposure requirements; no privileged assumptions")]:
        matrix_row("TP53","A549_D16",variant,"B1",len(tq),None,why,
            units=groups(tq,"decision_key","candidate_key")["n_groups_ge2"])
    save(pd.DataFrame(matrix),"source_model_task_matrix.csv")
    save(pd.DataFrame(panels), "panel_counts.csv")
    save(pd.DataFrame(bridges), "paired_evidence.csv")
    save(pd.DataFrame(transforms), "representation_recovery.csv")
    def serial(v):
        if isinstance(v,np.generic):return v.item()
        raise TypeError(type(v).__name__)
    (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=serial)+"\n")
    # Inventory every cached artifact; download URLs and hashes are independent of narrative claims.
    urls = {}
    for f in sorted(ROOT.glob("sources_*.json")):
        urls.update(json.loads(f.read_text()))
    files=[]
    for pth in sorted(RAW.iterdir()):
        if not pth.is_file():continue
        files.append(dict(file=pth.name,bytes=pth.stat().st_size,
            sha256=hashlib.file_digest(pth.open("rb"),"sha256").hexdigest(),
            url=urls.get(pth.name),snapshot_date="2026-09-12/13",
            scope="cached; quantitative use is defined by audit.py, not by existence"))
    save(pd.DataFrame(files), "source_manifest.csv")
    (OUT/"run_metadata.json").write_text(json.dumps(dict(python=platform.python_version(),pandas=pd.__version__,
        numpy=np.__version__, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope="structured table audit only; no weights/inference/training; no independent test set certified"),indent=2)+"\n")
    print(json.dumps(summary,ensure_ascii=False,default=serial,indent=2))


if __name__ == "__main__":
    main()
