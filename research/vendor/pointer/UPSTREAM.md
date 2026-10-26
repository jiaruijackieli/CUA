# Vendored: Pointer OSWorld agent

Source: https://github.com/Pointer-so/OSWorld `mm_agents/pointer/`, commit 1c4c9f23374dfcfa5f00a2f0941ba793571799ec
(2026-05-20), Apache-2.0 (LICENSE). Blog: https://www.pointer.ai/blog/sota

Files copied verbatim: prompts.py, types.py, tools.py, utils.py, knowledge.py. Only change:
- tools.py: `from parallel import Parallel` moved from module top into `_get_parallel_client()`, so the module
  imports without the `parallel` package (web_search / web_fetch are not used by the port: no Parallel API key).

Not vendored: the agents (main.py, agent_*.py), llm_client.py, llm_context_manager.py, config.py,
task_logger.py. They are Claude-only; `research/pointer_harness/` re-implements them for an open-model executor.
