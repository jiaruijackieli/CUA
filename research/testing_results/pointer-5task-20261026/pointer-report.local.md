Proxy-tagged tasks left out (no residential proxy). --include-proxy counts them.

| arm | tasks | success | solved | min_mean | min_median | steps | exec_calls | exec_in_k | exec_out_k | claude_usd | gpu_usd | usd | detection | flagged | recovery |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pointer | 2 | 99.4% | 1 | 31.7 | 31.7 | 17.0 | 33.0 | 1069 | 28.5 | $0.558 | $0.80 | $1.36 | 0% | 0 | - |
| none | 2 | 50.0% | 1 | 27.1 | 27.1 | 41.0 | 41.0 | 780 | 14.1 | $0.000 | $0.45 | $0.45 | 0% | 0 | - |
| closurefirst | 2 | 0.0% | 0 | 71.2 | 71.2 | 50.0 | 56.5 | 2318 | 66.7 | $0.041 | $0.45 | $0.49 | 0% | 0 | - |

On the 2 tasks every arm finished:

| arm | tasks | success | solved | min_mean | min_median | steps | exec_calls | exec_in_k | exec_out_k | claude_usd | gpu_usd | usd | detection | flagged | recovery |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pointer | 2 | 99.4% | 1 | 31.7 | 31.7 | 17.0 | 33.0 | 1069 | 28.5 | $0.558 | $0.80 | $1.36 | 0% | 0 | - |
| none | 2 | 50.0% | 1 | 27.1 | 27.1 | 41.0 | 41.0 | 780 | 14.1 | $0.000 | $0.45 | $0.45 | 0% | 0 | - |
| closurefirst | 2 | 0.0% | 0 | 71.2 | 71.2 | 50.0 | 56.5 | 2318 | 66.7 | $0.041 | $0.45 | $0.49 | 0% | 0 | - |

Paired McNemar tests of pointer against each arm:

| arm | solved only by pointer | solved only by the arm | p |
|---|---|---|---|
| none | 0 | 0 | 1.000 |
| closurefirst | 1 | 0 | 1.000 |

### pointer: Pointer details

| task | score | steps | gate | milestones (final) | decision | executor calls | tool calls | code share | phantom | compactions |
|---|---|---|---|---|---|---|---|---|---|---|
| 91190194 | 1.0 | 27 | feasible | 4/4 | DONE | 38 | 38 | 7% | 0 | 0 |
| bb83cab4 | 0.988009592326139 | 7 | feasible | 4/4 | DONE | 28 | 34 | 71% | 0 | 0 |

code share: run_python/run_bash/write_file/install/background among state-changing calls (the rest are GUI). phantom: calls to tools that do not exist.

min: per-task wall-clock minutes. exec_*: executor LLM calls and tokens (k) per task. claude_usd: gate + planner (or closure planner) at first-party Opus 5.5 rates. gpu_usd: run host-hours x $3.36/h shared over the run's tasks. detection: flagged share of failed/partial episodes; recovery: solved share of flagged episodes.
