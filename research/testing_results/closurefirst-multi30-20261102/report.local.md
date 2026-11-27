Proxy-tagged tasks left out (no residential proxy). --include-proxy counts them.

| arm | tasks | success | solved | min_mean | min_median | steps | exec_calls | exec_in_k | exec_out_k | claude_usd | gpu_usd | usd | detection | flagged | recovery |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| closurefirst | 30 | 85.9% | 22 | 22.4 | 18.7 | 10.3 | 33.2 | 1091 | 15.0 | $0.093 | - | - | 0% | 1 | 100% |
| pointer | 30 | 89.1% | 23 | 31.8 | 25.1 | 15.2 | 39.1 | 1358 | 21.5 | $0.186 | - | - | 0% | 1 | 100% |
| baseline-multi30-20261025-fixed | 23 | 64.6% | 13 | 19.2 | 16.3 | 28.3 | 28.3 | 517 | 10.0 | $0.000 | - | - | 10% | 2 | 50% |

On the 23 tasks every arm finished:

| arm | tasks | success | solved | min_mean | min_median | steps | exec_calls | exec_in_k | exec_out_k | claude_usd | gpu_usd | usd | detection | flagged | recovery |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| closurefirst | 23 | 81.7% | 17 | 24.7 | 21.2 | 11.7 | 36.0 | 1230 | 15.7 | $0.094 | - | - | 0% | 1 | 100% |
| pointer | 23 | 85.8% | 18 | 35.2 | 26.8 | 17.5 | 41.8 | 1515 | 23.4 | $0.193 | - | - | 0% | 1 | 100% |
| baseline-multi30-20261025-fixed | 23 | 64.6% | 13 | 19.2 | 16.3 | 28.3 | 28.3 | 517 | 10.0 | $0.000 | - | - | 10% | 2 | 50% |

Paired McNemar tests of closurefirst against each arm:

| arm | solved only by closurefirst | solved only by the arm | p |
|---|---|---|---|
| pointer | 1 | 2 | 1.000 |
| baseline-multi30-20261025-fixed | 4 | 0 | 0.125 |

### closurefirst: Pointer details

| task | score | steps | gate | milestones (final) | decision | executor calls | tool calls | code share | phantom | compactions |
|---|---|---|---|---|---|---|---|---|---|---|
| 1f18aa87 | 1.0 | 3 | feasible | 6/6 | DONE | 35 | 35 | 96% | 0 | 0 |
| 2373b66a | 1.0 | 4 | feasible | 5/5 | DONE | 15 | 15 | 71% | 0 | 0 |
| 2b9493d7 | 1.0 | 1 | feasible | 4/4 | DONE | 15 | 15 | 100% | 0 | 0 |
| 337d318b | 1.0 | 2 | feasible | 6/6 | DONE | 22 | 28 | 100% | 0 | 0 |
| 3680a5ee | 1.0 | 4 | feasible | 6/6 | DONE | 18 | 18 | 73% | 0 | 0 |
| 47f7c0ce | 0.8035433081070689 | 29 | feasible | 9/9 | DONE | 61 | 61 | 41% | 1 | 0 |
| 48c46dc7 | 1.0 | 2 | feasible | 10/10 | DONE | 38 | 38 | 100% | 0 | 0 |
| 48d05431 | 1.0 | 3 | feasible | 6/6 | DONE | 22 | 22 | 87% | 0 | 0 |
| 510f64c8 | 1.0 | 3 | feasible | 5/5 | DONE | 14 | 14 | 71% | 0 | 0 |
| 5df7b33a | 0.9957351432036634 | 3 | feasible | 6/6 | DONE | 21 | 21 | 85% | 0 | 0 |
| 69acbb55 | 0.0 | 4 | feasible | 8/8 | DONE | 69 | 90 | 100% | 0 | 0 |
| 6d72aad6 | 1.0 | 1 | infeasible | 0/0 | FAIL | 0 | 0 | 0% | 0 | 0 |
| 6f4073b8 | 1.0 | 25 | feasible | 6/6 | DONE | 42 | 45 | 20% | 0 | 0 |
| 7e287123 | 1.0 | 20 | feasible | 6/6 | DONE | 43 | 43 | 46% | 0 | 0 |
| 82e3c869 | 1.0 | 2 | feasible | 6/6 | DONE | 38 | 38 | 100% | 0 | 0 |
| 873cafdd | 1.0 | 35 | feasible | 14/14 | DONE | 62 | 62 | 24% | 0 | 0 |
| 8df7e444 | 0.0 | 1 | feasible | 6/6 | DONE | 19 | 19 | 100% | 0 | 0 |
| 91190194 | 1.0 | 25 | feasible | 7/7 | DONE | 46 | 46 | 27% | 0 | 0 |
| a503b07f | 1.0 | 1 | feasible | 4/4 | DONE | 13 | 13 | 100% | 0 | 0 |
| a74b607e | 1.0 | 8 | feasible | 5/5 | DONE | 31 | 31 | 50% | 0 | 0 |
| a82b78bb | 0.0 | 50 | feasible | 3/6 | - | 83 | 83 | 30% | 0 | 0 |
| acb0f96b | 1.0 | 1 | feasible | 2/2 | DONE | 7 | 7 | 100% | 0 | 0 |
| aceb0368 | 1.0 | 6 | feasible | 6/6 | DONE | 34 | 34 | 79% | 0 | 0 |
| bb83cab4 | 0.988009592326139 | 11 | feasible | 4/4 | DONE | 36 | 36 | 67% | 0 | 0 |
| c7c1e4c3 | 0.0 | 10 | feasible | 5/5 | DONE | 27 | 32 | 47% | 1 | 0 |
| d9b7c649 | 1.0 | 8 | feasible | 5/5 | DONE | 27 | 27 | 61% | 0 | 0 |
| e1fc0df3 | 1.0 | 18 | feasible | 8/8 | DONE | 68 | 75 | 69% | 0 | 0 |
| eb303e01 | 1.0 | 8 | feasible | 7/7 | DONE | 46 | 48 | 81% | 0 | 0 |
| f5c13cdd | 1.0 | 13 | feasible | 5/5 | DONE | 29 | 31 | 35% | 0 | 0 |
| f7dfbef3 | 0.9963542335333624 | 8 | feasible | 4/4 | DONE | 15 | 15 | 40% | 0 | 0 |

code share: run_python/run_bash/write_file/install/background among state-changing calls (the rest are GUI). phantom: calls to tools that do not exist.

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

GPU (all hosts): 1.96 host-h x $3.36/h = $6.58, $0.22 per evaluated task (30); excludes model-load time before started-at. The arm row's gpu_usd above is blank because the hosts ran in parallel.
