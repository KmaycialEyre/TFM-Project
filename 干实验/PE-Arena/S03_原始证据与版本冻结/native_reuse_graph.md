# 原生复用图（S03 正式）

获取日期：2026-09-17。integrator：Agent C。decision：提案。  
**复用图与登录号听 A**（承接 `_drafts/A/native_reuse_graph.md`）。模型侧不因个人克隆探查或镜像目录增加原生 `source_family`。PrimeNet 重训目录、Feat8 再哈希、Diverse splits 仍是派生/入口，不是新实验。

计数规则与 S02 一致：研究 → 原生文库 → 子实验 → 派生文件。数据库镜像、processed 表、后续模型复用不增加原生 `source_family`。本图不穷尽领域，只覆盖 S02 已登记 30 个来源族 + 可行性审计缓存触及的边。

图例：`native` 实线；`derived` / `requant_copy` 虚线；`designed_unmeasured` 点线；`adjacent_non_pe` 灰色；`later_unmerged` 禁止合并。

## 1. 总览：穿透数据库 / processed / 模型复用

```mermaid
flowchart TB
  subgraph NativeHT["历史 HEK293T PE2 HT 面（P4 对照，非新领域）"]
    ANZ["SF.ANZALONE2019<br/>PRJNA565979"]
    DEEPPE["SF.DEEPPE.KIM2021<br/>自身 SRA unknown"]
    PRID1["SF.PRIDICT.MATHIS2023<br/>PRJNA825584"]
    DP["SF.DEEPPRIME.YU2023<br/>PRJNA868581 / PRJNA906920"]
    P2["SF.PRIDICT2.MATHIS2024<br/>PRJNA1025026"]
    CHEN["SF.CHEN2021.DETERMINANTS<br/>PRJNA735408"]
  end

  subgraph P0["P0 独立背景（登录号已冻，文件大多未取）"]
    HER["SF.HERGER2025 HAP1<br/>PRJEB85691"]
    PE7["SF.PE7.YAN2024<br/>GSE255003 / PRJNA1071146 / GSE253424"]
    CFTR["SF.CFTR.SOUSA2024<br/>PRJNA1055086"]
    UTPE["SF.UTPE.VU2026<br/>PRJNA1308257"]
    FER["SF.FERREIRA2022.MMR<br/>PRJEB47501"]
    LDEL["SF.LARGEDEL.2024<br/>PRJNA1055687 mixed"]
  end

  subgraph OtherNative["其他原生实验（登记，多数未取文件）"]
    TP53["SF.TP53.GOULD2024<br/>PRJNA1014453"]
    MIN["SF.MINSEPIE.KOEPPEL2023<br/>无 SRA"]
    CIR["SF.CIRINCIONE2024<br/>PRJNA1159206"]
    NEL["SF.NELSON2021.EPEGRNA"]
    PE6["SF.PE6.DOMAN2023"]
    PE8["SF.PE8.TAO2026"]
    PDEL["SF.PRIMEDEL.CHOI2021"]
    PETAG["SF.PETAG.LIANG2023<br/>PRJNA811252"]
    MCD["SF.MCDIARMID2025.PARTS"]
    PD20["SF.PRIMEDESIGN.HSU2021 20变异实测"]
    EP["SF.EASYPRIME.LI2021 GSE175955"]
    OPT["SF.OPTIPRIME.HSU2026<br/>PRJNA1314411 PBS=13"]
  end

  subgraph Derived["派生 / 镜像 / 重训（不增加原生实验）"]
    P2clin["R015 PRIDICT2 监督里的<br/>DeepPrime ClinVar"]
    PN["PrimeNet dataset.csv<br/>+ DeepPE/PRIDICT/deepprime 重训目录"]
    OPT_CHEN["OptiPrime 复用 Chen"]
    OPT_CFTR["OptiPrime 复用 CFTR"]
    OPT_AHC["OptiPrime 复用 PRJNA1211588<br/>= Sousa 2025 AHC/ATP1A3"]
    EP_ANZ["Easy-Prime 复分析 Anzalone"]
    CIR_KIM["Cirincione 复用 Kim 靶点子集"]
    P2_PRID1["PRIDICT2 训练中的 PRIDICT1 子集"]
    DP_DEEPPE["DeepPrime 训练中的 DeepPE 子集"]
  end

  subgraph Design["仅设计 / 变异目录 / 相邻（P5；无 PE 真值）"]
    PV["PrimeVar 计算目录"]
    OPED["OPEDVar AlleleID 目录"]
    NYG["NYGenome PBS13/RTT16/NGG"]
    CV["ClinVar VCF 变异目录"]
    BEDH["BE-dataHIVE /studies /efficiency /bystander"]
    CHG["CHANGE-seq"]
    PEDB["PE-Db unverified"]
  end

  DP -->|native ClinVar Feat8| P2clin
  P2clin -.->|派生监督 不是新原生| P2
  DEEPPE -.-> DP_DEEPPE
  DP_DEEPPE -.-> DP
  PRID1 -.-> P2_PRID1
  P2_PRID1 -.-> P2
  DEEPPE -.-> PN
  PRID1 -.-> PN
  DP -.-> PN
  CHEN -.-> OPT_CHEN
  CFTR -.-> OPT_CFTR
  OPT_CHEN -.-> OPT
  OPT_CFTR -.-> OPT
  OPT_AHC -.-> OPT
  ANZ -.-> EP_ANZ
  EP_ANZ -.-> EP
  DEEPPE -.-> CIR_KIM
  CIR_KIM -.-> CIR
  CV -.-> DP
  CV -.-> PV
  CV -.-> NYG
  CV -.-> OPED
```

