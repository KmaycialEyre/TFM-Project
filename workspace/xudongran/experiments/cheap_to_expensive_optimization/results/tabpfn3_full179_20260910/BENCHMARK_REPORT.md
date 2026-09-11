# TabPFN3: full 179-group OptiPrime replay

179 spacer-target groups, 3 seeds, 5 strategies, 4 rounds of 4 selections. All outcomes are measured HEK293T/HeLa PE2 values.

Success is reaching the within-group target 90th percentile. Summary success rates are fractions. First-hit averages among successful runs and a failure-penalized value (17 for no hit within 16 trials) are both provided.

Groups can contain multiple intended edits at a spacer target. Results concern design selection in these published groups. The model uses the benchmark's existing 13 numeric/design-category features and a cell indicator.

```csv
strategy,n_runs,n_loci,sr_at_b4,sr_at_b8,sr_at_b16,mean_budget_to_hit_successes,mean_budget_to_hit_censored17,mean_final_best,mean_regret
naive_cheap_topk,537,179,0.9553072625698324,0.994413407821229,0.994413407821229,1.6685393258426966,1.7541899441340782,51.847109547190875,0.2664193434174291
random,537,179,0.37988826815642457,0.6052141527001862,0.8994413407821229,6.3892339544513455,7.456238361266294,44.47900668351377,7.634522207094547
rule_heuristic,537,179,0.26256983240223464,0.45251396648044695,0.659217877094972,6.61864406779661,10.156424581005586,37.706484742045824,14.407044148562484
unipe_in_context_bo,537,179,0.7970204841713222,0.9031657355679702,0.9906890130353817,3.107142857142857,3.2364990689013036,50.27789273369942,1.8356361569088904
unipe_no_cheap_bo,537,179,0.37988826815642457,0.5940409683426443,0.888268156424581,6.39412997903564,7.579143389199255,44.31803003249771,7.795498858110595
```

All 2,685 trajectories and 42,960 selections passed coverage, label and history checks.
