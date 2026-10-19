# S03 环境说明（正式；提案，未创建容器）

日期：2026-09-17。integrator：Agent C。环境锁定提案 **听 B**（承接 `_drafts/B/environment_spec.md`）。  
**未创建容器。未验收数值等价。** 跨版本反序列化（例如用更新的 torch 打开旧 `state_dict`）不等于数值等价。本步未为探查安装完整 CUDA/PyTorch 栈，也未下载大权重。keys-only 所用 `.venv-pridict2` 不是锁定环境。个人克隆探查环境 ≠ PE Arena 冻结仓。

本机观察（非锁定环境）：

- 系统 Python 3.13：无 torch / RNA / xgboost / genet；有 numpy、pandas、sklearn。
- `TFM Project/.venv-pridict2`：Python 3.10.20，torch 2.0.1 cpu。沙箱 import 曾 segfault；在无沙箱下可用于 keys-only `torch.load`。
- `.venv-deepprime`：无 torch（若仍存在）。
- ViennaRNA：未核到可用安装。

---

## DeepPrime / GenET（提案）

| 项目 | 提案锁定 | 备注 |
|---|---|---|
| Python | 3.8（hkimlab/DeepPrime 作者 req）或 Genet 当前支持版本 | 两入口不得混称已等价 |
| torch | 1.10.0+cu113（作者）或 1.11.0+cu113（hkimlab clone req） | 本机 2.0.1 cpu 仅用于键名读取 |
| tensorflow | 2.8.0（DeepSpCas9） | 本步未装载 TF checkpoint |
| ViennaRNA | 2.5.1 或 clone 的 2.5.0a5 | 小版本差未验收 |
| genet | 0.17.2；commit 线索 `0d90bd10` | 缓存 PrimeEditor.py 未钉该 commit |
| genet-models | 含 `mean_231124.csv` 的发布树 | 个人 hkimlab 克隆缺该文件名 |

未跑官方 `DeepPrimeGuideRNA` 查询。

## PRIDICT 1.0（提案）

与 PRIDICT2 同族架构观察（decoder 键名相似），但权重与三类头合同独立。环境以作者 prieml / 仓库 yml 为准，**本步未找到并钉死完整 yml**。torch 2.0.1 cpu 仅 keys-only。完整方法还需特征计算依赖。unknown 项见缺件清单。

## PRIDICT2.0（提案）

来源：个人克隆旁路文件 `PRIDICT2_ENVIRONMENT.md`、`requirements-pridict2-core.txt`（只读，未改写）。

| 项目 | 提案 |
|---|---|
| Python | 3.10.12（yml）/ 本机 venv 3.10.20 |
| tensorflow | 2.13.1（yml，DeepCas9） |
| torch | 2.0.1 cpu（pip，排除 TF 冲突） |
| 其他 | 特征流水线依赖未逐项验收 |

未创建容器。未跑 `deeppridict`。默认 `run_ids=[0]` 与 `--use_5folds` 是**不同部署记录**。

## DeepPE 三子模型（提案）

官方补充代码环境（TF/Keras 年代栈）**未钉**。本地无原生权重，故未装载。禁止用 PrimeNet 重训目录代替。

## OptiPrime（提案）

README 宣布 `weights/*` 与 Rx/图结构。Python/依赖 **unknown** 直至取回仓库。未创建环境。文件名解析细胞/实验室不得写入 PE Arena 默认输入合同。

## MinsePIE（提案）

| 项目 | 提案 |
|---|---|
| Python | 3.8 |
| xgboost | 1.5.0 |
| ViennaRNA | 2.4.18（与 DeepPrime 2.5.x 分列） |

权重未在本地，未装载。相对输出 ≠ 绝对效率。

## OPED / Easy-Prime / PrimeDesign（提案）

OPED、Easy-Prime：官方依赖文件未取回，记 unknown。  
PrimeDesign：规则生成，无学习栈；运行时依赖 unknown。

## PrimeNet（提案）

本地 `.pth` 无法作为 zip 打开。即使日后用官方完整文件装载，仍须锁定：torch 版本、表观轨道版本、输入通道数。本步**不**用损坏文件冒充已复现。蒸馏 `student.pth` 与他模型目录排除在原版环境之外。

## ePRIDICT light / full（提案）

xgboost json + 染色质轨道。light 与 full 轨道集合不同，环境分列。轨道体积大，**禁止为探查下载**。本步未安装 xgboost 专用于该模型。

## 简单固定参照

无容器。无随机种子冒充模型权重。规则定义见 S01。

## TFM

公开包 unavailable。研究内执行环境 unknown。不为 TFM 创建或宣称环境。

## DeepPrime6 / DeepPrime7 候选

live README（2026-09-17）与 S02 稀疏记录分叉。环境以各自仓库为准，**未取回权重故未提案钉死数值栈**。不得套用原版 DeepPrime 的 torch 1.10+ViennaRNA 2.5 合同而不验收。

---

跨模型禁则：DeepPrime / MinsePIE / PRIDICT2 的 ViennaRNA 或 torch 小版本不得自动共用。DeepSpCas9（DeepPrime）与 DeepCas9_Final（PRIDICT2）文件名不同，在哈希证明相同前视为不同上游资产。
