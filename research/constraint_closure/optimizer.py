"""Constraint closure optimization: order actions so constraints stop changing as early as possible.

    min_P  sum_c w_c * K_c(P)    subject to the prerequisite graph

Orderings:
  planner      the planner's order, minimally repaired to respect prerequisites (closure detection only)
  closurefirst ClosureFirst greedy with a scoring rule:
                 gain        Gain(a) = sum_{c: D(a,c)=1, open} w_c / R_c           (R_c = remaining writers of c)
                 gain_bonus  Gain(a) + w_c for every c that a closes (R_c = 1)    (the proposal's rule)
                 ratio       Sidney-style batching: repeatedly run the cheapest action set that closes
                             constraints, ranked by closed weight / actions needed (prerequisites included)
                 ratio_ls    ratio, then insertion local search on the objective
  optimal      exact dynamic program over prerequisite-closed action sets (small graphs only)

Actions that are neither writers nor prerequisites of writers never delay a closure, so every
ordering runs them last, in planner order.
"""
from __future__ import annotations

from typing import Optional

from .graph import TaskGraph, ancestors, closure_objective, is_valid_order, stable_topo

RULES = ("gain", "gain_bonus", "ratio", "ratio_ls")
DEFAULT_RULE = "ratio_ls"
OPTIMAL_MAX_STATES = 2_000_000


class TooLarge(Exception):
    pass


def planner_order(graph: TaskGraph, preds: dict[str, set[str]]) -> list[str]:
    order = stable_topo(graph.action_ids(), preds)
    if order is None:
        raise ValueError("prerequisite cycle")
    return order


def _relevant(graph: TaskGraph, preds: dict[str, set[str]]) -> set[str]:
    """Writers of some constraint and all their prerequisites."""
    rel: set[str] = set()
    for ws in graph.writers().values():
        for w in ws:
            if w not in rel:
                rel.add(w)
                rel |= ancestors(w, preds)
    return rel


def _finish(order: list[str], graph: TaskGraph, preds: dict[str, set[str]]) -> list[str]:
    done = set(order)
    rest = [a for a in graph.action_ids() if a not in done]
    tail = stable_topo(rest, {a: preds[a] & set(rest) for a in rest})
    return order + tail


# --- ClosureFirst: greedy scoring rules ---------------------------------------------------------

def _gain_order(graph: TaskGraph, preds: dict[str, set[str]], subset: list[str], bonus: bool) -> list[str]:
    """Greedy over the ready set of `subset` (assumed prerequisite-closed w.r.t. what is not done)."""
    by_id = graph.by_id()
    w = graph.weights()
    idx = {a: i for i, a in enumerate(graph.action_ids())}
    anc = {a: ancestors(a, preds) for a in subset}
    todo = set(subset)
    remaining = {c: 0 for c in w}
    for a in subset:
        for c in by_id[a].affects:
            if c in remaining:
                remaining[c] += 1
    order: list[str] = []
    while todo:
        ready = [a for a in todo if not (preds[a] & todo)]
        # Prerequisites of unfinished writers, for tie-breaking zero-gain choices
        enabling: dict[str, float] = {}
        for c, r in remaining.items():
            if r:
                for wr in (x for x in todo if c in by_id[x].affects):
                    for p in anc[wr] & todo:
                        enabling[p] = enabling.get(p, 0.0) + w[c] / r

        def score(a: str):
            g = 0.0
            for c in by_id[a].affects:
                r = remaining.get(c, 0)
                if r:
                    g += w[c] / r
                    if bonus and r == 1:
                        g += w[c]
            return (g, enabling.get(a, 0.0), -idx[a])

        nxt = max(ready, key=score)
        order.append(nxt)
        todo.discard(nxt)
        for c in by_id[nxt].affects:
            if remaining.get(c):
                remaining[c] -= 1
    return order


def _ratio_order(graph: TaskGraph, preds: dict[str, set[str]], subset: list[str]) -> list[str]:
    by_id = graph.by_id()
    w = graph.weights()
    idx = {a: i for i, a in enumerate(graph.action_ids())}
    anc = {a: ancestors(a, preds) for a in subset}
    todo = set(subset)
    order: list[str] = []
    while todo:
        pending = {c: {a for a in todo if c in by_id[a].affects} for c in w}
        open_c = [c for c, ws in pending.items() if ws]
        if not open_c:
            break
        best = None
        for c in open_c:
            batch = set(pending[c])
            for a in pending[c]:
                batch |= anc[a] & todo
            value = sum(w[c2] for c2 in open_c if pending[c2] <= batch)
            key = (value / len(batch), -len(batch), -min(idx[a] for a in batch))
            if best is None or key > best[0]:
                best = (key, batch)
        batch = best[1]
        sub = sorted(batch, key=idx.get)
        if batch == todo and len(batch) > 1:
            inner = _gain_order(graph, preds, sub, bonus=True)  # cannot split further
        elif len(batch) > 1:
            inner = _ratio_order(graph, preds, sub)  # order inside the batch so sub-constraints close early
        else:
            inner = sub
        order += inner
        todo -= batch
    if todo:
        rest = sorted(todo, key=idx.get)
        order += stable_topo(rest, {a: preds[a] & todo for a in rest})
    return order


