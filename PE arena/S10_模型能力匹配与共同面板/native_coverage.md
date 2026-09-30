# 原生覆盖与共同面板（S10 Agent B 草稿）

日期：2026-09-30。**decision：提案 / 未验证。**  
原生覆盖 = 每模型族**全部合法范围**另报。共同面板 = 固定模型组的预先合格科学对象（同一编辑、构建、条件、候选池、终点、共同独立性）。二者必须分开。不能在预测后取成功行交集得到「共同面板」。窄面板的好结果不外推全领域。

`panel_id=unassigned`。共同面板**为空**。`C_task`／`C_end` **未核定**。`S_m` 本步不取得。静态可用 ≠ 已参评。工程试跑名单（DeepPrime、PRIDICT2、简单固定参照）**不是**正式母集，也不是原生覆盖已通过。

## 1. 共同面板（空）

| 字段 | 本步 |
|---|---|
| 固定模型组 | 未指定 |
| 预先合格对象 | 无 |
| 成员 | `[]` |
| 原因 | 本步 `in_R` 仅 3 个来源内切片（ClinVar×DeepPrime B2；MinsePIE INS），终点与对象不相交，不能构成共同比较面板 |

不得把这 3 行写成「已经可以比所有模型」。不得把 TP53 单基因、四位点插入或 ClinVar 处理后效率外推成全领域。

## 2. 各族合法范围（另报，不是共同面板）

### DeepPrime

- **合法：** 已有 pegRNA、恰好 74 nt target、PBS 与 target 反向互补、`edit_len∈{1,2,3}` 的 sub／ins／del。来源内 ClinVar 处理后效率可作为 B2／R0 线索。FT 检查点按细胞／编辑器 `routing_only`；无匹配检查点只能登记未条件化外推，不能静默换权重。
- **本步 R：** GuideRNA 与 FT 族 × 未物化 ClinVar B2（事实充足；缺权重不缩小 R）。
- **不是：** TP53 60 nt sensor（`ignored_by_model`）；启发式 74 mer；hg38 补侧翼；Diverse 99 nt 无批准切片；>3 bp 截短后宣称支持；单头造纯度；把缺权重写成能力外。生成入口是另一变体，不能替代已有候选 B1。

### PRIDICT / PRIDICT2

- **PRIDICT v1：** 三类头能力登记在案；窗口与 67 特征 **required_missing**。不得继承 PRIDICT2 窗或头名。
- **PRIDICT2 已有候选：** Diverse 物理窗与训练窗必须声明其一；B2／B3（HEK／K562 `routing_only`，不是 ComBat）在 S06 有来源内路径。**本步 Diverse.B1 包组数 0，B1 指标无定义。** ClinVar 对 Model B 是已见监督，**不得**进入共同未见 U。
- **生成器：** 只挂 B7；会改产物的选项关闭后才能谈原 B1 请求。

### DeepPE

- 三套独立分数 + 定量脚本。专用窗／权重未核。不得借用 74／99／60 nt。定量脚本不是预测器。PrimeNet 仓库重训目录不是原版。

### OptiPrime

- PREDICT：完整 pegRNA、机制描述符、显式背景（禁止文件名捷径）。ODE `100*c6(t)` 与 `corr_perc`／`percIns` 不同分母。PBS=13 是自有文库约束。DESIGN 不得替换已测 B1 池。权重未取不划出 U。

### MinsePIE

- **仅**相对插入丰度（四位点／三细胞量级，不是全基因组）。原生 percIns 在 INS 包进入 R。禁止仿射、z 或百分比外观进入 B2。results 与 screendata 禁止相加。

### OPED / EasyPrime / PrimeDesign / NYGenome / PrimeVar / PRIMEDel

- OPED 核心：排序分，B1／R0；网页生成另列。EasyPrime PE2／PE3 分列；PE2 无 ngRNA ≠ 距离 0；rawX blocked 是资产／解析，不是把四族效率表判不合格。PrimeDesign／NYGenome／PrimeVar：设计，非效率真值。PRIME-Del：成对设计整体，不得拆成两条单 guide。

### PrimeNet / ePRIDICT

- PrimeNet 含表观：三类结局；表观必须落在实际被编辑位置；损坏 zip ≠ 已可评。无表观变体不得给含表观权重填 0。ePRIDICT：位置／染色质，不是 pegRNA 效率；TRIP LUT 未认证则位置 `required_missing`；spacer／PBS／RTT `ignored_by_model`。

### SimpleFixedReference

- 只在**已测多候选组**上作为 B1 对照。随机闭式需要 `N_g≥k`。Diverse 保守窗公式无定义。不读效率标签。几何启发式不得把 NYGenome PBS13／RTT16／NGG 说成普遍最优。

### TFM / DeepPrime6 / DeepPrime7

- 能力 **unknown**，保留在 U 的未知列，不因缺席退出分母。公开包 unavailable 不是能力外。不得借用他模型窗／头。

## 3. 覆盖口径（本步不计算数值）

- `C_task=|S|/|R|`、`C_end=|S|/|U|`：S 为空且未运行 → **未核定**，不是 0%，也不是 100%。
- 零分母：不适用。未知分母：未核定。
- 高 C_task 将来只支持就绪子集接通；「绝大多数能力内任务可评」需要 C_end 与任务族／来源广度。
- 数据就绪率 `|R|/|U|` 另报；本步不填百分比。
