# 标签状态字典（对评分器的约束；正式）

日期：2026-09-23。Agent C 收束。评分码听 B。科学缺失听 A。对照不删。  
decision：提案 / 未验证。  
评分器不填零、不把状态编码成效率。

| 状态码 | 含义 | 真实行 | 可否当 y | 对模型输出 | 禁止 | A 对照 |
|---|---|---|---|---|---|---|
| `measured_zero` | 分母有效且分子为 0 的实测零编辑 | 需确认「有效覆盖且 correct=0」。D16 `peg_0` **不是**此状态 | 可以（合同内 fraction 0） | 承担真实误差 | 把零深度文件 0 或 Feat8 处理后 0 算进来 | A：本步不自动标此项 |
| `measured_nonzero` | 分母有效且分子>0 | D16 R1 `peg_2`：aligned=1431, correct=23, `corr_perc=1.607268`；A 另举 `peg_4` | 可以 | 同终点比较 | 改成纯度或功能分数 | 实测非零 |
| `below_lod` | 低于检测限 | 本缓存**没有**作者给出的检测限数值。`peg_1` aligned=2 是低深度，**未**自动生成 LOD | 不可当点真值，除非合同定义删失模型 | 不强迫点预测对上界取中 | 无 LOD 信息自行生成 | 低于检测限 |
| `not_measured` | 计划了但无测量信息 | Diverse HEK 空；B 示例也写 D16 R1 `peg_0` aligned=0 | 否 | 主分析缺失=该面板未完成，不填 0 效率 | `WT_perc_backsub=100` 当成全 WT 真值 | A 把 HEK 空定为未测；**peg_0 科学身份听 A 的定义未知** |
| `failed_experiment_or_quant` | 实验/定量失败、覆盖不足、分类失败 | D3 分类失败词；零深度亦可落入此码 | 否 | 运行失败分列，不写入 y=0 | 失败候选制造零效率真值 | 实验/定量失败 |
| `definition_unknown` | 列存在但分子/分母未识别 | Feat8 0（`AMB.DP.ZERO`）；MinsePIE 相对量若被误标绝对率 | 否（对该任务） | 终点不可识别则阻断该任务 | 靠高相关改写资格 | 定义未知 |
| `undefined_no_coverage`（A 科学码） | 分母为 0，百分比为边界填充 | D16 `peg_0`；backsub WT%=100 | 否 | 阻断 B2 真值，不删除设计行 | 当实测零或全 WT | `BLK.TP53.ZERO` |
| `prediction_column` | 作者表中的模型输出 | sheet 7 `PRIDICT2_0_editing_Score_deep_HEK=45.911586` | 否 | 只可用于 R0/历史重放 | 填补缺失测量 | `BLK.SHEET7.PRED` |
| `design_score` | 设计启发式 | `PEGG_score=3.72` | 否 | 可作几何参照对照，不是 y | 当编辑效率 | `EC.TP53.DESIGN.*` |
| `library_scaled_relative` | 相对量且含文库缩放 | MinsePIE Set2 乘数；`percIns` 3171 行 ≠ 重复均值 | 仅 INS 任务，且保留处理历史 | 不得用查询集重算 z | 覆盖为绝对率 | `BLK.MINSEPIE.B2` |
| `screen_or_function` | 功能/富集/细胞比例 | TP53 Nutlin 未缓存；Herger/CFTR 功能未取 | 否（对 DNA 精确编辑任务） | 扩展任务另合同 | 与 D16 corr_perc 互换 | `BLK.TP53.NUTLIN`／`BLK.P0.MISSING` |
| `unknown_denominator`（A 科学码） | 处理后 0，无深度 | Feat8 `Measured_PE_efficiency==0` | 否（不得当实测零） | 保持 native 0 | 与 D16 零对齐合并 | `AMB.DP.ZERO` |

未决项：B 把 `peg_0` 示例写入 `not_measured`；A 写入 `undefined_no_coverage`。正式表两行都保留。评分执行：先排除 `measured_zero`，再按科学阻断 `BLK.TP53.ZERO`。

## 评分器执行顺序（提案）

1. 先读状态码，再读数值。  
2. `not_measured` / `failed_*` / `definition_unknown` / `undefined_no_coverage` 不进入该任务主分母的误差；覆盖账目另计。  
3. 背景扣除中间量可为负：保留未截断值；先裁后平均 vs 先平均后裁是不同标签版本。  
4. 技术 reads 不自动构成独立细胞。  
5. 未公开失败设计时登记选择偏差。  
6. 原生越界预测保留并承担误差；评分器不临时裁剪。  
7. `AMB.DP.ZERO` 与 `BLK.TP53.ZERO` 分列，禁止混成一种「零」。
