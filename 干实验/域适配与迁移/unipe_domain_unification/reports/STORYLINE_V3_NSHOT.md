# UniPE 叙事 v3：少量目标观测如何改变统一历史的使用

统一不是无条件混合，也不是遇挫就回退 target-only。第三轮把这句话收成更窄的机制问题：**那 k 条目标观测，是被当成对下面查询的定标证据，还是只是多出来的训练行？**

便宜→贵仍是应用，不是方法定义。本文件不提前写“域标记已经解决统一”。claim 状态：`established` = 本仓库可复核且边界清楚；`exploratory` = 本轮真实 TabPFN、但是合成小矩阵；`hypothesis` = 有机制理由、未在真实 PE 上新推理；`missing` = 缺数据或未跑。

## 1. 必须先分开的三层

| 层 | 问题 | 本轮 |
|---|---|---|
| 1 | 预测是否随 shot 标签变 | 变。无标记时弱，k=16 与 Jacobian 才过预注册阈值 |
| 2 | 模型是否使用 shot 与 query 的同域关系 | 无标记时不使用。正确或一致重编码的 query-relative 列会切换函数 |
| 3 | 这是否变成未见点上的正确校准或条件适配 | 全局尺度：是。局部反转：部分。远离 shot：证据不足 |

预测改变 ≠ 正确利用了目标域关系。跨文献旧曲线把检索变化和预测器变化混在一起，回答不了这一层。

## 2. 统一历史在无标记拼接里占上风

正式 F1 没有 `source_study`，跨文献当前路径也没有 query-domain 列。上下文只是源行加 shot 行。在同分布 X、不同域函数的合成上，官方 TabPFN 的无标记混合预测贴近源函数 \(f_A\)，不贴近目标 \(f_B\)。

| claim | 状态 | 证据 |
|---|---|---|
| 当前跨文献检索是 feature-only，纯改 shot_y 不改源 ID | established | `NSHOT_PATHWAY_AUDIT.md`；本轮零效应检查 |
| 无标记拼接在尺度偏移上接近 y_A | exploratory | 评估 growing k=4：MAE_A 0.019，MAE_B 0.124；source-only MAE_A 0.013 |
| k=16 无标记仍远差于 target-only | exploratory | MAE_B 0.116 vs target-only 0.016 |
| 置乱 shot 配对仍可保留整体尺度 | exploratory | k=16 permute MAE_B 0.103，不回到 source-only |
| 用源模型伪标签替换 shot_y 等于撤掉那点弱拉力 | exploratory | k=16 source_pseudo ≈ source-only |
| 旧跨细胞 X+y 检索与跨文献是同一算法 | 不成立 | 路径审计；本轮 joint Jaccard 因源库=N 而是空话 |

这解释用户的怀疑在**现有跨文献封装**上为什么合理：模型没有被告诉“这 k 行是给下面这些查询定标的”。敏感存在，定标关系不存在。

## 3. 少量目标观测要先被绑定到查询

当把同一批数字改写成 query-relative 标记（源=0，shot=1，query=1；或全局对调的 consistent_recode）时，尺度偏移上的预测切到 \(f_B\)。把查询标成 0（query_swap）则切回 \(f_A\)。随机 0/1 列跟无列一样。

| claim | 状态 | 证据 |
|---|---|---|
| 正确 shot–query 同域标记降低目标 MAE，并离开 y_A | exploratory | scale k=4 MAE_B 0.040 vs blind 0.124；k=16 0.012 vs 0.116 |
| 错误 query 归属把模型送回源函数 | exploratory | query_swap MAE_A 优于 correct，MAE_B 差于 blind |
| 关系不是数字“1”的特殊含义 | exploratory | consistent_recode ≈ correct_binding |
| 行顺序不是绑定本身 | exploratory | 打散后中位 \|Δpred\| ≤ 0.011，MAE 同侧 |
| 无偏移时加标记不造成 >0.02 MAE 误伤 | exploratory | +0.005 / −0.0002 |
| cheap→expensive 里查询永远标 1，已经证明绑定 | 不成立 | 应用封装从不做 query_swap / random / recode |
| 域标记已写入正式 F1 | 不成立 / 禁止 | 本轮是单独实验契约；`source_study` 仍不得进正式特征 |

因此 UniPE 的“少量目标观测改变历史知识的使用”，在本轮可执行的意思是：历史提供 \(f_A\) 的结构，目标 shots 只有在与查询共享域指示时才把结构改写成 \(f_B\)。没有这个指示，历史压过 shots。

## 4. 正确适配不是一种偏移

全局正仿射可以用 shots 上的显式 OLS 赶上或超过带标记的 TabPFN。这是命题 1 的 MAE 版本：排序本来就可恢复，校准是尺度。局部反转没有同一仿射可修。k=16 带标记改善排序与 MAE，k=4 仍不如只用 4 个目标点。覆盖缺口未进正式矩阵。

| claim | 状态 | 证据 |
|---|---|---|
| 尺度偏移上，正确标记接近显式仿射 | exploratory | k=16 MAE_B：correct 0.012，affine 0.008，blind 0.116 |
| 局部反转可用一次全局仿射代替绑定 | 不成立于本构造 | k=16 affine 0.149 vs correct 0.110 |
| 局部反转 k=4 已稳定正确适配 | 不成立 | correct 0.146，target-only 0.122，对 blind 只好 0.009 |
| 改进已越出 shot 邻域 | missing | k=4 仅 2 个远点；k=16 零远点 |
| 真实跨文献高 y 低估可用同一 marker 修好 | hypothesis / 未跑 | 本机无 prepared.npz，旧 parquet 不能做新输入干预 |

第二轮的可靠度选择器回答“用不用源”。第三轮回答“源与 shot 在输入里是否被标成不同条件”。两问都还在，不能互相替代。暂停继续堆选择器。

## 5. 和真实 PE 的距离

跨文献 64-shot 的负迁移（target-only ρ 0.7407 vs mixed 0.6785）仍是发现集再分析，不是本轮新推理。本轮说明：若那次运行同样没有 query-domain 列，则“加入源有害”里混合着“模型无法分辨哪些行是给这些查询定标的”。这是机制假说，不是对那 18199 行的新证明。

cheap→贵、Sousa、OptiPrime 的应用结论不因本轮改写。Sousa 上冲突感知仍未赢过 cheap Top-K。

## 叙事收束

分散的 PE 历史只有在查询被允许指向“哪一段历史、哪一段目标观测”时，才能被当成可校准的先验。当前默认拼接把 n-shot 写成普通行；官方 TabPFN 在受控同分布任务上就按普通行处理——对标签有反应，对域关系要等标记。UniPE 下一步不是再叠一层可靠度分数，而是：在真实 X 上重复 shot_y / query 归属干预，并决定 query-relative 域指示能不能成为单独实验契约，而不是偷偷回到 `source_study`。
