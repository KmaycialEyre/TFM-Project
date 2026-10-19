"""Research experiment imports registered by scientific subject in this checkout."""
from tfm_pe.paths import EXPERIMENT_ROOT
__path__ = [str(EXPERIMENT_ROOT / category) for category in ("预测与排序", "域适配与迁移", "主动学习", "可解释性", "图表与写作")]