**必须看清的一条边：** DeepPrime ClinVar（`LIB.DEEPPRIME.CLINVAR` / Feat8）→ PRIDICT2.0 训练资料（R015）是 **复用**，不是新原生文库，也不能当这两个模型的共同未见 / PRIDICT2.0 新监督。

## 2. 可行性审计四族：研究—文库—子实验—缓存文件

```mermaid
flowchart LR
  subgraph P2f["SF.PRIDICT2.MATHIS2024"]
    Ldiv["LIB.PRIDICT2.DIVERSE"]
    Ltrip["LIB.PRIDICT2.TRIP"]
    Lendo["LIB.PRIDICT2.ENDOGENOUS"]
    Lvivo["LIB.PRIDICT2.IN_VIVO"]
    Lnon["LIB.PRIDICT2.TABLE8_NONPE"]
    Ldiv --> Sdiv["SE.DIVERSE sheet2 + splits.xlsx"]
    Ltrip --> Strip["SE.TRIP sheet12 未认证 LUT"]
    Lendo --> Sendo["SE.PAIRING sheet7"]
    Lvivo --> Svivo["SE.IN_VIVO 文件未单独缓存"]
    Lnon --> Snon["SE.nonPE sheet8 排除 B2"]
  end

  subgraph DPf["SF.DEEPPRIME.YU2023"]
    Lc["LIB.DEEPPRIME.CLINVAR"]
    Ls["LIB.DEEPPRIME.SMALL"]
    Lf["LIB.DEEPPRIME.FINETUNE"]
    Lc --> Sc["Feat8 288793 行库存"]
    Ls --> S293["Small 293T"]
    Ls --> SA549["Small A549"]
    Lf --> Sft["条件→run 未映射"]
  end

  subgraph TPf["SF.TP53.GOULD2024 单基因"]
    Ltd["LIB.TP53.SENSOR_D16"]
    Ltd --> Tdes["设计 p53_design.csv"]
    Ltd --> Td16["D16 样本计数"]
    Ltd --> Td3["D3 per-read 未重定量"]
    Ltd --> Tnut["Nutlin MAGeCK 未缓存"]
  end

  subgraph MPf["SF.MINSEPIE.KOEPPEL2023"]
    Li["LIB.MINSEPIE.INSERTION"]
    Li --> Mseq["sequences.tsv 仅设计"]
    Li --> Mres["results.tsv percIns"]
    Li --> Mscr["screendata.csv percIns"]
  end

  Sc -.->|R015 派生监督| P2f
```

## 3. OptiPrime 与 PRJNA1211588（身份已冻，不新开 family）

```mermaid
flowchart TB
  OPTN["SF.OPTIPRIME.HSU2026 原生新测<br/>PRJNA1314411<br/>Lib-MMR / Lib-CV PBS=13"]
  CHEN["SF.CHEN2021 PRJNA735408"]
  CFTR["SF.CFTR.SOUSA2024 PRJNA1055086"]
  AHC["Sousa et al. Cell 2025<br/>AHC / ATP1A3 in vivo PE<br/>ENA PRJNA1211588 PUBLIC 2025-07-20<br/>Broad"]
  CHEN -.->|derived R022| OPTN
  CFTR -.->|derived R023| OPTN
  AHC -.->|derived R024 复用不是新 OptiPrime 文库| OPTN
```

