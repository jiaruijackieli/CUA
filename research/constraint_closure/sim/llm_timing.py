"""'LLM Verification Timing' baseline: the LLM reads the plan and decides after which actions to verify what."""
from __future__ import annotations

import hashlib
import json
import os

from ..graph import TaskGraph
from ..planner import _extract_json, _retry, complete

TIMING_SYSTEM_PROMPT = """You supervise a computer-use agent. Given a task, its constraints and the agent's planned actions (in execution order),
decide when the agent should pause to verify constraints by looking at the screen. Verifying costs time, but an undetected
mistake can become expensive to fix and irreversible actions (commit) cannot be undone.

Output ONLY a JSON object mapping an action id to the constraint ids to verify right AFTER that action:
{"verify_after": {"A3": ["C1"], "A7": ["C2", "C3"]}}"""


def timing_request(graph: TaskGraph, order: list[str]) -> str:
    by_id = graph.by_id()
    lines = [f"Task: {graph.task}", "", "Constraints:"]
    lines += [f"  {c.id}: {c.description}" for c in graph.constraints]
    lines += ["", "Planned actions (execution order):"]
    lines += [f"  {a} [{by_id[a].kind}]: {by_id[a].description}" for a in order]
    return "\n".join(lines)


def parse_timing(text: str, graph: TaskGraph) -> dict[str, list[str]]:
    data = _extract_json(text).get("verify_after") or {}
    aids, cids = set(graph.action_ids()), set(graph.constraint_ids())
    return {a: [c for c in v if c in cids] for a, v in data.items() if a in aids and isinstance(v, list)}


def llm_verify_points(client, model_id: str, graph: TaskGraph, order: list[str], cache_dir: str = None,
                      retries: int = 3) -> dict[str, list[str]]:
    request = timing_request(graph, order)
    path = None
    if cache_dir:
        key = hashlib.sha1(f"{model_id}\n{TIMING_SYSTEM_PROMPT}\n{request}".encode()).hexdigest()[:16]
        path = os.path.join(cache_dir, f"timing-{key}.json")
        if os.path.exists(path):
            return json.load(open(path))
    points = _retry(lambda: parse_timing(complete(client, model_id, TIMING_SYSTEM_PROMPT, request, 1024), graph), retries)
    if path:
        os.makedirs(cache_dir, exist_ok=True)
        json.dump(points, open(path, "w"))
    return points
