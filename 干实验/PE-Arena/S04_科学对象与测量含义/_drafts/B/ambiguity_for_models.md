# 歧义表：交回第一层隔离的事实

日期：2026-09-23。Agent B。decision：提案 / 未验证。  
规则：无法确定的事实**交回第一层隔离**；不通过通用默认值强行满足模型接口。接口匹配 ≠ 科学兼容。

本表只列**模型合同所依赖、但本层不得裁定**的源事实。模型侧已核清的入口行为（例如 Genet 读哪一列 mean）留在合同草案，不伪装成第一层对象。

| ID | 歧义 | 为何不能用默认值填接口 | 影响的变体 | 第一层需要裁定什么 | 在隔离期间模型侧做法 |
|---|---|---|---|---|---|
| I.L1.WINDOW.PRIDICT2 | 正式表 `wide_initial_target`（物理 reporter）与 `wide_initial_train`/另存表同名 `wide_initial_target`（训练窗）全部不同；`deeppridict` 字面读 `wide_initial_target` | 选错列仍可能高相关；R0 未跑，不知发布权重拟合哪一窗 | PRIDICT2 评分/生成；PrimeNet 若复用同列名 | 两视图的 `construct_id`；发布训练实际读哪一列 | 两列分存；禁止按列名合并；不得挑相关更高者 |
| I.L1.GROUP.DIVERSE | 完整 WT/产物窗保守规则下 0 多候选组；同 `Name`（如 `deletion_0`）多 barcode 多窗 | 为凑 B1 放宽侧翼会改决策组 | PRIDICT2；随机参照（无组则公式无定义） | 哪些 barcode/接头差异可忽略；在证据前不得放宽 | 不按名称 top-k；不声称 Diverse 保守窗 B1 成立 |
| I.L1.DIR.TP53 | 展示 `PBS`/`RTT` vs `PBS_RTT_5to3`；正链须 reverse 片段、负链不须 | 故意反转是弱对照；adapter 不重猜 | DeepPrime；几何启发式；任何读 PBS/RTT 的入口 | E1：方向规则在该来源是否通过；不推广为「正链都应反转」 | 只消费已核回的 5'-to-3' RNA；未核回则 `required_missing` |
| I.L1.74NT.TP53 | `WT_sensor` 全 60 nt；审计称可由 oligo 恢复 74 nt，不能用 hg38 补侧翼 | 补基因组会改对象 | DeepPrime GuideRNA/FT/Off | E1 接受恢复产物；失败则保留 60 nt 并标缺失 74 nt | 无第一层恢复产物则拒绝编造 |
| I.L1.EP.FEAT8 | `Measured_PE_efficiency` 分子/分母/窗口 vs D16 `corr_perc=correct/aligned` | 百分数共同 MAE 会掩盖分母错配 | DeepPrime 输出头；任何想把 Feat8 与 D16 放进同一 B2 面板的路径 | `endpoint_contract_id` 分列 | 原生标签只服务 R0/同源合同；不自动联合 MAE |
| I.L1.EP.MINSEPIE | `percIns` 相对丰度 vs 单候选绝对率；缩放拟合成员未找回 | 仿射/归一化不改分母；B2 资格为零是硬限制 | MinsePIE | 相对插入合同冻结；缩放成员 | 只挂 `S01.ST.INS`；禁止改名为 B2 |
| I.L1.ZERO.D16 | 零对齐深度行文件中为 0，backsub 甚至 `WT_perc_backsub=100` | 填零会制造实测零编辑 | 所有把 D16 当标签的任务 | 标签状态：未测/失败 vs 实测零 | 评分器不填零；见 `status_dictionary.md` |
| I.L1.TRIP.LUT | sheet 12 有 barcode+chr+position，S03 声明 ≠ 完整实际整合 LUT | 位置模型借源基因组坐标会读错轨道 | ePRIDICT light/full；PrimeNet 表观 | 整合身份与坐标证据等级 | 位置缺失 → `missing_input`，不借轨道 |
| I.L1.PAIR.SHEET7 | reporter vs 内源百分比同设计不同量；配对完整性未认证 | 不能当跨实验室校正已完成 | PRIDICT2 B5 提案；ePRIDICT | 配对键与终点是否可比 | 分层保留；预测列不得补测量 |
| I.L1.OPED.BED | `EndLocation` 点 vs 标准 BED 区间；`A(/T)` vs `(A/T)` | 通用解析器会错坐标 | OPED.predict_core | 版本语法与来源行 | 无作者示例确认则 `required_missing` |
| I.L1.EASYPRIME.RAWx | 四组件行粒度；文件未取得；新测 vs Anzalone 复分析未拆 | 四行当四候选会膨胀 N | Easy-Prime PE2/PE3 | 组件→候选聚合；GSE 拆分 | blocked；不把 README 当数据 |
| I.L1.PRIMENET.MUT_EPI | mutated 表观是否预测前坐标映射；占位标签 | 未知表观填 0 会冒充无信号 | PrimeNet.with_epigenetics | 表观合法性与泄漏 | 不填零；可改挂 no_epigenetics 或缺失 |
| I.L1.DEEPPE.WINDOW | 47 nt vs 权重配对 vs 后续 99 bp 比较 | 不得把窗填给 DeepPrime 或 TFM | DeepPE 三子模型 | 文件-权重-窗口 | 三头分列；权重 missing |
| I.L1.OPTIPRIME.CTX | 文件名路由、回退因子、时间默认 | 默认时长 ≠ 观测时长；按测试挑因子泄漏 | OptiPrime PREDICT/DESIGN | 可核验 `context_id` 与因子表 | 文件名 forbidden；缺因子 `required_missing` |
| I.L1.OPTIPRIME.PBS13 | Lib-MMR/Lib-CV PBS=13 | 不能评任意 PBS 优化 | OptiPrime | 设计空间边界 | 任务不得扩成任意 PBS |
| I.L1.OFF.PETAG | PE-tag 捕获终点 vs DeepPrime-Off 指定位点打分 | 未测位点当真阴性 | DeepPrime.Off | 终点是否同合同；阴性空间 | 指定位点任务与发现任务分开 |
| I.L1.PRIDICT2.W_MU3 | HEK decoder `W_mu (3,72)` 与 v1 同形状 | 形状匹配 ≠ 三类产物 | PRIDICT2 评分 | 三输出维的分子/分母/名称 | 不继承 v1 头名 |
| I.L1.CLINVAR.OBJ | Feat8 行是参考位点设计还是实验构建 | 序列 hash ≠ 位点 | DeepPrime 训练对象；PRIDICT2 Model B 暴露 | `construct_id` vs `target_locus_id` | ClinVar 不得当 PRIDICT2 新监督 |
| I.L1.TFM | 无执行包 | 不得借其他模型窗 | TFM | 无专属数据可裁定 | U01–U12 仍 unknown |
| I.L1.DP67 | DeepPrime6/7 窗口/头/与 PE6/PE7 数据关系 | 不得继承 74 nt | DeepPrime6/7 | 对象分列 | 全部 required_missing |

## 模型侧已相对清楚、不交第一层冒充对象的事项

- Genet `select_cols` 列名 vs 训练 `dp_utils_data.select_cols` / `mean.csv` vs `mean_231124.csv`  
- Genet `exp(mean)-1` vs 论文 softplus  
- PRIDICT2 默认 `run_ids=[0]` vs `--use_5folds`  
- S03 keys-only ≠ `load_state_dict` ≠ 原生复现  
- 个人克隆 ≠ PE Arena 冻结仓  

这些是入口合同，不是源科学对象。
