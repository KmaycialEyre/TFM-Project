#!/usr/bin/env python3
"""Emit S06-A source×task eligibility YAML/CSV. Date 2026-09-26.

Does not copy Feat8/FASTQ/weights. Does not rewrite S01–S05.
Census numbers are independent observations, not accepted N.
"""
from __future__ import annotations

import csv
from pathlib import Path

import yaml

ST = {
    "B1": "S01.ST.B1.exact_edit_candidate_selection",
    "B2": "S01.ST.B2.matched_endpoint_precise_edit_prediction",
    "B3": "S01.ST.B3.cross_cell_editor_source_regime",
    "B5": "S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime",
    "B6P": "S01.ST.B6.product_purity",
    "B6O": "S01.ST.B6.offtarget_risk",
    "B7": "S01.ST.B7.scheme_or_ngRNA_selection",
    "INS": "S01.ST.INS.relative_insertion_abundance",
    "FUNC": "S01.ST.FUNC.functional_recovery",
    "SCREEN": "S01.ST.SCREEN.enrichment_or_dropout",
    "CELL": "S01.ST.CELL.edited_cell_fraction",
    "R0": "S01.ST.R0.native_replay_access_check",
}
IN = "可直接纳入"
REC = "需确定性恢复"
BR = "需桥接或补件"
NO = "当前不合格"
R1 = "REQ.R1.OBJECT_MEASUREMENT"
R2 = "REQ.R2.NECESSARY_FACTS"
R3 = "REQ.R3.LABEL_COMPARISON"
R4 = "REQ.R4.QUALIFIED_UNITS"
R5 = "REQ.R5.INDEPENDENCE"
NONE = "none_eligibility_is_not_acceptance"
VIEW = "unassigned_until_S07"
REPAIR_IN = (
    "S08–S09 生成实际资格与划分。本步不冻结 k/δ/划分/面板，不物化七表。"
    "可直接纳入 ≠ 基准已验收，也不是已开放主分析。"
)
REPAIR_REC = (
    "S07 写清来源转换与视图边界；S09 完成转换核验与 E1 后再生成资格。"
    "本步不执行桥接拟合，不物化七表。"
)
REPAIR_BR = (
    "指定补件；S07 仅在对象可联合后建桥接；S09 未通过前不进相关正式任务。"
    "本步不执行、不下载 SRA、不发明观测。"
)
REPAIR_NO = (
    "保留资源及原因，改审其他科学用途。不得放宽身份或侧翼凑组。"
    "本步不执行。"
)

FIELDS = [
    "eligibility_id",
    "source_family_id",
    "source_asset_id",
    "asset_role",
    "subexperiment_id",
    "scientific_task_id",
    "also_covers_task_ids",
    "endpoint_contract_id",
    "compatibility_view_id",
    "requirement_id",
    "match_state",
    "evidence_ref",
    "blocking_reason",
    "repair_action",
    "primary_blocker",
    "layer_counts_note",
]


def r(
    eid,
    family,
    asset,
    role,
    subexp,
    task,
    ec,
    req,
    state,
    evidence,
    blocking,
    repair,
    blocker,
    counts,
    also=None,
):
    return {
        "eligibility_id": eid,
        "source_family_id": family,
        "source_asset_id": asset,
        "asset_role": role,
        "subexperiment_id": subexp,
        "scientific_task_id": ST[task] if task in ST else task,
        "also_covers_task_ids": also or [],
        "endpoint_contract_id": ec,
        "compatibility_view_id": VIEW,
        "requirement_id": req,
        "match_state": state,
        "evidence_ref": evidence,
        "blocking_reason": blocking,
        "repair_action": repair,
        "primary_blocker": blocker,
        "layer_counts_note": counts,
    }


def main() -> None:
    rows = []
    rows.extend(pridict2_rows())
    rows.extend(deepprime_rows())
    rows.extend(tp53_rows())
    rows.extend(minsepie_rows())
    rows.extend(p0_rows())
    rows.extend(design_rows())
    rows.extend(unfetched_rows())

    seen = set()
    for row in rows:
        if row["eligibility_id"] in seen:
            raise SystemExit(f"duplicate id {row['eligibility_id']}")
        seen.add(row["eligibility_id"])
        if row["match_state"] not in {IN, REC, BR, NO}:
            raise SystemExit(row["match_state"])
        if row["match_state"] == IN and row["primary_blocker"] != NONE:
            raise SystemExit(f"IN row must have none blocker: {row['eligibility_id']}")

    out_dir = Path(__file__).resolve().parents[1]
    yaml_path = out_dir / "source_task_eligibility.yaml"
    csv_path = out_dir / "source_task_eligibility.csv"

    counts = {IN: 0, REC: 0, BR: 0, NO: 0}
    for row in rows:
        counts[row["match_state"]] += 1

    doc = {
        "meta": {
            "document": "source_task_eligibility",
            "date": "2026-09-26",
            "agent": "S06-A",
            "status": "S06_draft_A_unverified",
            "decision": "提案",
            "verification_status": "未验证",
            "task_eligible": False,
            "model_comparable": False,
            "native_reproduction_claimed": False,
            "compatibility_view_id_policy": VIEW,
            "scientific_task_id_namespace": "S01.ST.*",
            "s05_ts_is_not_scientific_task_id": True,
            "t01_t15_are_not_scientific_task_id": True,
            "four_audit_families_are_not_four_independent_test_sources": True,
            "census_counts_are_independent_observations_not_accepted_N": True,
            "direct_inclusion_is_not_accepted_baseline": True,
            "adapter_unwritten_is_not_data_missing": True,
            "did_not_read_v1_0": True,
            "did_not_copy_feat8_fastq_weights": True,
            "did_not_download_sra": True,
            "did_not_materialize_seven_tables": True,
            "did_not_freeze_k_delta_split_panel": True,
            "c1_c2_decision_must_be_提案_or_未验证": True,
            "match_state_vocabulary": [IN, REC, BR, NO],
            "requirement_priority": [R1, R2, R3, R4, R5],
            "primary_blocker_rule": (
                "未满足时取固定优先级中的第一项以闭合数量账目；"
                "可直接纳入时 primary_blocker=none_eligibility_is_not_acceptance。"
            ),
            "n_rows": len(rows),
            "match_state_counts": counts,
            "snapshot_refs": [
                "_drafts/A/snapshots/s06_a_focus_rulings_2026-09-26.json",
                "_drafts/A/snapshots/s06_a_eligibility_counts_2026-09-26.json",
            ],
            "readonly_inputs": [
                "第一层数据与特征工程执行指南.md#S06",
                "第三层多维评测执行指南.md#S06",
                "技术路线与执行步骤.md#S06",
                "S05_任务CO与任务合同/",
                "S04_科学对象与测量含义/endpoint_contracts.yaml",
                "S04_科学对象与测量含义/ambiguity_and_blocked.md",
                "S04_科学对象与测量含义/evaluation_units.md",
                "S04_科学对象与测量含义/E1分层报告.md",
                "S03_原始证据与版本冻结/native_reuse_graph.md",
                "S02_数据来源与模型注册/resource_registry.yaml",
                "S02_数据来源与模型注册/接入优先级.md",
                "可行性审计/可比性与独立评测可行性审计.md",
            ],
        },
        "rows": rows,
    }
    yaml_path.write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["also_covers_task_ids"] = ";".join(out["also_covers_task_ids"])
            writer.writerow(out)

    print(f"wrote {yaml_path.name} n={len(rows)} {counts}")


