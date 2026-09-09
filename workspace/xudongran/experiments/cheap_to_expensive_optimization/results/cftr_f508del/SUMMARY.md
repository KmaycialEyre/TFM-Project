# Optimization Summary: Cheap-to-Expensive Prime Editing ($Q_{accel}$)

- **Pool Max True Efficiency**: 28.93%

- **Total Budget**: 16 expensive cell trials


## Performance Comparison


| Strategy | SR @ B=4 | SR @ B=8 | SR @ B=16 | Mean Budget to Hit | Mean Final Best (%) | Mean Regret |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| `naive_cheap_topk` | 100.0% | 100.0% | 100.0% | 1.0 ± 0.0 | 28.93% | 0.00 |
| `random` | 40.0% | 60.0% | 100.0% | 6.2 ± 3.9 | 27.64% | 1.29 |
| `rule_heuristic` | 100.0% | 100.0% | 100.0% | 1.0 ± 0.0 | 28.93% | 0.00 |
| `unipe_no_cheap_bo` | 40.0% | 80.0% | 100.0% | 5.4 ± 3.7 | 28.54% | 0.39 |
| `unipe_in_context_bo` | 100.0% | 100.0% | 100.0% | 1.0 ± 0.0 | 28.93% | 0.00 |

## Key Scientific Insights

- **Cheap Prior Acceleration**: Conditioning on cheap-cell pre-screen measurements enables finding a successful lead in fewer rounds compared to cold-start active BO.
- **Sequential Calibration**: Active expensive feedback rapidly identifies discrepancies caused by mismatch repair or chromatin context in precious cells.
