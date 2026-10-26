# Pinned UI-Mate reference agent

`agents/ui_mate_agent.py` and `agents/demo_workflow.py` are from
[Tencent/UI-Mate](https://github.com/Tencent/UI-Mate/tree/1cb9e1e44ce856e23b593992b02efbd489943fcb),
commit `1cb9e1e44ce856e23b593992b02efbd489943fcb`.
Their upstream license is preserved in `UI-Mate-LICENSE`.

The baseline experiment uses the same instruction-only GUI prompt, image processing,
history and parser for all three checkpoints. No demonstrations are provided.
The local wrapper in `scripts/osworld_baseline.py` appends a common XML output syntax
example (no task demonstrations), uses common sampling settings, and
raises endpoint errors so they remain distinct from model failures.
These are matched-harness results, not reproductions of publisher leaderboard scores.
