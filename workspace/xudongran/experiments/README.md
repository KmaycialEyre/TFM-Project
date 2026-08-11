# 实验目录

今后每个具体研究问题在这里建立独立目录，只保存数据读取、运行配置和评估逻辑。TL-ANDI 等可复用算法放在 `pipelines/`，更细的计算组件放在 `modules/`，多个实验可以调用同一份实现。

生成结果统一写入 `workspace/xudongran/logs/experiments/`；该目录已被 Git 忽略。目前没有放入论文的数据生成或结果复现实验。