S02 登记时 R024 的原生研究为 unverified。本步 ENA 标题已把 PRJNA1211588 核到 Sousa 2025 AHC/ATP1A3。**不在 S03 新开 source_family**；原生若要独立接入，须另走 S02 登记，不能把 OptiPrime 再分析当成新 N。

## 4. PE7 三个子实验（P1.3 已映射身份）

```mermaid
flowchart LR
  PE7["SF.PE7.YAN2024"]
  PE7 --> T["LIB.PE7.PRIMARY_T<br/>GSE255003 / PRJNA1073019<br/>原代 T × PE7/PEmax"]
  PE7 --> H["LIB.PE7.HSPC<br/>PRJNA1071146<br/>CD34+ HSPC"]
  PE7 --> O["LIB.PE7.OTHER_HTS<br/>GSE253424 / PRJNA1065772"]
  O --> RNA["K562 La small RNA-seq<br/>+ PE7 vs PEmax mRNA-seq<br/>Related to GSE255003<br/>≠ pegRNA HT"]
```

DeepPrime7 仓库 ≠ PE7 数据。Herger HAP1 ≠ 本族原代 T。

## 5. Easy-Prime：设计四组件 vs 测量 vs Anzalone 复分析

```mermaid
flowchart TB
  EP["SF.EASYPRIME.LI2021"]
  EP --> D["LIB.EASYPRIME.DESIGN_CATALOG<br/>rawX 4行=1候选<br/>topX 已选择<br/>X/X_p 特征/预测"]
  EP --> M["LIB.EASYPRIME.DESIGN_AND_PARTIAL_MEASUREMENT<br/>GSE175955 作者四突变实测"]
  ANZ["SF.ANZALONE2019 PRJNA565979"]
  ANZ -.->|GSE175955 中的复分析 R003| EP
  PD["PrimeDesign 推荐对照"]
  PD -.-> M
```

GSM 级「新测 vs Anzalone 复分析」仍未拆。四行组件不是四条候选，也不增加实验数。

## 6. 基础设施穿透（S03.1）

| 基础设施 | 实际提供物 | 穿透到的原生 |
| --- | --- | --- |
| ClinVar VCF | 变异目录（Variation ID ≠ Allele ID） | 被 DeepPrime/PRIDICT/PrimeVar/NYGenome/OPEDVar **引用**，本身无 pegRNA 测量 |
| PrimeVar / PrimeDesign 目录 | 计算候选 | 论文 20 变异实测是另一子实验 PRJNA688137 |
| OPEDVar | AlleleID + 计算 guide；网页 `EditingScore` ≠ 实测 | 无湿实验真值 |
| NYGenome | 动态网页；批量入口 PBS=13, RTT=16, NGG | 特定设计空间 |
| Easy-Prime rawX 四行 | 设计组件 | 测量走 GSE175955 |
| PrimeNet processed | 8:1:1 表 + 二值表观 | DeepPE / PRIDICT / DeepPrime **副本** |
| BE-dataHIVE | `/studies` `/efficiency` `/bystander` | **BE 相邻**，缺 PBS/RTT |
| CHANGE-seq | 核酸酶生化脱靶 | 相邻，非 PE 真值 |
| PE-Db | unverified | 无资产版本 |

## 7. 同研究多终点（不拆来源）

- TP53：未选择 D16 编辑 ≠ Nutlin 富集 ≠ PEGG 设计分 ≠ D3 per-read。
- Cirincione：sensor 效率 ≠ StopPR dropout。
- Herger：surrogate 编辑 ≠ 功能分数。
- CFTR：DNA 精确编辑 ≠ 功能纠正。
- LargeDel：同一 BioProject 含 Cas9/BE/PE，PE 条件未抽出前不能当 PE 真值。
- PRIDICT2 Table 8：非 PE 对照，排除出 PE B2。
- PE-tag CRA021006：later_unmerged，禁止并入 Liang 2023。

## 8. 刻意不画成「新实验」的东西

- 缓存 58 文件、GitHub HTML、PMC 快照。
- Feat8 再打一次哈希。
- PrimeNet 重训目录、Diverse splits sheet。
- D16 backsub 相对 unfiltered。
- 设计库网页更新（动态 ≠ 跨版本承诺）。
- 水稻/小麦、TwinPE/PASTE、临床级 iPSC：S02 已记为高价值缺口，本轮无独立原生证据，不在图上发明节点。
