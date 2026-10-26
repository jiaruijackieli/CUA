"""Constraint Closure experiments: optimality, policy comparison and ablations.

    cd research && PYTHONPATH=.:../OSWorld uv run --project ../OSWorld python -m constraint_closure.sim.experiments --out sim_results
    # add the LLM-verification-timing baseline (one LLM call per task, cached):
    ... --llm-model Qwen3.8-27B --base-url http://127.0.0.1:8000/v1   (open model on the GPU host)

Writes results.json and report.md to --out. All episodes for one trial share a random seed across
policies (common random numbers), so differences between policies are paired.

    --experiments e4        run only E4 and merge it into an existing results.json

Policy names accept "+"-separated variants: noreopen, checksN (N checks at the closure point), progN
(progress check every N writers of an open constraint), kN (period of `periodic`).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from statistics import mean

from ..closure import POLICIES, build_schedule
from ..graph import build_precedence, closure_objective, perturb
from ..optimizer import RULES, closure_first, optimal_order, planner_order
from ..bench.scenarios import SCENARIOS
from .simulator import SimConfig, simulate
from .synthetic import random_task

BASE_POLICIES = ["none", "end", "periodic", "after_change", "closure_detect", "closurefirst", "optimal"]


# --- aggregation ------------------------------------------------------------------------------------

def ci95(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return 1.96 * math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs))


def aggregate(eps) -> dict:
    delays = [d for e in eps for d in e.detection_delays]
    passed = sum(e.passed_verifications for e in eps)
    succ = [float(e.success) for e in eps]
    return {
        "n": len(eps),
        "success": mean(succ), "success_ci": ci95(succ),
        "csr": mean(e.constraint_satisfaction for e in eps),
        "verifications": mean(e.verifications for e in eps),
        "stale_rate": sum(e.stale_verifications for e in eps) / passed if passed else 0.0,
        "detection_delay": mean(delays) if delays else 0.0,
        "detected_frac": (sum(e.detected for e in eps) / max(1, sum(e.violations for e in eps))),
        "recovery": mean(e.recovery_actions for e in eps),
        "actions": mean(e.actions for e in eps),
        "final_violations": mean(e.final_violations for e in eps),
        "objective": mean(e.objective for e in eps),
        "planner_objective": mean(e.planner_objective for e in eps),
    }


def paired_diff(a, b) -> dict:
    """Success of episodes `a` minus `b`, paired by task and seed."""
    d = [float(x.success) - float(y.success) for x, y in zip(a, b)]
    return {"diff": mean(d), "ci": ci95(d), "n": len(d)}


def variant_cfg(cfg: SimConfig, variant: str) -> SimConfig:
    kw = {**cfg.__dict__, "reopen": True}
    for tok in filter(None, variant.split("+")):
        if tok == "noreopen":
            kw["reopen"] = False
        elif tok.startswith("checks"):
            kw["closure_checks"] = int(tok[6:])
        elif tok.startswith("prog"):
            kw["progress_every"] = int(tok[4:])
        elif tok.startswith("k"):
            kw["period"] = int(tok[1:])
        else:
            raise ValueError(f"unknown policy variant {tok!r}")
    return SimConfig(**kw)


def run_policies(tasks, policies, cfg: SimConfig, seed: int, noise=(0.0, 0.0), llm_points=None, rule="ratio_ls",
                 reps: int = 1, return_eps: bool = False):
    """tasks: list of gold TaskGraphs. The believed graph is the gold one, optionally perturbed."""
    out = {p: [] for p in policies}
    cfgs = {p: variant_cfg(cfg, p.partition("+")[2]) for p in policies}
    for i, gold in enumerate(tasks):
        believed = perturb(gold, noise[0], noise[1], random.Random(seed * 7919 + i)) if any(noise) else gold
        scheds = {p: build_schedule(believed, p.split("+")[0], rule, cfgs[p].period) for p in policies}
        for r in range(reps):
            for p in policies:
                rng = random.Random(seed * 1_000_003 + i * 101 + r)
                pts = llm_points.get(i) if llm_points else None
                out[p].append(simulate(gold, believed, p.split("+")[0], cfgs[p], rng, rule, pts, schedule=scheds[p]))
    agg = {p: aggregate(eps) for p, eps in out.items()}
    return (agg, out) if return_eps else agg


# --- experiments ----------------------------------------------------------------------------------

def exp_optimality(trials: int, seed: int, sizes=(6, 8, 10, 12, 14, 16, 18), m: int = 4) -> dict:
    res = {}
    for n in sizes:
        ratios = {r: [] for r in ("planner",) + RULES}
        times = {r: [] for r in RULES + ("optimal",)}
        for t in range(trials):
            g = random_task(n, m, random.Random(seed * 31 + n * 1000 + t))
            preds = build_precedence(g).preds
            t0 = time.perf_counter()
            opt = closure_objective(optimal_order(g, preds), g)
            times["optimal"].append(time.perf_counter() - t0)
            ratios["planner"].append(closure_objective(planner_order(g, preds), g) / opt)
            for r in RULES:
                t0 = time.perf_counter()
                val = closure_objective(closure_first(g, preds, r), g)
                times[r].append(time.perf_counter() - t0)
                ratios[r].append(val / opt)
        res[n] = {r: {"mean_ratio": mean(v), "max_ratio": max(v), "optimal_frac": mean(x < 1 + 1e-9 for x in v)}
                  for r, v in ratios.items()}
        res[n]["ms"] = {r: 1000 * mean(v) for r, v in times.items()}
    scen = {}
    for name, g in SCENARIOS.items():
        preds = build_precedence(g).preds
        opt = closure_objective(optimal_order(g, preds), g)
        scen[name] = {"optimal": opt, "planner": closure_objective(planner_order(g, preds), g),
                      **{r: closure_objective(closure_first(g, preds, r), g) for r in RULES}}
    return {"synthetic": res, "scenarios": scen}


def synthetic_tasks(k: int, n: int, m: int, seed: int, mid_commits: int = 1):
    return [random_task(n, m, random.Random(seed * 997 + n * 10_007 + m * 101 + i), mid_commits=mid_commits)
            for i in range(k)]


# --- E4: cost-matched comparison, hybrids, sensitivity -----------------------------------------

PERIODS = (1, 2, 3, 4, 6, 8, 12)
HYBRIDS = ["closurefirst+checks2", "closurefirst+prog4", "closurefirst+prog4+checks2", "closurefirst+prog2+checks2"]
PARETO_VARIANTS = (["end", "after_change"] + [f"periodic+k{k}" for k in PERIODS]
                   + ["closure_detect", "closurefirst", "closurefirst+checks3", "closurefirst+prog2"] + HYBRIDS)


def frontier(res: dict[str, dict]) -> dict:
    """Pareto frontier of (verify calls, success) and, for every non-periodic policy, the success that
    `periodic` reaches at the same number of verify calls (linear interpolation over its period sweep)."""
    pts = {p: (a["verifications"], a["success"]) for p, a in res.items()}
    on = {p: not any(v2 <= v and s2 >= s and (v2, s2) != (v, s) for v2, s2 in pts.values()) for p, (v, s) in pts.items()}
    per = sorted(pts[p] for p in pts if p.startswith("periodic"))
    matched = {}
    for p, (v, s) in pts.items():
        if p.startswith("periodic") or not per or not per[0][0] <= v <= per[-1][0]:
            continue
        for (v0, s0), (v1, s1) in zip(per, per[1:]):
            if v0 <= v <= v1:
                matched[p] = s0 + (s1 - s0) * ((v - v0) / (v1 - v0) if v1 > v0 else 0.0)
                break
    return {"on_frontier": on, "periodic_at_same_calls": matched}


def exp_pareto(T: int, seed: int, cfg: SimConfig) -> dict:
    out = {}
    for label, tasks, reps in (("scenarios", list(SCENARIOS.values()), max(1, T // len(SCENARIOS))),
                               ("synthetic14", synthetic_tasks(T, 14, 4, seed), 1),
                               ("synthetic32", synthetic_tasks(max(20, T // 2), 32, 4, seed), 1)):
        res = run_policies(tasks, PARETO_VARIANTS, cfg, seed, reps=reps)
        out[label] = {"results": res, **frontier(res)}
    return out


def exp_reorder_regime(T: int, seed: int, cfg: SimConfig) -> dict:
    """Where does reordering pay? closurefirst - closure_detect, paired, by length and irreversible actions."""
    out = {}
    for n in (14, 24, 40):
        for k in (0, 1, 2, 3, 4):
            tasks = synthetic_tasks(T, n, 4, seed, mid_commits=k)
            agg, eps = run_policies(tasks, ["closure_detect", "closurefirst"], cfg, seed, return_eps=True)
            a, b = agg["closurefirst"], agg["closure_detect"]
            out[f"{n}/{k}"] = {"actions": n, "irreversible": k, **paired_diff(eps["closurefirst"], eps["closure_detect"]),
                               "success_cf": a["success"], "success_cd": b["success"],
                               "delay_cf": a["detection_delay"], "delay_cd": b["detection_delay"],
                               "recovery_cf": a["recovery"], "recovery_cd": b["recovery"],
                               "cost_cf": a["objective"], "cost_cd": b["objective"]}
    return out


def exp_sensitivity(T: int, seed: int, cfg: SimConfig) -> dict:
    pols = ["periodic", "after_change", "closure_detect", "closurefirst", "closurefirst+prog4+checks2"]
    tasks = synthetic_tasks(T, 14, 4, seed)
    return {f"{pe}/{pm}": run_policies(tasks, pols, SimConfig(**{**cfg.__dict__, "p_err": pe, "p_miss": pm}), seed)
            for pe in (0.03, 0.08, 0.15) for pm in (0.0, 0.1, 0.25)}


def exp_correlated(T: int, seed: int, cfg: SimConfig) -> dict:
    pols = ["periodic", "after_change", "closurefirst", "closurefirst+checks2", "closurefirst+prog4+checks2"]
    tasks = synthetic_tasks(T, 14, 4, seed)
    return {str(rho): run_policies(tasks, pols, SimConfig(**{**cfg.__dict__, "p_miss": 0.2, "miss_corr": rho}), seed)
            for rho in (0.0, 0.5, 0.9)}


def exp_length_hybrid(T: int, seed: int, cfg: SimConfig) -> dict:
    pols = ["periodic", "after_change", "closurefirst"] + HYBRIDS
    k = max(20, T // 2)
    return {str(n): run_policies(synthetic_tasks(k, n, 4, seed), pols, cfg, seed) for n in (8, 16, 32, 64)}


def get_llm_points(tasks, args) -> dict:
    from ..planner import make_client, model_id_for
    from .llm_timing import llm_verify_points
    client = make_client(args.api_provider, base_url=args.base_url)
    model_id = model_id_for(args.api_provider, args.llm_model)
    cache = os.path.join(args.out, "llm_cache")
    pts = {}
    for i, g in enumerate(tasks):
        order = build_schedule(g, "llm").order
        pts[i] = llm_verify_points(client, model_id, g, order, cache)
    return pts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="sim_results")
    ap.add_argument("--trials", type=int, default=400, help="tasks (synthetic) / episodes per scenario")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--quick", action="store_true", help="small run for smoke testing")
    ap.add_argument("--llm-model", default=None, help="enables the LLM verification-timing baseline")
    ap.add_argument("--api-provider", default="openai", help="openai (vLLM endpoint) or bedrock|anthropic|vertex")
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible endpoint (default $OPENAI_BASE_URL)")
    ap.add_argument("--p-err", type=float, default=0.08)
    ap.add_argument("--p-miss", type=float, default=0.1)
    ap.add_argument("--p-replan", type=float, default=0.05)
    ap.add_argument("--experiments", nargs="+", default=["e1", "e2", "e3", "e4"], choices=["e1", "e2", "e3", "e4"])
    args = ap.parse_args()
    T = 40 if args.quick else args.trials
    cfg = SimConfig(p_err=args.p_err, p_miss=args.p_miss, p_replan=args.p_replan)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "results.json")
    config = cfg.__dict__ | {"trials": T, "seed": args.seed, "llm_model": args.llm_model}
    R: dict = {"config": config}
    if set(args.experiments) != {"e1", "e2", "e3", "e4"} and os.path.exists(path):
        R = json.load(open(path))  # merge into the previous run
        old = {k: v for k, v in R["config"].items() if k in config and k != "llm_model"}
        if any(config[k] != v for k, v in old.items()):
            raise SystemExit(f"--experiments subset would merge into results with a different config: {old}")
    t_start = time.time()
    if "e1" in args.experiments:
        print("E1 closure optimality ...", flush=True)
        R["optimality"] = exp_optimality(max(20, T // 4), args.seed)
    if "e2" in args.experiments:
        run_e2(R, T, cfg, args)
    if "e3" in args.experiments:
        run_e3(R, T, cfg, args)
    if "e4" in args.experiments:
        print("E4 cost-matched comparison, hybrids, sensitivity ...", flush=True)
        R["pareto"] = exp_pareto(T, args.seed, cfg)
        R["reorder_regime"] = exp_reorder_regime(T, args.seed, cfg)
        R["length_hybrid"] = exp_length_hybrid(T, args.seed, cfg)
        R["sensitivity"] = exp_sensitivity(T, args.seed, cfg)
        R["correlated"] = exp_correlated(T, args.seed, cfg)
    R["seconds"] = round(time.time() - t_start, 1)

    json.dump(R, open(path, "w"), indent=1)
    report = render_report(R)
    open(os.path.join(args.out, "report.md"), "w").write(report)
    if "pareto" in R:
        plot_pareto(R["pareto"], os.path.join(args.out, "pareto.png"))
    print(report)
    print(f"\nWrote {args.out}/results.json and report.md ({R['seconds']}s)")


def run_e2(R: dict, T: int, cfg: SimConfig, args):
    print("E2 policy comparison ...", flush=True)
    policies = list(BASE_POLICIES)
    scen_tasks = list(SCENARIOS.values())
    syn_tasks = synthetic_tasks(T, 14, 4, args.seed)
    scen_points = syn_points = None
    if args.llm_model:
        policies.insert(5, "llm")
        scen_points = get_llm_points(scen_tasks, args)
        syn_points = get_llm_points(syn_tasks[:min(T, 100)], args)
    reps = max(1, T // len(scen_tasks))
    R["main_scenarios"] = run_policies(scen_tasks, policies, cfg, args.seed, llm_points=scen_points, reps=reps)
    R["per_scenario"] = {name: run_policies([g], ["end", "after_change", "closure_detect", "closurefirst"], cfg,
                                            args.seed, reps=reps) for name, g in SCENARIOS.items()}
    if args.llm_model:
        syn_main = run_policies(syn_tasks[:len(syn_points)], policies, cfg, args.seed, llm_points=syn_points)
    else:
        syn_main = run_policies(syn_tasks, policies, cfg, args.seed)
    R["main_synthetic"] = syn_main


def run_e3(R: dict, T: int, cfg: SimConfig, args):
    syn_tasks = synthetic_tasks(T, 14, 4, args.seed)
    print("E3 ablations ...", flush=True)
    abl = ["end", "after_change", "closure_detect", "closurefirst"]
    R["reopen"] = {str(pr): run_policies(syn_tasks, ["closurefirst", "closurefirst+noreopen"],
                                         SimConfig(**{**cfg.__dict__, "p_replan": pr}), args.seed)
                   for pr in (0.0, 0.05, 0.15, 0.3)}
    R["noise_miss"] = {str(x): run_policies(syn_tasks, abl, cfg, args.seed, noise=(x, 0.0)) for x in (0.0, 0.1, 0.2, 0.3, 0.4)}
    R["noise_spurious"] = {str(x): run_policies(syn_tasks, abl, cfg, args.seed, noise=(0.0, x)) for x in (0.0, 0.1, 0.2, 0.3, 0.4)}
    k = max(20, T // 2)
    R["length"] = {str(n): run_policies(synthetic_tasks(k, n, 4, args.seed), ["periodic"] + abl, cfg, args.seed)
                   for n in (8, 16, 32, 64)}
    R["constraints"] = {str(m): run_policies(synthetic_tasks(k, 24, m, args.seed), ["periodic"] + abl, cfg, args.seed)
                        for m in (2, 4, 8, 12)}
    R["irreversible"] = {str(k_): run_policies(synthetic_tasks(k, 24, 4, args.seed, mid_commits=k_), ["periodic"] + abl,
                                               cfg, args.seed) for k_ in (0, 1, 2, 3)}
    R["rules_sim"] = {r: run_policies(syn_tasks, ["closurefirst"], cfg, args.seed, rule=r)["closurefirst"] for r in RULES}


# --- report ----------------------------------------------------------------------------------------

def _pct(x):
    return f"{100 * x:.1f}%"


def policy_table(res: dict) -> str:
    lines = ["| policy | success | constraint sat. | verify calls | stale verif. | detect delay | detected | recovery actions | total actions | closure cost |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for p, a in res.items():
        lines.append(f"| {p} | {_pct(a['success'])} ±{100 * a['success_ci']:.1f} | {_pct(a['csr'])} | {a['verifications']:.2f} | "
                     f"{_pct(a['stale_rate'])} | {a['detection_delay']:.2f} | {_pct(a['detected_frac'])} | {a['recovery']:.2f} | "
                     f"{a['actions']:.1f} | {a['objective']:.1f} |")
    return "\n".join(lines)


def sweep_table(sweep: dict, label: str, metrics=("success", "detection_delay", "recovery", "verifications")) -> str:
    policies = list(next(iter(sweep.values())).keys())
    head = f"| {label} | " + " | ".join(f"{p} {m}" for m in metrics for p in policies) + " |"
    lines = [head, "|" + "---|" * (1 + len(policies) * len(metrics))]
    for x, res in sweep.items():
        cells = []
        for m in metrics:
            for p in policies:
                v = res[p][m]
                cells.append(_pct(v) if m in ("success", "csr", "stale_rate") else f"{v:.2f}")
        lines.append(f"| {x} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def render_report(R: dict) -> str:
    c = R["config"]
    out = ["# Constraint Closure Planning: experiment report", "",
           f"Simulation: p_err={c['p_err']} (chance an action breaks a constraint it can change), p_miss={c['p_miss']} "
           f"(verifier false negative), p_replan={c['p_replan']} (unplanned action inserted), period={c['period']}, "
           f"trials={c['trials']}, seed={c['seed']}.", ""]
    out += ["## E1. Closure optimality (objective / exact optimum, synthetic, 4 constraints)", "",
            "| actions | planner | gain | gain_bonus | ratio | ratio_ls | % optimal (ratio_ls) | worst (ratio_ls) | ms ratio_ls | ms optimal |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in R["optimality"]["synthetic"].items():
        out.append(f"| {n} | {r['planner']['mean_ratio']:.3f} | {r['gain']['mean_ratio']:.3f} | {r['gain_bonus']['mean_ratio']:.3f} | "
                   f"{r['ratio']['mean_ratio']:.3f} | {r['ratio_ls']['mean_ratio']:.3f} | {_pct(r['ratio_ls']['optimal_frac'])} | "
                   f"{r['ratio_ls']['max_ratio']:.3f} | {r['ms']['ratio_ls']:.2f} | {r['ms']['optimal']:.1f} |")
    out += ["", "Scenarios (sum w_c K_c):", "", "| scenario | planner | gain | gain_bonus | ratio | ratio_ls | optimal |", "|---|---|---|---|---|---|---|"]
    for name, s in R["optimality"]["scenarios"].items():
        out.append(f"| {name} | {s['planner']:g} | {s['gain']:g} | {s['gain_bonus']:g} | {s['ratio']:g} | {s['ratio_ls']:g} | {s['optimal']:g} |")
    out += ["", "## E2. Policy comparison", "", "### Hand-labeled scenarios (8 tasks)", "", policy_table(R["main_scenarios"]),
            "", "### Synthetic (14 actions, 4 constraints, 1 intermediate irreversible action)", "", policy_table(R["main_synthetic"]),
            "", "### Per scenario (success / verify calls / detection delay)", "",
            "| scenario | end | after_change | closure_detect | closurefirst |", "|---|---|---|---|---|"]
    for name, res in R["per_scenario"].items():
        out.append(f"| {name} | " + " | ".join(f"{_pct(a['success'])} / {a['verifications']:.1f} / {a['detection_delay']:.2f}"
                                                for a in res.values()) + " |")
    out += ["", "## E3. Ablations", "", "### Dynamic reopening (closurefirst, by replanning rate)", "",
            "| p_replan | success (reopen) | success (no reopen) | stale verif. (reopen) | stale verif. (no reopen) | final violations (reopen) | final violations (no reopen) |",
            "|---|---|---|---|---|---|---|"]
    for pr, res in R["reopen"].items():
        a, b = res["closurefirst"], res["closurefirst+noreopen"]
        out.append(f"| {pr} | {_pct(a['success'])} | {_pct(b['success'])} | {_pct(a['stale_rate'])} | {_pct(b['stale_rate'])} | "
                   f"{a['final_violations']:.3f} | {b['final_violations']:.3f} |")
    out += ["", "### Dependency-graph errors: missed D edges", "", sweep_table(R["noise_miss"], "miss rate", ("success", "verifications")),
            "", "### Dependency-graph errors: spurious D edges", "", sweep_table(R["noise_spurious"], "spurious rate", ("success", "verifications", "detection_delay")),
            "", "### Task length (4 constraints)", "", sweep_table(R["length"], "actions"),
            "", "### Number of constraints (24 actions)", "", sweep_table(R["constraints"], "constraints"),
            "", "### Intermediate irreversible actions (24 actions, 4 constraints)", "",
            sweep_table(R["irreversible"], "irreversible", ("success", "final_violations", "verifications")),
            "", "### ClosureFirst scoring rule (synthetic, simulated)", "",
            "| rule | success | detect delay | recovery | closure cost |", "|---|---|---|---|---|"]
    for r, a in R["rules_sim"].items():
        out.append(f"| {r} | {_pct(a['success'])} | {a['detection_delay']:.2f} | {a['recovery']:.2f} | {a['objective']:.1f} |")
    if "pareto" in R:
        out += render_e4(R)
    return "\n".join(out) + "\n"


def _delta(x, ref) -> str:
    return f"{100 * (x - ref):+.1f}" if ref is not None else "-"


def render_e4(R: dict) -> list[str]:
    out = ["", "## E4. Cost-matched comparison, hybrids and sensitivity", "",
           "Hybrid variants: `+checksN` checks N times at the closure point; `+progN` adds a progress check every N "
           "writers of a still-open constraint (a pass does not verify it). `periodic+kN` verifies every N actions.", "",
           "### Success vs. verify calls (Pareto)", "", "![pareto](pareto.png)", ""]
    for label, block in R["pareto"].items():
        out += [f"**{label}**", "", "| policy | verify calls | success | on frontier | periodic at same calls | Δ vs periodic |",
                "|---|---|---|---|---|---|"]
        rows = sorted(block["results"].items(), key=lambda kv: kv[1]["verifications"])
        for p, a in rows:
            m = block["periodic_at_same_calls"].get(p)
            out.append(f"| {p} | {a['verifications']:.2f} | {_pct(a['success'])} ±{100 * a['success_ci']:.1f} | "
                       f"{'yes' if block['on_frontier'][p] else ''} | {_pct(m) if m is not None else '-'} | "
                       f"{_delta(a['success'], m)} |")
        out.append("")
    out += ["### Where reordering pays: closurefirst − closure_detect (paired, synthetic, 4 constraints)", "",
            "| actions | irreversible | Δ success (95% CI) | success CF / CD | detect delay CF / CD | recovery CF / CD | closure cost CF / CD |",
            "|---|---|---|---|---|---|---|"]
    for r in R["reorder_regime"].values():
        out.append(f"| {r['actions']} | {r['irreversible']} | {100 * r['diff']:+.1f} ±{100 * r['ci']:.1f} | "
                   f"{_pct(r['success_cf'])} / {_pct(r['success_cd'])} | {r['delay_cf']:.2f} / {r['delay_cd']:.2f} | "
                   f"{r['recovery_cf']:.2f} / {r['recovery_cd']:.2f} | {r['cost_cf']:.1f} / {r['cost_cd']:.1f} |")
    out += ["", "### Long tasks with hybrids (4 constraints)", "",
            sweep_table(R["length_hybrid"], "actions", ("success", "verifications")),
            "", "### Sensitivity to p_err / p_miss (synthetic, 14 actions): success (verify calls)", ""]
    pols = list(next(iter(R["sensitivity"].values())).keys())
    out += ["| p_err / p_miss | " + " | ".join(pols) + " |", "|" + "---|" * (1 + len(pols))]
    for key, res in R["sensitivity"].items():
        out.append(f"| {key} | " + " | ".join(f"{_pct(res[p]['success'])} ({res[p]['verifications']:.1f})" for p in pols) + " |")
    out += ["", "### Correlated verifier misses (p_miss = 0.2; miss_corr = chance a re-check repeats the first outcome)", "",
            sweep_table(R["correlated"], "miss_corr", ("success", "verifications"))]
    return out


FAMILY = {"closure": "#2a78d6", "periodic": "#eb6834", "baseline": "#1baf7a"}


def _family(p: str) -> str:
    if p.startswith("periodic"):
        return "periodic"
    return "closure" if p.startswith("closure") else "baseline"


def plot_pareto(pareto: dict, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, muted, grid, surface = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
    fig, axes = plt.subplots(1, len(pareto), figsize=(5.2 * len(pareto), 4.6), facecolor=surface)
    for ax, (label, block) in zip(axes, pareto.items()):
        res = block["results"]
        ax.set_facecolor(surface)
        per = sorted((a["verifications"], a["success"], p) for p, a in res.items() if _family(p) == "periodic")
        ax.plot([x for x, _, _ in per], [100 * y for _, y, _ in per], color=FAMILY["periodic"], lw=2, zorder=2)
        labels = []
        for p, a in res.items():
            fam = _family(p)
            x, y = a["verifications"], 100 * a["success"]
            ax.scatter([x], [y], s=64 if block["on_frontier"][p] else 40, color=FAMILY[fam], zorder=3,
                       edgecolors=surface, linewidths=2)
            if (fam != "periodic" and (block["on_frontier"][p] or p in ("closurefirst", "closure_detect", "end", "after_change"))
                    or p in ("periodic+k1", "periodic+k3", "periodic+k12")):
                labels.append((y, x, p))
        fig.canvas.draw()
        placed = []  # label anchors in display pixels; stack labels that would collide
        for y, x, p in sorted(labels, reverse=True):
            px, py = ax.transData.transform((x, y))
            dy = 3
            while any(abs(px - qx) < 90 and abs(py + dy * 2 - qy) < 22 for qx, qy in placed):
                dy -= 6
            placed.append((px, py + dy * 2))
            ax.annotate(p.replace("closurefirst", "CF").replace("periodic+", ""), (x, y), xytext=(5, dy),
                        textcoords="offset points", fontsize=7.5, color=muted)
        ax.set_title(label, color=ink, fontsize=11, loc="left")
        ax.set_xlabel("verify calls per task", color=muted, fontsize=9)
        ax.set_ylabel("task success (%)", color=muted, fontsize=9)
        ax.grid(color=grid, lw=0.8)
        ax.tick_params(colors=muted, labelsize=8)
        for sp in ax.spines.values():
            sp.set_visible(False)
    handles = [plt.Line2D([], [], marker="o", ls="-" if f == "periodic" else "", color=c, label=n)
               for f, c, n in (("closure", FAMILY["closure"], "closure policies (CF = closurefirst)"),
                               ("periodic", FAMILY["periodic"], "periodic, k = 1..12"),
                               ("baseline", FAMILY["baseline"], "end / after_change"))]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=9, labelcolor=ink)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150, facecolor=surface)
    plt.close(fig)


if __name__ == "__main__":
    main()
