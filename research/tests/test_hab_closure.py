"""HAB closurefirst planning module: graph adjustments and milestone rendering (no LLM, no browser)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "HealthAdminBench"))
closure = pytest.importorskip("hab_pointer.closure")

from constraint_closure.graph import Action, Constraint, TaskGraph  # noqa: E402
from pointer_harness.closure_planner import schedule_plan  # noqa: E402


def graph():
    return TaskGraph(task="t", constraints=[
        Constraint("C1", "remittance tab opened", 1, "", []),
        Constraint("C2", "note names the patient and codes", 3, "read the note", ["A4"]),
        Constraint("C3", "disposition submitted once", 3, "", []),
    ], actions=[
        Action("A1", "open denial", "read", [], ["C1"]),
        Action("A2", "remittance read", "read", ["A1"], ["C1", "C2"]),
        Action("A3", "type the note", "edit", ["A2"], ["C2"]),
        Action("A4", "submit", "commit", ["A3"], ["C2", "C3"]),
    ])


def test_adjust_graph_ungates_commit_and_drops_review():
    g, info = closure.adjust_graph(graph())
    assert info["commit_edges_removed"] == [("A4", "C2")]
    assert info["review_constraints_dropped"] == ["C1"]
    assert [c.id for c in g.constraints] == ["C2", "C3"]
    assert g.by_id()["A4"].affects == ["C3"]
    assert graph().by_id()["A4"].affects == ["C2", "C3"]  # input untouched


def test_commit_only_writer_keeps_its_edge():
    g0 = graph()
    g0.by_id()["A3"].affects = []
    g0.by_id()["A2"].affects = ["C1"]
    g, info = closure.adjust_graph(g0)
    assert "commit_edges_removed" not in info and "C2" in g.by_id()["A4"].affects


def test_note_checkpoint_before_submit_and_case_file_on_reads():
    g, _ = closure.adjust_graph(graph())
    plan, info = schedule_plan("t", g, checkpoint=closure.HAB_CHECKPOINT_TEXT, read_suffix=closure.CASE_FILE_SUFFIX)
    texts = [m.description for m in plan.milestones]
    submit = next(i for i, t in enumerate(texts) if t.startswith("submit"))
    check = next(i for i, t in enumerate(texts) if "note names the patient" in t)
    assert check < submit
    assert all("Case file:" in t for t in texts if t.startswith(("open denial", "remittance read")))
    assert "Case file:" not in texts[submit]


def test_planner_prompt_uses_benchmark_date():
    from harness.benchmark_clock import BENCHMARK_DATE_LONG
    p = closure.hab_planner_prompt()
    assert BENCHMARK_DATE_LONG in p and "{" not in p.split("Output ONLY")[0]


def test_hab_case_file_suffix_renders_in_the_current_view():
    """11-26: the HAB closurefirst executor sees only the current milestone; what it records under the
    case-file suffix's label is what the current view carries forward."""
    from pointer.types import Milestone, Plan
    from pointer_harness import plan_view as pv
    first = "Referral read. " + closure.CASE_FILE_SUFFIX
    plan = Plan("t", [Milestone(first), Milestone("Form filled."), Milestone("Submitted.")])
    assert pv.case_file(first) == ""  # the suffix's own quote of the label is no case file
    plan.update_milestone(1, first + " Case file: CPT 27447 x1")
    plan.mark_current_completed()
    text = pv.render(plan, "current")
    assert "- from milestone 1: CPT 27447 x1" in text and "Submitted." not in text


def test_hab_agent_plan_view_defaults_by_arm():
    agent_mod = pytest.importorskip("hab_pointer.agent")
    from pointer_harness import plan_view as pv
    pointer = agent_mod.PointerHABAgent(planning="pointer")
    cf = agent_mod.PointerHABAgent(planning="closurefirst")
    assert (pointer.plan_view, cf.plan_view) == ("full", "current")
    assert (pointer.executor.plan_view, cf.executor.plan_view) == ("full", "current")
    assert cf.executor.system == pointer.executor.system + pv.VIEW_NOTE
    assert agent_mod.PointerHABAgent(planning="closurefirst", plan_view="full").executor.system == \
        pointer.executor.system


def test_hab_run_script_passes_the_plan_view():
    import argparse
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "hab_pointer_runner", Path(__file__).resolve().parents[1] / "scripts/hab_pointer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    args = argparse.Namespace(model="Qwen3.8-27B", planning="closurefirst", plan_view="current", base_url="u",
                              gate_effort="high", planner_effort="high", task_timeout_min=180, benchmark_date=True,
                              max_retries=1, url="http://localhost:3002", max_steps=None)
    cmd = mod.command(args, "t.json", Path("/tmp/run"))
    assert 'plan_view="current"' in cmd
