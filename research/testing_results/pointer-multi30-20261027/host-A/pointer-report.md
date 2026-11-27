Proxy-tagged tasks left out (no residential proxy). --include-proxy counts them.

| arm | tasks | success | solved | min_mean | min_median | steps | exec_calls | exec_in_k | exec_out_k | claude_usd | gpu_usd | usd | detection | flagged | recovery |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pointer | 30 | 89.1% | 23 | 31.8 | 25.1 | 15.2 | 39.1 | 1358 | 21.5 | $0.186 | - | - | 0% | 1 | 100% |

### pointer: Pointer details

| task | score | steps | gate | milestones (final) | decision | executor calls | tool calls | code share | phantom | compactions |
|---|---|---|---|---|---|---|---|---|---|---|
| 1f18aa87 | 1.0 | 24 | feasible | 4/4 | DONE | 53 | 53 | 39% | 0 | 0 |
| 2373b66a | 1.0 | 5 | feasible | 3/3 | DONE | 20 | 20 | 50% | 0 | 0 |
| 2b9493d7 | 1.0 | 8 | feasible | 3/3 | DONE | 22 | 22 | 25% | 0 | 0 |
| 337d318b | 1.0 | 2 | feasible | 5/5 | DONE | 21 | 24 | 94% | 0 | 0 |
| 3680a5ee | 1.0 | 5 | feasible | 3/3 | DONE | 30 | 30 | 80% | 0 | 0 |
| 47f7c0ce | 0.8035433081070689 | 19 | feasible | 4/4 | DONE | 34 | 43 | 31% | 0 | 0 |
| 48c46dc7 | 1.0 | 10 | feasible | 5/5 | DONE | 54 | 54 | 68% | 0 | 0 |
| 48d05431 | 1.0 | 4 | feasible | 4/4 | DONE | 22 | 22 | 81% | 0 | 0 |
| 510f64c8 | 1.0 | 3 | feasible | 3/3 | DONE | 9 | 9 | 50% | 0 | 0 |
| 5df7b33a | 0.9957351432036634 | 4 | feasible | 4/4 | DONE | 38 | 38 | 89% | 0 | 0 |
| 69acbb55 | 1.0 | 15 | feasible | 5/5 | DONE | 88 | 97 | 91% | 0 | 1 |
| 6d72aad6 | 1.0 | 1 | infeasible | 0/0 | FAIL | 0 | 0 | 0% | 0 | 0 |
| 6f4073b8 | 1.0 | 7 | feasible | 3/3 | DONE | 19 | 19 | 38% | 0 | 0 |
| 7e287123 | 1.0 | 7 | feasible | 3/3 | DONE | 26 | 26 | 73% | 0 | 0 |
| 82e3c869 | 0.0 | 50 | feasible | 0/5 | - | 80 | 83 | 36% | 0 | 0 |
| 873cafdd | 1.0 | 42 | feasible | 4/4 | DONE | 66 | 66 | 5% | 0 | 0 |
| 8df7e444 | 0.0 | 1 | feasible | 3/3 | DONE | 18 | 26 | 100% | 0 | 0 |
| 91190194 | 1.0 | 50 | feasible | 2/4 | - | 62 | 62 | 12% | 0 | 0 |
| a503b07f | 1.0 | 2 | feasible | 4/4 | DONE | 13 | 13 | 88% | 0 | 0 |
| a74b607e | 1.0 | 9 | feasible | 4/4 | DONE | 52 | 52 | 65% | 0 | 0 |
| a82b78bb | 0.0 | 50 | feasible | 2/4 | - | 72 | 72 | 22% | 0 | 0 |
| acb0f96b | 1.0 | 4 | feasible | 3/3 | DONE | 19 | 19 | 75% | 0 | 0 |
| aceb0368 | 1.0 | 18 | feasible | 5/5 | DONE | 53 | 53 | 50% | 0 | 0 |
| bb83cab4 | 0.9384811200678829 | 19 | feasible | 4/4 | DONE | 30 | 34 | 25% | 0 | 0 |
| c7c1e4c3 | 1.0 | 28 | feasible | 4/4 | DONE | 65 | 65 | 24% | 0 | 0 |
| d9b7c649 | 1.0 | 6 | feasible | 3/3 | DONE | 22 | 22 | 62% | 0 | 0 |
| e1fc0df3 | 1.0 | 22 | feasible | 4/4 | DONE | 63 | 63 | 43% | 0 | 0 |
| eb303e01 | 1.0 | 8 | feasible | 4/4 | DONE | 43 | 43 | 75% | 0 | 0 |
| f5c13cdd | 1.0 | 23 | feasible | 3/3 | DONE | 64 | 64 | 57% | 0 | 0 |
| f7dfbef3 | 0.9963542335333624 | 9 | feasible | 4/4 | DONE | 15 | 15 | 33% | 0 | 0 |

code share: run_python/run_bash/write_file/install/background among state-changing calls (the rest are GUI). phantom: calls to tools that do not exist.

min: per-task wall-clock minutes. exec_*: executor LLM calls and tokens (k) per task. claude_usd: gate + planner (or closure planner) at first-party rates of the recorded model. gpu_usd: run host-hours x $3.36/h shared over the run's tasks. detection: flagged share of failed/partial episodes; recovery: solved share of flagged episodes.
