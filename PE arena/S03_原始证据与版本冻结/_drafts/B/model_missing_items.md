# S03 模型待补项（Agent B 草稿）

日期：2026-09-17。decision：提案 / 未验证。  
缺件保留潜在资格，不因本步静态调查而关闭。不把缺件写成已复现失败。

## 完整方法缺口（按变体）

### DeepPrime.GuideRNA_existing / generate / FT / Off

- 未 `load_state_dict(strict=True)`，缺键未知。
- 未 dummy forward，输出形状未测。
- base 仅读 model_0；model_1..4 未 keys-only。
- FT 18 族未逐成员哈希、未装载。
- Off 未 keys-only。
- ViennaRNA 未安装；MFE 特征未原生计算。
- DeepSpCas9 TF 未装载。
- Genet `exp(mean)-1` vs 论文 softplus：入口未冻结到已验收数值。
- `mean.csv` vs `mean_231124.csv` 列名对齐未用官方函数验收。
- 个人克隆 `.pt` vs genet-models blob 字节是否相同：unknown。
- 部署权重是否等于 yumin-c `b97a1b77` 训练配方：unknown。
- Cas-OFFinder / 参考基因组：Off 发现路径未登记为本变体资产。

### PRIDICT.v1

- PE Arena 无推理源码缓存。
- 只读 decoder；10 个配套模块 × 5 run 未齐读。
- 归一化/特征最大值参数未从 config 抽出。
- 官方完整环境 yml 未钉。
- 发布默认 run 集合 unknown（是否 run_0 或平均）。

### PRIDICT2

- 只读 Model A run_0 decoder_HEK。
- Model B、K562 头、run_1..4、2023-12 额外 exp 未装载。
- DeepCas9_Final 未 TF 装载。
- 最大值缩放与百分位查找未接入推理。
- 容器未建，数值等价未验收。
- 训练脚本是否完整公开：unknown。

### DeepPE.DeepPE_score / PE_type / PE_position

- 原生权重、输入字典、mean/std、结构软件版本全部缺本地。
- 三子模型文件级映射 unknown。
- 定量脚本未取回。

### OptiPrime.PREDICT / DESIGN

- 本地无克隆。
- `weights/model_1..5`、`pe_model.rx`、背景因子、时间参数未取回。
- 环境 unknown。

### MinsePIE.relative_insertion

- xgboost 模型文件未取回。
- ViennaRNA 2.4.18 未装。
- 相对→绝对效率无作者映射（且本包禁止自行冒充）。

### OPED / Easy-Prime / PrimeDesign

- 权重或规则源码未取回。
- 输入字典 / 归一化 / 集成成员 unknown。

### PrimeNet 有/无表观

- with_epi 本地文件损坏；需官方完整文件。
- 表观轨道未下载。
- 输入通道、归一化、结构软件 unknown_file_level。
- 禁止用重训目录补这个缺口。

### ePRIDICT light / full

- json 模型未取回。
- 染色质轨道未取回（light ~5.3GB，full ~624GB；禁止为探查下载）。
- light 与 full 不得混轨道。

### SimpleFixed

- 无权重缺件。实现与 S01 条文一致性属后续工程，不在本步。

### TFM.unpublished_ordinary_baseline

- 公开包 unavailable。
- 研究内权重/代码/窗口/训练是否完成：全部 unknown。
- 无专属通道可补。图勾选不导入。

### DeepPrime6.candidate / DeepPrime7.candidate

- 权重未取回（6 的 zip 约 595MB 有宣布 sha256；7 的 pth 无本地 sha）。
- 与原版 DeepPrime 的关系、论文状态、输入合同：仍须独立冻结。
- S02 稀疏记录 vs 2026-09-17 live README：以分叉记录，不自动升级成熟度。

## 未调查范围（明确列出）

- NYGenome / PrimeVar / PRIMEDel 可执行包内容。
- Easy-Prime / OPED / OptiPrime / DeepPE 官方仓文件级遍历。
- 全部 FT `final_model_*` 与 genet-models 对应 blob 的哈希对照。
- PRIDICT2 全部 pkl sha256。
- 网页部署（PRIDICT 网页、Easy-Prime 网页）与本地权重是否同一字节。
- CUDA 数值 vs CPU 数值。
- 第一层 S03.2 审计材料之外的私有硬盘权重。

## 可重建入口（权重不在本地时）

见 `artifact_manifest.yaml` 各条 `url_or_local_path` 与 `load_probe_log.yaml` 的 `reconstructible_entry`。本步**没有**去拉这些包。