def local_search(order: list[str], graph: TaskGraph, preds: dict[str, set[str]], max_passes: int = 20) -> list[str]:
    """First-improvement insertion moves that keep prerequisites satisfied."""
    order = list(order)
    best = closure_objective(order, graph)
    n = len(order)
    succs: dict[str, set[str]] = {a: set() for a in order}
    for a in order:
        for p in preds[a]:
            succs[p].add(a)
    for _ in range(max_passes):
        improved = False
        for a in list(order):
            i = order.index(a)
            # Furthest legal positions: left until a prerequisite, right until a successor
            lo = i
            while lo > 0 and order[lo - 1] not in preds[a]:
                lo -= 1
            hi = i
            while hi < n - 1 and order[hi + 1] not in succs[a]:
                hi += 1
            for j in list(range(lo, i)) + list(range(i + 1, hi + 1)):
                cand = order[:i] + order[i + 1:]
                cand.insert(j, a)
                val = closure_objective(cand, graph)
                if val < best - 1e-9:
                    order, best, improved = cand, val, True
                    break
        if not improved:
            break
    return order


def closure_first(graph: TaskGraph, preds: dict[str, set[str]], rule: str = DEFAULT_RULE) -> list[str]:
    if rule not in RULES:
        raise ValueError(f"unknown rule {rule!r}; choose from {RULES}")
    ids = graph.action_ids()
    rel = _relevant(graph, preds)
    subset = [a for a in ids if a in rel]
    if rule in ("gain", "gain_bonus"):
        order = _gain_order(graph, preds, subset, bonus=rule == "gain_bonus")
    else:
        order = _ratio_order(graph, preds, subset)
    order = _finish(order, graph, preds)
    if rule == "ratio_ls":
        order = local_search(order, graph, preds)
    assert is_valid_order(order, preds), "ClosureFirst produced an illegal order"
    return order


# --- exact solver ------------------------------------------------------------------------------

def optimal_order(graph: TaskGraph, preds: dict[str, set[str]], max_states: int = OPTIMAL_MAX_STATES) -> list[str]:
    """Exact minimum of sum_c w_c K_c by DP over prerequisite-closed sets (order ideals).

    f(S + a) = min f(S) + (|S| + 1) * sum{w_c : a is the last writer of c in S + a}.
    Raises TooLarge if more than `max_states` sets are reachable.
    """
    rel = _relevant(graph, preds)
    ids = [a for a in graph.action_ids() if a in rel]
    n = len(ids)
    bit = {a: i for i, a in enumerate(ids)}
    pmask = [0] * n
    for a in ids:
        for p in preds[a]:
            pmask[bit[a]] |= 1 << bit[p]
    by_id = graph.by_id()
    wmask = {c.id: 0 for c in graph.constraints}
    for a in ids:
        for c in by_id[a].affects:
            if c in wmask:
                wmask[c] |= 1 << bit[a]
    w = graph.weights()
    # Per action: list of (writer mask, weight) of constraints it can close
    closes = [[(wmask[c], w[c]) for c in wmask if wmask[c] >> i & 1] for i in range(n)]

    back: dict[int, tuple[int, int]] = {0: (-1, -1)}
    frontier: dict[int, float] = {0: 0.0}
    for k in range(n):
        nxt: dict[int, float] = {}
        for mask, cost in frontier.items():
            for i in range(n):
                if mask >> i & 1 or pmask[i] & ~mask:
                    continue
                m2 = mask | 1 << i
                add = sum(wt for wm, wt in closes[i] if wm & ~m2 == 0) * (k + 1)
                c2 = cost + add
                if c2 < nxt.get(m2, float("inf")):
                    nxt[m2] = c2
                    back[m2] = (mask, i)
        frontier = nxt
        if len(back) > max_states:
            raise TooLarge(f"optimal solver exceeded {max_states} states ({n} relevant actions)")
    mask = (1 << n) - 1
    rev = []
    while mask:
        prev, i = back[mask]
        rev.append(ids[i])
        mask = prev
    order = _finish(rev[::-1], graph, preds)
    assert is_valid_order(order, preds)
    return order


def order_actions(graph: TaskGraph, preds: dict[str, set[str]], ordering: str, rule: str = DEFAULT_RULE,
                  warnings: Optional[list[str]] = None) -> list[str]:
    if ordering == "planner":
        return planner_order(graph, preds)
    if ordering == "closurefirst":
        return closure_first(graph, preds, rule)
    if ordering == "optimal":
        try:
            return optimal_order(graph, preds)
        except TooLarge as e:
            if warnings is not None:
                warnings.append(f"{e}; using ClosureFirst ({rule})")
            return closure_first(graph, preds, rule)
    raise ValueError(f"unknown ordering {ordering!r}")