def pridict2_rows():
    fam = "SF.PRIDICT2.MATHIS2024"
    ev_div = (
        "S04 EC.PRIDICT2.DIVERSE.library_precise_edit.v0; "
        "S05 任务合同.md 例2; "
        "S05 snapshots diverse_b2_b3_shared_barcode_2026-09-23.json; "
        "S04 BLK.DIVERSE.B1.FULLWIN / AMB.WINDOW.TRAIN"
    )
    c_div = (
        "独立观察非已验收N：sheet2 行 29803；完整99nt窗对 29767 且全部唯一；"
        "n_groups_ge2=0；Name>1窗 11262；HEK空 7184；K562空 7051；"
        "barcode内连 splits 22956。位点代理 unknown（Name/group≠位点）。"
        "独立来源=1（本族 Diverse），不是四个审计族之一的新来源。"
    )
    out = [
        r("EL.P2.DIV.B1", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B1",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R4, NO, ev_div,
          "硬限制：保守完整99nt窗 0 个多候选组，B1指标与随机闭式均无定义。"
          "不得按Name并池，不得放宽侧翼凑组。这不是缺下载。",
          REPAIR_NO, R4, c_div),
        r("EL.P2.DIV.B2", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B2",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R5, IN, ev_div,
          "无阻断：原生处理后百分比与barcode/99nt物理窗已有证据。"
          "HEK空=未测，不得填0。不可反演三类分母。禁止与TP53/Feat8共同MAE。"
          "物理窗与训练窗分列。adapter未写不得回写为数据缺失。",
          REPAIR_IN, NONE, c_div),
        r("EL.P2.DIV.B3", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B3",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R5, IN, ev_div,
          "本轴不依赖保守B1组池。同一barcode的HEK与K562是不同context观测，不是两个终点，也不是两个独立来源。"
          "四背景行数不可相加。无交叉设计时不解释为可识别细胞净效应。",
          REPAIR_IN, NONE, c_div),
        r("EL.P2.DIV.B5", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B5",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R1, NO, ev_div,
          "Diverse是pooled reporter文库，不是sensor→内源/原代/体内配对材料。B5改看sheet7/体内专表。",
          REPAIR_NO, R1, c_div),
        r("EL.P2.DIV.B6P", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B6P",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R3, NO, ev_div,
          "发布百分比无类别计数，不能重建纯度分母。不得由效率头变换制造纯度。",
          REPAIR_NO, R3, "类别计数 unknown；独立来源不增加。"),
        r("EL.P2.DIV.B6O", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B6O",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R1, NO, ev_div,
          "无已取PE脱靶频率表。", REPAIR_NO, R1, "脱靶位点分母 unknown。"),
        r("EL.P2.DIV.B7", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "B7",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R1, NO, ev_div,
          "四族无ngRNA实测列。PE3只是背景，不是本卡可变动作。",
          REPAIR_NO, R1, "方案级整体测量 unknown。"),
        r("EL.P2.DIV.INS", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "INS",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R1, NO, ev_div,
          "不是相对插入丰度合同。INS只挂MinsePIE percIns。",
          REPAIR_NO, R1, c_div),
        r("EL.P2.DIV.FUNC_SCREEN_CELL", fam, "A.CACHE.026#sheet2", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "FUNC",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R1, NO, ev_div,
          "无功能/筛选/细胞比例真值。不得用averageedited填补。",
          REPAIR_NO, R1, "功能/筛选/细胞分母 unknown。",
          also=[ST["SCREEN"], ST["CELL"]]),
        r("EL.P2.DIV.R0", fam, "A.CACHE.026#sheet2;A.CACHE.025", "measured_library_plus_splits",
          "SE.DIVERSE_HEK293T_K562_BACKGROUNDS", "R0",
          "EC.PRIDICT2.DIVERSE.library_precise_edit.v0", R2, REC, ev_div,
          "重放材料与splits存在，但R0拟合的是物理窗还是训练窗=unknown，不得挑相关更高者。"
          "官方函数blocked、adapter未写是工程未接通，不得回写为数据缺失。不宣称原生已复现。",
          REPAIR_REC, R2, c_div + " R0窗口身份 unknown。"),
    ]

    ev7 = (
        "S04 EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0; "
        "S05 任务合同/cross_source 例5; S04 BLK.SHEET7.PRED / I.L1.PAIR.SHEET7"
    )
    c7 = (
        "独立观察非已验收N：sheet7 行 146。"
        "可行性审计配对线索 K562 56 / HEK293T 56 / HepG2 54，"
        "不得相加为新guide或三个独立来源。配对完整性 uncertified。位点代理=表内坐标，未认证。"
    )
    out += [
        r("EL.P2.S7.B1", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "B1",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R4, NO, ev7,
          "同行多细胞/位置是背景不同的观测，不是固定构建多候选组。不得按坐标名top-k。",
          REPAIR_NO, R4, c7),
        r("EL.P2.S7.B2", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "B2",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R5, IN, ev7,
          "内源与reporter百分比分列、各自可作来源内B2。"
          "预测列必须隔离。禁止共同MAE或写成尺度已统一。",
          REPAIR_IN, NONE, c7),
        r("EL.P2.S7.B3", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "B3",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R5, IN, ev7,
          "细胞列是context，不是新实验。同研究内可叠加B3；不是新source_family。",
          REPAIR_IN, NONE, c7),
        r("EL.P2.S7.B5", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "B5",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R2, BR, ev7,
          "配对键在表内，但配对完整性未认证，不能当已统一尺度的sensor→内源正式轴。"
          "局部配对不外推跨实验室。",
          REPAIR_BR, R2, c7),
        r("EL.P2.S7.OTHER_EXT", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "B6P",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R1, NO, ev7,
          "无纯度/脱靶/ngRNA/相对插入/功能真值。",
          REPAIR_NO, R1, "扩展终点分母 unknown。",
          also=[ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.P2.S7.R0", fam, "A.CACHE.026#sheet7", "reporter_endogenous_pairing_table",
          "SE.REPORTER_ENDOGENOUS_PAIRING", "R0",
          "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0", R2, REC, ev7,
          "表内预测列只可工程核验，不得当测量。官方函数blocked是工程问题。不宣称原生已复现。",
          REPAIR_REC, R2, c7),
    ]

    ev12 = (
        "S04 EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0; S04 BLK.TRIP.LUT; "
        "S05 任务合同 paused TRIP; S03 P1.2"
    )
    c12 = (
        "独立观察非已验收N：sheet12 行约1202，PE非空1182。"
        "不能当上千种guide的B1池。完整实际整合LUT unknown。坐标不得当源基因组LUT。"
    )
    out += [
        r("EL.P2.S12.B2", fam, "A.CACHE.026#sheet12", "trip_unverified_lut_table",
          "SE.TRIP_K562_ACTUAL_INTEGRATION", "B2",
          "EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0", R3, NO, ev12,
          "S05禁止该EC进入B2。ABE/BE/Cas9列不得混成PE真值。",
          REPAIR_NO, R3, c12, also=[ST["B1"]]),
        r("EL.P2.S12.B5", fam, "A.CACHE.026#sheet12", "trip_unverified_lut_table",
          "SE.TRIP_K562_ACTUAL_INTEGRATION", "B5",
          "EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0", R2, BR, ev12,
          "有barcode+chr+pos，但不能认证完整实际整合LUT。位置任务暂停。缺完整LUT写需补件，不发明整合位置。",
          REPAIR_BR, R2, c12),
        r("EL.P2.S12.OTHER", fam, "A.CACHE.026#sheet12", "trip_unverified_lut_table",
          "SE.TRIP_K562_ACTUAL_INTEGRATION", "B3",
          "EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0", R2, BR, ev12,
          "位置未认证前不开放跨条件正式轴。B6/B7/INS/FUNC无对应真值。",
          REPAIR_BR, R2, c12,
          also=[ST["B6P"], ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"], ST["R0"]]),
    ]

    ev8 = "S04 EC.PRIDICT2.SHEET8.nonPE_exclude.v0; S05 forbidden EC; S03 sheet8 native_non_pe_control"
    c8 = "独立观察非已验收N：51行，ABE8e/BE4max/Cas9各17。不增加PE独立来源。"
    out += [
        r("EL.P2.S8.PE", fam, "A.CACHE.026#sheet8", "native_non_pe_control",
          "SE.ABE_BE_CAS9_EXCLUDE_FROM_PE_TRUTH", "B2",
          "EC.PRIDICT2.SHEET8.nonPE_exclude.v0", R1, NO, ev8,
          "非PE对照，排除出PE真值。不得进入B1/B2/INS。",
          REPAIR_NO, R1, c8,
          also=[ST["B1"], ST["B3"], ST["B5"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.P2.S8.R0", fam, "A.CACHE.026#sheet8", "native_non_pe_control",
          "SE.ABE_BE_CAS9_EXCLUDE_FROM_PE_TRUTH", "R0",
          "EC.PRIDICT2.SHEET8.nonPE_exclude.v0", R1, NO, ev8,
          "可作排除对照登记，不能当PE原生重放真值。",
          REPAIR_NO, R1, c8),
    ]

    out.append(
        r("EL.P2.VIVO.B5", fam, "files_not_fetched", "dedicated_in_vivo_table_missing",
          "SE.PRIMARY_OR_IN_VIVO_INSTALL", "B5",
          "EC.PRIDICT2.INVIVO.unknown_missing_files.v0", R2, BR,
          "S04 EC.PRIDICT2.INVIVO.unknown_missing_files.v0; S05 paused in-vivo table",
          "体内专表未单独缓存。缺文件→需补件。不发明原代/体内观测。HAP1≠原代T不适用于本行，但原代主张仍缺材料。",
          REPAIR_BR, R2,
          "行/设计/组/位点/独立来源全部 unknown（文件未取）。",
          also=[ST["B2"], ST["FUNC"], ST["CELL"]])
    )
    return out


def deepprime_rows():
    fam = "SF.DEEPPRIME.YU2023"
    evc = (
        "S04 EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0; "
        "S03 native_reuse_graph R015; S04 BLK.CLINVAR.JOINT_UNSEEN / AMB.DP.ZERO; "
        "S05 任务合同 ClinVar硬限制。S04只读Feat8首行，未复制全表。"
    )
    cc = (
        "库存独立观察非已验收N：Feat8 约288793行；非Test 259910、Test 28883（配方成员，不是生物重复）。"
        "WT74种类与位点代理 unknown（WT74≠基因组位点）。"
        "独立来源：本族ClinVar文库=1。对PRIDICT2是R015派生监督，不增加PRIDICT2独立测试来源。"
    )
    out = [
        r("EL.DP.CV.B1", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B1",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R4, NO, evc,
          "Fold是配方成员不是生物决策组。无固定构建多候选组合同。不得按ClinVar ID并池。",
          REPAIR_NO, R4, cc),
        r("EL.DP.CV.B2.SOURCE", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B2",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R5, IN, evc,
          "来源内、本EC族的处理后效率事实与原生终点已有证据。"
          "不可反演三类分母；Feat8的0=未知分母处理后0，不得与D16零对齐合并。"
          "本行不是PRIDICT2新监督，也不是共同未见。禁止共同MAE。",
          REPAIR_IN, NONE, cc),
        r("EL.DP.CV.B2.P2UNSEEN", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B2",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R5, NO, evc,
          "R015永久复用边：Feat8被PRIDICT2 Model B用作监督（含原Test）。"
          "不能当PRIDICT2新监督或二者共同未见。四个审计族≠四个独立测试来源。",
          REPAIR_NO, R5, cc),
        r("EL.DP.CV.B3", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B3",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R1, NO, evc,
          "ClinVar主表不是跨细胞/编辑器交叉设计。Small与FineTune另审。",
          REPAIR_NO, R1, cc),
        r("EL.DP.CV.B5", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B5",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R1, NO, evc,
          "HT reporter处理后表，不是sensor→内源配对。",
          REPAIR_NO, R1, cc),
        r("EL.DP.CV.EXT", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "B6P",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R3, NO, evc,
          "无类别计数、无PE脱靶频率、无ngRNA、非相对插入、无功能/筛选/细胞分母。",
          REPAIR_NO, R3, "扩展终点 unknown。",
          also=[ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.DP.CV.R0", fam, "A.CACHE.009", "clinvar_processed_ht_not_copied",
          "SE.HT_CLINVAR_LIBRARY", "R0",
          "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0", R5, IN, evc,
          "Feat8可作R0/合法学习来源候选与工程身份，不是独立科学测试，也不是PRIDICT2新监督。"
          "官方函数blocked、adapter未写是工程未接通。不宣称原生已复现。",
          REPAIR_IN, NONE, cc + " 工程身份 only。"),
    ]

    ev293 = (
        "S04 EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0; S04 AMB.CELL.OPTI对照；"
        "可行性审计 Small Test键重叠独立观察11"
    )
    c293 = (
        "独立观察非已验收N：库存约4064行。同研究非子来源。"
        "Test与非Test序列键重叠独立观察11。位点代理=WT74，不是基因组位点。"
        "独立来源不因Small表增加。"
    )
    ev549 = "S04 EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0; 文件名Opti≠SF.OPTIPRIME"
    c549 = (
        "独立观察非已验收N：库存约4107行。同研究A549 PE2max。"
        "Test键重叠独立观察11。Small两表共享精确设计键独立观察3914，不是两个独立来源。"
    )
    out += [
        r("EL.DP.S293.B1", fam, "A.CACHE.010", "small_hek293t_processed",
          "SE.SMALL_HEK293T", "B1",
          "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0", R4, NO, ev293,
          "无固定构建多候选组合同。不同No.可同输入不同测量，不得按张量去重，也不得当B1组。",
          REPAIR_NO, R4, c293),
        r("EL.DP.S293.B2", fam, "A.CACHE.010", "small_hek293t_processed",
          "SE.SMALL_HEK293T", "B2",
          "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0", R5, IN, ev293,
          "来源内本EC可分层容纳。与ClinVar/A549禁止共同MAE。同研究不是新source_family。",
          REPAIR_IN, NONE, c293),
        r("EL.DP.S293.B3", fam, "A.CACHE.010", "small_hek293t_processed",
          "SE.SMALL_HEK293T", "B3",
          "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0", R5, IN, ev293,
          "可与同研究A549表作细胞/编辑器轴叠加，前提是底层B2分层成立。"
          "不是FineTune已覆盖。Test重叠留给S08暴露，不是本步数据缺失。",
          REPAIR_IN, NONE, c293),
        r("EL.DP.S293.R0", fam, "A.CACHE.010", "small_hek293t_processed",
          "SE.SMALL_HEK293T", "R0",
          "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0", R2, REC, ev293,
          "表可作为工程身份。官方函数blocked是工程问题。不宣称原生已复现。",
          REPAIR_REC, R2, c293),
        r("EL.DP.S293.EXT", fam, "A.CACHE.010", "small_hek293t_processed",
          "SE.SMALL_HEK293T", "B5",
          "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0", R1, NO, ev293,
          "Small 293T无sensor→内源配对，也无纯度/脱靶/ngRNA/相对插入/功能/筛选/细胞分母。",
          REPAIR_NO, R1, "扩展终点 unknown。",
          also=[ST["B6P"], ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.DP.SA549.B1", fam, "A.CACHE.011", "small_a549_processed",
          "SE.SMALL_A549", "B1",
          "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0", R4, NO, ev549,
          "同293T：无固定构建多候选组。文件名Opti不是OptiPrime实验。",
          REPAIR_NO, R4, c549),
        r("EL.DP.SA549.B2", fam, "A.CACHE.011", "small_a549_processed",
          "SE.SMALL_A549", "B2",
          "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0", R5, IN, ev549,
          "来源内本EC可分层容纳。不是OptiPrime新测，PBS=13硬限制也不因本表解除。",
          REPAIR_IN, NONE, c549),
        r("EL.DP.SA549.B3", fam, "A.CACHE.011", "small_a549_processed",
          "SE.SMALL_A549", "B3",
          "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0", R5, IN, ev549,
          "与293T互为同研究轴，不增加独立来源。FineTune映射仍缺，不得写已覆盖跨细胞/编辑器全集。",
          REPAIR_IN, NONE, c549),
        r("EL.DP.SA549.R0", fam, "A.CACHE.011", "small_a549_processed",
          "SE.SMALL_A549", "R0",
          "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0", R2, REC, ev549,
          "工程身份可审。官方函数blocked是工程问题。不宣称原生已复现。",
          REPAIR_REC, R2, c549),
        r("EL.DP.SA549.EXT", fam, "A.CACHE.011", "small_a549_processed",
          "SE.SMALL_A549", "B5",
          "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0", R1, NO, ev549,
          "Small A549无sensor→内源配对，也无纯度/脱靶/ngRNA/相对插入/功能/筛选/细胞分母。",
          REPAIR_NO, R1, "扩展终点 unknown。",
          also=[ST["B6P"], ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.DP.FT.B3", fam, "files_not_fetched", "finetune_runmap_missing",
          "SE.ADDITIONAL_CELL_EDITOR_CONDITIONS", "B3",
          "EC.DEEPPRIME.FINETUNE.unknown_missing_runmap.v0", R2, BR,
          "S04 EC.DEEPPRIME.FINETUNE.unknown_missing_runmap.v0; S04 BLK.FINETUNE.RUNMAP; S05 FineTune暂停已覆盖",
          "条件→run映射未取。暂停「已覆盖跨细胞/编辑器」。缺文件→需补件，不发明条件标签。",
          REPAIR_BR, R2,
          "行/设计/组/位点 unknown。不得把两个BioProject标题写成已映射。",
          also=[ST["B2"], ST["R0"]]),
        r("EL.DP.FT.OTHER", fam, "files_not_fetched", "finetune_runmap_missing",
          "SE.ADDITIONAL_CELL_EDITOR_CONDITIONS", "B1",
          "EC.DEEPPRIME.FINETUNE.unknown_missing_runmap.v0", R2, BR,
          "S04 BLK.FINETUNE.RUNMAP",
          "映射未到前不审B1/B5/扩展真值。不发明观测。",
          REPAIR_BR, R2, "unknown。",
          also=[ST["B5"], ST["B6P"], ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
    ]
    return out


def tp53_rows():
    fam = "SF.TP53.GOULD2024"
    evd = (
        "S04 EC.TP53.DESIGN.pegg_score_not_measurement.v0; "
        "S05 共享身份约定；S03 A.CACHE.049"
    )
    cd = (
        "独立观察非已验收N：设计行28219；construct键3850；"
        "≥2 peg_id 的键3740。单基因。PEGG_score不是测量。"
        "位点代理：作者variant_index/坐标元组不是已证明独立位点。独立来源=1。"
    )
    evu = (
        "S04 EC.TP53.D16.unfiltered_counts.v0; S04 BLK.TP53.ZERO; "
        "S05 任务合同/cross_source 例1; "
        "S05 snapshots tp53_b1_b2_shared_observations_2026-09-23.json / s05_a_independent_probe_2026-09-23.json; "
        "S04 E1分层报告；可行性审计仅作风险约束"
    )
    cu = (
        "独立观察非已验收N：D16 R1行28674（含不在clean设计的455）；"
        "设计连接后construct≥2且入D16的组3740；aligned>0的组3054。"
        "unfiltered R1零对齐6386。读深规则「至少两重复各≥100」留下12445是敏感性观察，"
        "不是已验收筛选分母，也不是已开放主分析N。"
        "位点重叠关系 unknown。单基因不支持全基因组代表性。独立来源=1。"
    )
    evb = (
        "S04 EC.TP53.D16.backsub.v0 parent=unfiltered; "
        "S05 两EC可分别成组不可混组"
    )
    cb = (
        "requant_copy，不是新实验。设计键backsub公式失败0（独立观察28219×3）。"
        "backsub/设计子集R1 aligned=0且WT_perc_backsub=100 独立观察5934，"
        "不是unfiltered全表6386，也不是已验收N。"
    )
    out = [
        r("EL.TP.DES.B1", fam, "A.CACHE.049", "design_only",
          "SE.TP53_SINGLE_GENE_SENSOR", "B1",
          "EC.TP53.DESIGN.pegg_score_not_measurement.v0", R3, REC, evd,
          "设计表恢复construct键与PBS/RTT，本身无编辑真值。"
          "见到多候选组键≠B1基准已成立。须与D16测量连接后才能审组。",
          REPAIR_REC, R3, cd),
        r("EL.TP.DES.B2", fam, "A.CACHE.049", "design_only",
          "SE.TP53_SINGLE_GENE_SENSOR", "B2",
          "EC.TP53.DESIGN.pegg_score_not_measurement.v0", R3, NO, evd,
          "PEGG_score不得填补编辑真值，也不得进B1/B2标签。",
          REPAIR_NO, R3, cd,
          also=[ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.TP.D16U.B1", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B1",
          "EC.TP53.D16.unfiltered_counts.v0", R4, REC, evu,
          "固定构建(WT_sensor,CorrectEdit_sensor)×A549×D16无Nutlin×本EC下，"
          "S05见到多候选组，故可开发候选版本；本步裁定为需确定性恢复，不是可直接纳入，更不是已验收基准。"
          "正式开放前还缺：逐组构建/终点核验、重叠位点关系、暴露账、读深分母冻结。"
          "3740/3054不得写成已验收N或已开放主分析。零对齐行不得进真值池。单基因。"
          "B2单设计预测与本行分开。",
          REPAIR_REC, R4, cu),
        r("EL.TP.D16U.B2", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B2",
          "EC.TP53.D16.unfiltered_counts.v0", R5, IN, evu,
          "来源内、本EC的计数与corr_perc合同已有证据（恒等式失败0）。"
          "零对齐=定义未知，不得填实测零。与B1分开：本行不要求组已验收。"
          "启发式74nt≠DeepPrime WT74，该入口required_missing是模型侧，不得回写为数据缺失，禁止hg38补侧翼。"
          "12445不是已验收分母。单基因。禁止共同MAE。",
          REPAIR_IN, NONE, cu),
        r("EL.TP.D16U.B3", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B3",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "D16未加Nutlin只有A549一背景，不能单独构成跨细胞/编辑器/来源轴。",
          REPAIR_NO, R1, cu),
        r("EL.TP.D16U.B5", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B5",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "D16是sensor计数，不是已认证内源/原代配对。8行名称表与D3另审。",
          REPAIR_NO, R1, cu),
        r("EL.TP.D16U.B6P", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B6P",
          "EC.TP53.D16.unfiltered_counts.v0", R2, REC, evu,
          "三类计数可使纯度从本EC重建，故有候选资源；不建主任务。"
          "产物窗口/类别完备/检测范围尚未按任务冻结。不得与B2主指标互换。",
          REPAIR_REC, R2, cu + " 纯度合格N unknown。"),
        r("EL.TP.D16U.B6O", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B6O",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "无已取PE脱靶频率。Cas9资源≠PE频率。",
          REPAIR_NO, R1, "脱靶分母 unknown。"),
        r("EL.TP.D16U.B7", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "B7",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "无ngRNA实测列。PE3是背景。可变的是PBS/RTT/spacer，属B1不是B7。",
          REPAIR_NO, R1, "方案测量 unknown。"),
        r("EL.TP.D16U.INS", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "INS",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "精确编辑计数不是相对插入丰度。",
          REPAIR_NO, R1, cu),
        r("EL.TP.D16U.FUNC", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "FUNC",
          "EC.TP53.D16.unfiltered_counts.v0", R3, NO, evu,
          "未选择D16编辑≠Nutlin功能。禁止用corr_perc填补FUNC。",
          REPAIR_NO, R3, "功能分母 unknown。"),
        r("EL.TP.D16U.SCREEN", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "SCREEN",
          "EC.TP53.D16.unfiltered_counts.v0", R3, NO, evu,
          "未选择编辑不得写入筛选真值。",
          REPAIR_NO, R3, "筛选分母 unknown。"),
        r("EL.TP.D16U.CELL", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "CELL",
          "EC.TP53.D16.unfiltered_counts.v0", R1, NO, evu,
          "读段比例≠编辑细胞比例。",
          REPAIR_NO, R1, "细胞分母 unknown。"),
        r("EL.TP.D16U.R0", fam, "A.CACHE.045;A.CACHE.046;A.CACHE.047", "d16_unfiltered_counts",
          "SE.TP53_SINGLE_GENE_SENSOR", "R0",
          "EC.TP53.D16.unfiltered_counts.v0", R2, REC, evu,
          "Gould原生计数可作来源内重放材料。DeepPrime 74nt产物未恢复，不得把启发式74mer写成WT74。"
          "adapter未写≠数据缺失。不宣称原生已复现。",
          REPAIR_REC, R2, cu),
        r("EL.TP.D16B.B1", fam, "A.CACHE.042;A.CACHE.043;A.CACHE.044", "d16_backsub_requant_copy",
          "SE.TP53_SINGLE_GENE_SENSOR", "B1",
          "EC.TP53.D16.backsub.v0", R4, REC, evb,
          "可分别成组，不可与unfiltered混组。仍是候选版本：逐组核验/重叠位点/暴露/读深未冻。"
          "不是新湿实验，不增加独立来源。零对齐不得进真值池。",
          REPAIR_REC, R4, cb),
        r("EL.TP.D16B.B2", fam, "A.CACHE.042;A.CACHE.043;A.CACHE.044", "d16_backsub_requant_copy",
          "SE.TP53_SINGLE_GENE_SENSOR", "B2",
          "EC.TP53.D16.backsub.v0", R2, REC, evb,
          "确定性重定量已有算术核回，仍须S07/S09把requant视图单独冻结。"
          "WT_perc_backsub=100不是实测全WT。禁止与unfiltered共同MAE。",
          REPAIR_REC, R2, cb),
        r("EL.TP.D16B.OTHER", fam, "A.CACHE.042;A.CACHE.043;A.CACHE.044", "d16_backsub_requant_copy",
          "SE.TP53_SINGLE_GENE_SENSOR", "B6P",
          "EC.TP53.D16.backsub.v0", R3, NO, evb,
          "纯度应回父合同三类计数，不在backsub百分比上另建纯度。其余扩展同unfiltered不合格。",
          REPAIR_NO, R3, cb,
          also=[ST["B3"], ST["B5"], ST["B6O"], ST["B7"], ST["INS"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.TP.PLA.B2", fam, "A.CACHE.048", "plasmid_library_composition",
          "SE.TP53_SINGLE_GENE_SENSOR", "B2",
          "EC.TP53.PLASMID.library_composition.v0", R1, NO,
          "S04 EC.TP53.PLASMID.library_composition.v0; S05 forbidden plasmid EC",
          "质粒库组成不是细胞编辑效率，不得进B1/B2真值。",
          REPAIR_NO, R1,
          "质粒对齐行存在，但细胞效率N=不适用。",
          also=[ST["B1"]]),
        r("EL.TP.PLA.R0", fam, "A.CACHE.048", "plasmid_library_composition",
          "SE.TP53_SINGLE_GENE_SENSOR", "R0",
          "EC.TP53.PLASMID.library_composition.v0", R5, IN,
          "S04 质粒是backsub背景源",
          "可作为backsub背景材料与工程核验，不是细胞效率重放真值。",
          REPAIR_IN, NONE, "背景组成表；不是新来源。"),
        r("EL.TP.D3.B2", fam, "A.CACHE.050;A.CACHE.051", "d3_format_viewed_not_requantified",
          "SE.TP53_SINGLE_GENE_SENSOR", "B2",
          "EC.TP53.D3.format_viewed_not_requantified.v0", R2, BR,
          "S04 EC.TP53.D3.format_viewed_not_requantified.v0; S05 paused D3; AMB.D3.CLASS",
          "格式已看未重定量，效率合同未恢复。缺重定量→需补件。不发明D3效率。大文件未复制进S04/S06。",
          REPAIR_BR, R2,
          "行级分类存在但合格效率标签 unknown。D3≠D16。",
          also=[ST["B1"]]),
        r("EL.TP.D3.B5", fam, "A.CACHE.050;A.CACHE.051", "d3_format_viewed_not_requantified",
          "SE.TP53_SINGLE_GENE_SENSOR", "B5",
          "EC.TP53.D3.format_viewed_not_requantified.v0", R2, BR,
          "S04 D3; S05 B5 paused D3",
          "时间点/内源线索在，guide级连接与重定量未做。不得用D16代替D3。",
          REPAIR_BR, R2, "配对单位 unknown。"),
        r("EL.TP.SEN.B5", fam, "A.CACHE.052", "name_level_sensor_endogenous",
          "SE.TP53_SINGLE_GENE_SENSOR", "B5",
          "EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0", R2, NO,
          "S04 EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0; S05 8行无peg_id; AMB.SENSOR.ENDO",
          "8个变异名无peg_id，不能认证精确设计配对。名称级线索当前不合格于精确B5，不是缺下载能直接变成8条设计。",
          REPAIR_NO, R2,
          "独立观察8行名称，不是8条已认证设计，不是已验收N。"),
        r("EL.TP.NUT.FUNC", fam, "files_not_fetched", "nutlin_mageck_missing",
          "SE.TP53_NUTLIN3_SELECTION", "FUNC",
          "EC.TP53.NUTLIN.unknown_missing_files.v0", R2, BR,
          "S04 EC.TP53.NUTLIN.unknown_missing_files.v0; S04 BLK.TP53.NUTLIN; S03 误挂A.CACHE.058",
          "Nutlin目录未在58文件缓存。pe_screening_tree.html是错误仓库。禁止PEGG_score/D16填补。不发明观测。",
          REPAIR_BR, R2, "功能测定行/重复/对照全部 unknown。"),
        r("EL.TP.NUT.SCREEN", fam, "files_not_fetched", "nutlin_mageck_missing",
          "SE.TP53_NUTLIN3_SELECTION", "SCREEN",
          "EC.TP53.NUTLIN.unknown_missing_files.v0", R2, BR,
          "S04 BLK.TP53.NUTLIN; S05 SCREEN收缩",
          "筛选目录未缓存。不得写入B1/B2真值。",
          REPAIR_BR, R2, "筛选样本 unknown。"),
        r("EL.TP.NUT.B1B2", fam, "files_not_fetched", "nutlin_mageck_missing",
          "SE.TP53_NUTLIN3_SELECTION", "B2",
          "EC.TP53.NUTLIN.unknown_missing_files.v0", R1, NO,
          "S05 forbidden Nutlin EC",
          "即使补到筛选文件，筛选终点仍不是B1/B2。当前也无文件。",
          REPAIR_NO, R1, "unknown。",
          also=[ST["B1"]]),
    ]
    return out


def minsepie_rows():
    fam = "SF.MINSEPIE.KOEPPEL2023"
    evr = (
        "S04 EC.MINSEPIE.RESULTS.percIns.v0; S04 BLK.MINSEPIE.B2; "
        "S05 INS合同与minsepie_ins_not_b2_2026-09-23.json; "
        "可行性审计缩放/Set1-Set2交集（风险约束，非已验收N）"
    )
    cr = (
        "独立观察非已验收N：results约40436条实验—插入；插入序列约5627；实验名32；靶点名14。"
        "FANCF_293T_PE2_3 独特插入2529。不得与screendata行数相加。"
        "位点=四靶点级，不得外推长片段。独立来源=1。"
        "缩放拟合成员 unknown。"
    )
    evs = "S04 EC.MINSEPIE.SCREENDATA.percIns.v0; 作者主屏视图，不是新source_family"
    cs = (
        "独立观察非已验收N：screendata约27362行；插入约3510；四靶点。"
        "是results的特定视图，禁止与40436相加。标准化链仍 unknown。"
    )
    out = [
        r("EL.MP.RES.B1", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B1",
          "EC.MINSEPIE.RESULTS.percIns.v0", R1, NO, evr,
          "不同插入常改产物，不能进固定精确编辑B1。同名Gly4可对应GGG与CCC。硬限制不是缺下载。",
          REPAIR_NO, R1, cr),
        r("EL.MP.RES.B2", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B2",
          "EC.MINSEPIE.RESULTS.percIns.v0", R3, NO, evr,
          "percIns是相对丰度，不可反演单候选绝对效率。B1与B2均当前不合格。INS可单独审查。",
          REPAIR_NO, R3, cr),
        r("EL.MP.RES.INS.NATIVE", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "INS",
          "EC.MINSEPIE.RESULTS.percIns.v0", R5, IN, evr,
          "仅原生percIns相对标签：对象/相对分母source_explicit，组键=name×insertion×experiment可定义。"
          "cell_line=rc不是细胞系。percIns=0仍不是B2实测零。"
          "本行不冻结z-score或跨文库缩放标签。不得用绝对百分点语言。",
          REPAIR_IN, NONE, cr),
        r("EL.MP.RES.INS.STD", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "INS",
          "EC.MINSEPIE.RESULTS.percIns.v0", R2, BR, evr,
          "缩放成员、过滤与合并顺序未找回；过滤后交集不能完整复现原拟合系数。"
          "标准化标签不得标成可直接纳入，组与标签标准化不能冻结。",
          REPAIR_BR, R2, cr + " 拟合成员 unknown。"),
        r("EL.MP.RES.B3", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B3",
          "EC.MINSEPIE.RESULTS.percIns.v0", R2, REC, evr,
          "HAP1 vs MLH1缺失可作INS上的修复背景叠加，不是B2，也不是原代T。"
          "可行性审计配对线索FANCF 3175 / HEK3 3319是独立观察，非已验收N。",
          REPAIR_REC, R2, "背景配对单位独立观察存在；合格冻结N unknown。"),
        r("EL.MP.RES.B7", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B7",
          "EC.MINSEPIE.RESULTS.percIns.v0", R3, BR, evr,
          "仅当任务明确允许插入产物变化时才审B7，且须有方案级整体测量。"
          "当前不得把插入集合假装成固定产物B1。",
          REPAIR_BR, R3, "允许产物集合未冻；方案级测量 unknown。"),
        r("EL.MP.RES.EXT", fam, "A.CACHE.040", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B5",
          "EC.MINSEPIE.RESULTS.percIns.v0", R1, NO, evr,
          "不是sensor→内源轴，也无纯度/脱靶/功能/筛选/细胞分母。",
          REPAIR_NO, R1, "扩展终点 unknown。",
          also=[ST["B6P"], ST["B6O"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.MP.RES.R0", fam, "A.CACHE.040;A.CACHE.036;A.CACHE.037", "relative_insertion_results",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "R0",
          "EC.MINSEPIE.RESULTS.percIns.v0", R2, REC, evr,
          "脚本在缓存，缩放拟合成员未找回则不能验收标准化重放。官方函数blocked是工程问题。不宣称原生已复现。",
          REPAIR_REC, R2, cr),
        r("EL.MP.SCR.B1", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B1",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R1, NO, evs,
          "同results：不进B1。视图不增加来源族。",
          REPAIR_NO, R1, cs),
        r("EL.MP.SCR.B2", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B2",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R3, NO, evs,
          "同results：percIns当前不合格于B2。",
          REPAIR_NO, R3, cs),
        r("EL.MP.SCR.INS.NATIVE", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "INS",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R5, IN, evs,
          "原生percIns视图可分层容纳，禁止与results行数相加或共同当两个来源。",
          REPAIR_IN, NONE, cs),
        r("EL.MP.SCR.INS.STD", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "INS",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R2, BR, evs,
          "axis_name用于后续percIns_z。拟合成员未找回则标准化标签不得可直接纳入。",
          REPAIR_BR, R2, cs),
        r("EL.MP.SCR.B3", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B3",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R2, REC, evs,
          "背景叠加听results合同，不重复计来源。不是B2。",
          REPAIR_REC, R2, cs),
        r("EL.MP.SCR.EXT", fam, "A.CACHE.041", "relative_insertion_screendata_view",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B5",
          "EC.MINSEPIE.SCREENDATA.percIns.v0", R1, NO, evs,
          "视图无sensor→内源、纯度、脱靶、功能、筛选、细胞分母。R0听results行。",
          REPAIR_NO, R1, "扩展终点 unknown。",
          also=[ST["B6P"], ST["B6O"], ST["B7"], ST["FUNC"], ST["SCREEN"], ST["CELL"]]),
        r("EL.MP.SEQ.DESIGN", fam, "A.CACHE.039;A.CACHE.038", "design_only",
          "SE.FOUR_SITES_THREE_LINES_3604_INSERTS", "B2",
          "EC.MINSEPIE.RESULTS.percIns.v0", R3, NO,
          "S03 A.CACHE.038/039 design_only",
          "sequences/guides是设计，不进离线真值。",
          REPAIR_NO, R3, "设计条目；测量N不适用。",
          also=[ST["B1"], ST["INS"]]),
    ]
    return out


def p0_rows():
    miss = "S04 BLK.P0.MISSING; S03 missing_and_conflicts; S02 接入优先级 P0。登录号已冻≠文件齐。"
    unk = "行/设计/组/位点/独立来源全部 unknown（文件未取）。不发明观测，不下载SRA。"
    return [
        r("EL.P0.HER.FUNC", "SF.HERGER2025", "files_not_fetched", "zenodo_processed_missing",
          "SE.HERGER_HAP1_POOLED_UNFETCHED", "FUNC",
          "EC.HERGER.unknown_missing_files.v0", R2, BR, miss,
          "Zenodo processed未取。可覆盖FUNC/SCREEN候选，但当前无观测。HAP1≠原代T。",
          REPAIR_BR, R2, unk, also=[ST["SCREEN"], ST["B2"], ST["R0"]]),
        r("EL.P0.HER.PRIMARY_T", "SF.HERGER2025", "files_not_fetched", "zenodo_processed_missing",
          "SE.HERGER_HAP1_POOLED_UNFETCHED", "B5",
          "EC.HERGER.unknown_missing_files.v0", R1, NO, miss + " 硬限制HAP1_not_primary_T",
          "即使补到HAP1表，也不能当原代T或PE7造血系统。硬限制不是缺下载。",
          REPAIR_NO, R1, unk),
        r("EL.P0.PE7.FUNC", "SF.PE7.YAN2024", "files_not_fetched", "processed_matrices_missing",
          "SE.PE7_PRIMARY_T_HSPC_UNFETCHED", "FUNC",
          "EC.PE7.unknown_missing_files.v0", R2, BR, miss,
          "处理矩阵未取。GSE253424不是pegRNA HT。细胞比例vs等位基因效率未认证。DeepPrime7仓库≠PE7数据。",
          REPAIR_BR, R2, unk, also=[ST["CELL"], ST["B3"], ST["B2"], ST["R0"]]),
        r("EL.P0.CFTR.FUNC", "SF.CFTR.SOUSA2024", "files_not_fetched", "counts_missing",
          "SE.CFTR_F508DEL_UNFETCHED", "FUNC",
          "EC.CFTR.unknown_missing_files.v0", R2, BR, miss,
          "counts未取。DNA精确编辑与功能纠正必须分列。OptiPrime再分析是派生，不增加原生。",
          REPAIR_BR, R2, unk, also=[ST["B2"], ST["B5"], ST["R0"]]),
        r("EL.P0.UTPE.CELL", "SF.UTPE.VU2026", "files_not_fetched", "source_xlsx_missing",
          "SE.UTPE_TOMATO_UNFETCHED", "CELL",
          "EC.UTPE.unknown_missing_files.v0", R2, BR, miss,
          "source XLSX未取。愈伤≠T0植株≠读段比例。不能顶替水稻/小麦。",
          REPAIR_BR, R2, unk, also=[ST["B2"], ST["R0"]]),
        r("EL.P0.FER.B3", "SF.FERREIRA2022.MMR", "files_not_fetched", "source_data_missing",
          "SE.FERREIRA_MMR_UNFETCHED", "B3",
          "EC.FERREIRA.unknown_missing_files.v0", R2, BR, miss,
          "Source Data未取。不得与Chen合并成一个MMR文库。",
          REPAIR_BR, R2, unk, also=[ST["B2"], ST["R0"]]),
        r("EL.P0.LDEL.B6P", "SF.LARGEDEL.2024", "files_not_fetched", "longread_pe_subset_missing",
          "SE.LARGEDEL_MIXED_UNFETCHED", "B6P",
          "EC.LARGEDEL.unknown_missing_files.v0", R2, BR, miss,
          "长读长表未取，PE条件未抽出。Cas9/BE必须排除。不发明产物真值。",
          REPAIR_BR, R2, unk),
        r("EL.P0.LDEL.B6O", "SF.LARGEDEL.2024", "files_not_fetched", "longread_pe_subset_missing",
          "SE.LARGEDEL_MIXED_UNFETCHED", "B6O",
          "EC.LARGEDEL.unknown_missing_files.v0", R2, BR, miss,
          "脱靶/大缺失风险轴空。指定位点≠全基因组发现。",
          REPAIR_BR, R2, unk, also=[ST["B2"]]),
    ]


def design_rows():
    no_truth = "设计库不进离线真值。网页动态≠跨版本承诺。"
    unk = "无湿实验行/组/位点；独立来源不因目录增加。"
    return [
        r("EL.DES.PV.TRUTH", "SF.PRIMEDESIGN.HSU2021", "files_not_fetched", "primevar_designed_unmeasured",
          "SE.PRIMEVAR_DESIGNED_UNMEASURED", "B2",
          "designed_unmeasured_no_ec", R3, NO, "S02 R046; S03 Design节点",
          no_truth + " 20变异实测是另一子实验。",
          REPAIR_NO, R3, unk, also=[ST["B1"], ST["INS"], ST["FUNC"]]),
        r("EL.DES.PV.R0", "SF.PRIMEDESIGN.HSU2021", "files_not_fetched", "primevar_designed_unmeasured",
          "SE.PRIMEVAR_DESIGNED_UNMEASURED", "R0",
          "designed_unmeasured_no_ec", R2, BR, "S02 P5",
          "可并行做R0入口核验，但本轮无冻结导出。缺件→需补件，仍不能进评测真值。",
          REPAIR_BR, R2, unk),
        r("EL.DES.PD20.B2", "SF.PRIMEDESIGN.HSU2021", "files_not_fetched", "twenty_pathogenic_measured_unfetched",
          "SE.TWENTY_PATHOGENIC_VARIANTS_MEASURED", "B2",
          "unknown_missing_files", R2, BR, "S02 R047 PRJNA688137",
          "小规模实测未取。n小，即使到达也不能当HT基准。与PrimeVar目录分列。",
          REPAIR_BR, R2, "行/组 unknown；位点至多20，非已验收N。",
          also=[ST["B6P"], ST["B7"], ST["R0"]]),
        r("EL.DES.OPED.TRUTH", "SF.DESIGN.OPEDVAR.LIU2023", "files_not_fetched", "opedvar_catalog",
          "SE.OPEDVAR_CATALOG", "B2",
          "EC.OPED.BED.parse_unknown_no_raw.v0", R3, NO, "S04 EC.OPED.BED; BLK.OPED.RAW",
          "无raw，不编行。网页EditingScore≠实测。不进离线真值。",
          REPAIR_NO, R3, unk, also=[ST["B1"], ST["INS"]]),
        r("EL.DES.OPED.R0", "SF.DESIGN.OPEDVAR.LIU2023", "files_not_fetched", "opedvar_catalog",
          "SE.OPEDVAR_CATALOG", "R0",
          "EC.OPED.BED.parse_unknown_no_raw.v0", R2, BR, "S04 BLK.OPED.RAW",
          "解析规则已写，实例行unknown。缺raw→需补件。",
          REPAIR_BR, R2, unk),
        r("EL.DES.NYG.TRUTH", "SF.DESIGN.NYGENOME", "files_not_fetched", "nygenome_design_catalog",
          "SE.NYGENOME_DESIGN_CATALOG", "B2",
          "designed_unmeasured_no_ec", R3, NO, "S02 R051; 批量入口PBS=13,RTT=16,NGG",
          "设计空间不是真值。PBS=13是设计约束，不能证明任意PBS优化。",
          REPAIR_NO, R3, unk + " PBS空间固定13。",
          also=[ST["B1"], ST["B7"]]),
        r("EL.DES.NYG.R0", "SF.DESIGN.NYGENOME", "files_not_fetched", "nygenome_design_catalog",
          "SE.NYGENOME_DESIGN_CATALOG", "R0",
          "designed_unmeasured_no_ec", R2, BR, "S02 P5",
          "动态网页未冻。缺稳定导出→需补件，仍不进真值。",
          REPAIR_BR, R2, unk),
        r("EL.DES.CVCAT.TRUTH", "SF.DESIGN.CLINVAR.CATALOG", "files_not_fetched", "clinvar_variant_catalog",
          "SE.CLINVAR_VARIANT_SNAPSHOTS", "B2",
          "EC.CLINVAR.VCF.parse_unknown_no_raw.v0", R3, NO, "S04 EC.CLINVAR.VCF; S03 基础设施穿透",
          "ClinVar目录无pegRNA测量。Feat8不回填ClinVar ID。不同快照不是多个PE来源。不能当PRIDICT2 holdout。",
          REPAIR_NO, R3, unk, also=[ST["B1"], ST["R0"]]),
        r("EL.DES.EP.RAWX", "SF.EASYPRIME.LI2021", "files_not_fetched", "easyprime_rawx_missing",
          "SE.EASYPRIME_DESIGN_CATALOG", "B7",
          "EC.EASYPRIME.rawX.parse_unknown_no_raw.v0", R2, BR, "S04 EC.EASYPRIME; S03 P1.5",
          "rawX未取。四组件行≠四条候选。GSE175955新测vs Anzalone复分析未拆。不发明观测。",
          REPAIR_BR, R2, "候选/方案单位 unknown。",
          also=[ST["R0"], ST["B2"]]),
    ]


def unfetched_rows():
    """One line each for remaining registered families without acquired truth."""
    unk = "材料未取：行/设计/组/位点 unknown。缺文件→需补件或当前不合格。不发明观测。"
    items = [
        ("EL.UF.ANZ", "SF.ANZALONE2019", "SE.HEK293T_PE1_PE2_PE3", "B2",
         "B7/R0/B2：奠基性阵列式内源。被广泛复用，独立holdout弱。",
         [ST["B7"], ST["R0"]]),
        ("EL.UF.DEEPPE", "SF.DEEPPE.KIM2021", "SE.DEEPPE_HT_UNFETCHED", "B2",
         "自身SRA unknown。不得用PrimeNet重训冒充原版。",
         [ST["R0"]]),
        ("EL.UF.PRID1", "SF.PRIDICT.MATHIS2023", "SE.PRIDICT1_HT_UNFETCHED", "B2",
         "PRIDICT2训练中的子集是派生，不增加独立来源。",
         [ST["R0"]]),
        ("EL.UF.OPT", "SF.OPTIPRIME.HSU2026", "SE.OPTIPRIME_LIB_UNFETCHED", "B2",
         "processed未取。复用Chen/CFTR/PRJNA1211588不是新原生。任意PBS的B7见EL.UF.OPT.B7.PBS13。",
         [ST["B3"], ST["R0"]]),
        ("EL.UF.CIR", "SF.CIRINCIONE2024", "SE.CIRINCIONE_UNFETCHED", "B2",
         "sensor效率≠StopPR dropout。部分靶点复用Kim。",
         [ST["SCREEN"], ST["B3"], ST["R0"]]),
        ("EL.UF.CHEN", "SF.CHEN2021.DETERMINANTS", "SE.CHEN_UNFETCHED", "B2",
         "不得与Ferreira并成一个MMR文库。OptiPrime复用是派生。",
         [ST["B3"], ST["R0"]]),
        ("EL.UF.NEL", "SF.NELSON2021.EPEGRNA", "SE.NELSON_UNFETCHED", "B2",
         "早期epegRNA，规模小于后续HT。", [ST["R0"]]),
        ("EL.UF.PE6", "SF.PE6.DOMAN2023", "SE.PE6_UNFETCHED", "B3",
         "编辑器代次表征，未证明是pegRNA选择HT前不进B1/B2主盘。",
         [ST["B2"], ST["R0"]]),
        ("EL.UF.PE8", "SF.PE8.TAO2026", "SE.PE8_UNFETCHED", "B3",
         "同PE6：缺文件，且不是已证明的B1/B2主盘。", [ST["B2"], ST["R0"]]),
        ("EL.UF.PDEL", "SF.PRIMEDEL.CHOI2021", "SE.PRIMEDEL_UNFETCHED", "B7",
         "程序化删除，不能拆成两条单guide真值。", [ST["B2"], ST["R0"]]),
        ("EL.UF.PETAG", "SF.PETAG.LIANG2023", "SE.PETAG_UNFETCHED", "B6O",
         "标签/捕获与指定位点脱靶风格。CRA021006不得并入。指定位点≠发现。",
         [ST["B2"], ST["R0"]]),
        ("EL.UF.MCD", "SF.MCDIARMID2025.PARTS", "SE.MCDIARMID_UNFETCHED", "B2",
         "须保留barcode-normalized终点，不能为并进B2改名。", [ST["R0"]]),
        ("EL.UF.PEDB", "SF.PE_DB.UNVERIFIED", "SE.PEDB_UNVERIFIED", "B2",
         "unverified，无资产版本。", [ST["R0"]]),
        ("EL.UF.BEHIVE", "SF.ADJACENT.BEDATAHIVE", "SE.BEDATAHIVE_ADJACENT", "B2",
         "BE相邻，缺PBS/RTT。不是PE真值。当前不合格于PE任务。",
         [ST["B1"], ST["INS"], ST["R0"]]),
        ("EL.UF.CHG", "SF.ADJACENT.CHANGESEQ", "SE.CHANGESEQ_ADJACENT", "B6O",
         "核酸酶生化脱靶，不能当PE频率真值。当前不合格。",
         [ST["B2"], ST["R0"]]),
    ]
    rows = []
    for eid, family, subexp, task, reason, also in items:
        is_adjacent = family.startswith("SF.ADJACENT") or family == "SF.PE_DB.UNVERIFIED"
        state = NO if is_adjacent else BR
        req = R1 if is_adjacent else R2
        blocker = R1 if is_adjacent else R2
        repair = REPAIR_NO if is_adjacent else REPAIR_BR
        ec = "adjacent_or_unverified_no_pe_truth" if is_adjacent else "unknown_missing_files"
        rows.append(
            r(
                eid,
                family,
                "files_not_fetched",
                "registered_unfetched_or_adjacent",
                subexp,
                task,
                ec,
                req,
                state,
                "S02 resource_registry; S03 native_reuse_graph; S04 未取则unknown_missing_files",
                reason + " 接入优先级不是资格。",
                repair,
                blocker,
                unk,
                also=also,
            )
        )
    rows.append(
        r(
            "EL.UF.OPT.B7.PBS13",
            "SF.OPTIPRIME.HSU2026",
            "files_not_fetched",
            "registered_unfetched_or_adjacent",
            "SE.OPTIPRIME_LIB_UNFETCHED",
            "B7",
            "unknown_missing_files",
            R1,
            NO,
            "S04 硬限制 OptiPrime PBS=13; S05 B7 contraction",
            "PBS=13是硬限制不是缺下载。即使补到Lib-MMR/Lib-CV，也不能用该子集证明任意PBS优化。",
            REPAIR_NO,
            R1,
            "PBS空间固定13；合格任意PBS方案N=0。",
        )
    )
    return rows


if __name__ == "__main__":
    main()
