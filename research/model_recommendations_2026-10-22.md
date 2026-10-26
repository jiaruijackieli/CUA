# Open models for the OSWorld / Constraint Closure experiment

Research date: October 22, 2026. Recommendations assume self-hosted inference on AWS, screenshots as the main observation, and the existing OSWorld-Verified task setup. Hardware fits below are planning estimates unless identified as a publisher-tested configuration. No new model was deployed or benchmarked for this review.

**Recommended starting set**

Use `Qwen/Qwen3.5-9B` as the smaller general model, `tencent/UI-Mate-9B` as a GUI specialist at the same size, and `Qwen/Qwen3.8-27B` as the stronger general model. Test `openai/gpt-oss-20b` separately as a text-only dependency-graph generator. This is my recommendation for the research question, rather than a ranking of every available agent by its published score.

The small pair tests whether ClosureFirst helps both general and GUI-trained models. The larger general model tests whether the effect survives stronger underlying capabilities. Comparing policy effects within each model is essential; the difference between two complete agent systems cannot isolate a scheduling effect.

**GPT-OSS: useful, with a specific role**

Both GPT-OSS sizes accept text and do not accept images. They support reasoning and tool use under Apache 2.0. Therefore, neither can directly replace the screenshot-reading model in this experiment. A system combining GPT-OSS with a visual observer or an accessibility tree is possible, but changes the observation pipeline. [Official 20B documentation](https://developers.openai.com/api/docs/models/gpt-oss-20b), [official 120B documentation](https://developers.openai.com/api/docs/models/gpt-oss-120b).

The best initial role is stage-2 graph generation: given task text, constraints, and actions, generate prerequisite and action-to-constraint edges. That stage is already text-only in [planner.py](constraint_closure/planner.py). Stage 1 currently receives a screenshot, so putting GPT-OSS there requires a deliberate change in inputs. The existing `graph_model` option uses one model for both planning stages; it is not currently an independent text-only stage-2 endpoint switch.

Start with GPT-OSS-20B, then use 120B only if a graph-quality comparison justifies it. OpenAI's serving guide gives approximately 16 GB VRAM for 20B and at least 60 GB for 120B using the released MXFP4 weights; long context and concurrent requests add runtime demands. The guide is archived, so its old installation commands should not be copied as a current deployment recipe. [OpenAI serving guide](https://developers.openai.com/cookbook/articles/gpt-oss/run-vllm).

Validate the inference implementation before attributing graph or tool failures to the model. GPT-OSS uses Harmony formatting and has specific requirements for retaining reasoning through tool turns. [Official implementation verification guide](https://developers.openai.com/cookbook/articles/gpt-oss/verifying-implementations).

**The main model candidates**

| Candidate | Evidence and role | My priority |
|---|---|---|
| Qwen3.5-9B | Native vision; its model card reports 41.8 on OSWorld-Verified. General-model baseline for repeated experiments. | First |
| UI-Mate-9B | GUI-trained Qwen3.5-9B derivative; Apache 2.0; reports 66.2 average score on OSWorld-Verified. Use instruction-only mode. | First |
| Qwen3.8-27B | Native vision and controllable thinking; Apache 2.0; reports 84.3 on OSWorld-Verified. Stronger general-model test. | Second stage |
| GPT-OSS-20B | Text-only reasoning model. Evaluate graph quality while holding visual execution fixed. | Separate graph experiment |
| GLM-4.6V-Flash | Small vision model with native visual function calling; MIT. Useful additional model-family test. | Optional extension |
| GUI-Owl-1.5-8B-Instruct | GUI specialist with external-tool support; MIT; reports 52.3 on OSWorld-Verified. An OSWorld runner is already in this checkout. | Practical specialist fallback |

Evidence: [Qwen3.5-9B card](https://huggingface.co/Qwen/Qwen3.5-9B), [UI-Mate-9B card](https://huggingface.co/tencent/UI-Mate-9B), [Qwen3.8-27B card](https://huggingface.co/Qwen/Qwen3.8-27B), [GLM-4.6V-Flash card](https://huggingface.co/zai-org/GLM-4.6V-Flash), [GUI-Owl card](https://huggingface.co/mPLUG/GUI-Owl-1.5-8B-Instruct). These are publisher-reported results, not measurements on our task subset or matched harness.

UI-Mate's demonstration-guided checkpoint is a different condition. Do not give it successful demonstrations of evaluation tasks when comparing it with instruction-only policies. The standard 9B and 27B models can run from instruction and screenshots alone. [UI-Mate reference code and evaluation modes](https://github.com/Tencent/UI-Mate).

**Other models considered**

- **EvoCUA-8B/32B:** useful compatibility baselines because the AWS bootstrap already targets them. Their publisher reports 46.1/56.7 OSWorld scores. Existing deployment work reduces setup effort, but does not make them the strongest current research choices. [EvoCUA model card](https://huggingface.co/meituan/EvoCUA-32B-20260105).
- **Holo4-35B-A3B:** promising optional specialist with Apache 2.0 weights. Its publisher reports 80.8 on OSWorld. The A3B name describes active computation; all 35B parameters still affect weight storage. [Model card](https://huggingface.co/Hcompany/Holo4-35B-A3B), [publisher evaluation](https://hcompany.ai/newsroom/holo4).
- **Holo4-27B:** strong downloadable research option, but its weights use CC BY-NC 4.0, unlike the Apache-licensed 35B sibling. Exclude it if unrestricted open models are a requirement. [License and model card](https://huggingface.co/Hcompany/Holo4-27B).
- **Holo3.1-9B:** Apache-licensed Qwen3.5-based specialist with native function calling. Worth a later check, but adding several similar specialists initially spreads the evaluation budget thinly. [Model card](https://huggingface.co/Hcompany/Holo-3.1-9B).
- **Gemma 4:** a useful additional model family with native image input and function calling. The 12B model is a plausible small-GPU extension; 31B is a larger comparison. I did not find an OSWorld result in the reviewed official card, so I would smoke-test it before funding full policy runs. [Official Gemma 4 card](https://huggingface.co/google/gemma-4-31B-it).
- **Nemotron 3 Nano Omni:** a multimodal, non-Qwen architecture option. Its official card lists 62 GB BF16 weights and 33 GB FP8, with a single L40S 48 GB minimum for FP8. It is useful for architectural breadth but adds a quantization/runtime condition to the initial comparison. [Official model card](https://huggingface.co/nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16).
- **UI-TARS-1.5 and Qwen3-VL:** retain for historical reproducibility or existing adapters. My earlier recommendation overemphasized the existing scripts; current candidates above deserve priority for a new experiment.

**AWS hardware plan**

| Workload | Starting instance | Basis |
|---|---|---|
| One 8–12B visual model, one checkpoint at a time | `g6e.2xlarge` | One 48 GB L40S; start with low concurrency and measure image-prefill memory. |
| Qwen3.8-27B at BF16 | `g7e.2xlarge` | One 96 GB Blackwell GPU; avoids splitting a roughly 54 GB language-model weight set across GPUs. |
| Alternative for 27B BF16 or GPT-OSS-120B MXFP4 | `p5.4xlarge` | One 80 GB H100; available memory for workload state still needs checking. |
| Existing multi-GPU fallback | `g6e.12xlarge` | Four 48 GB GPUs; use if availability or measured throughput warrants it. |

AWS specifications: [G6e](https://aws.amazon.com/ec2/instance-types/g6e/), [G7e](https://aws.amazon.com/ec2/instance-types/g7e/), [P5](https://aws.amazon.com/ec2/instance-types/p5/). Region capacity, quota, and current account-specific pricing were not checked. No instance was started.

For a controlled first comparison, use the same checkpoint precision across policy variants, preferably BF16 for the small visual models. Quantized larger models are a valid separate condition, but do not assume they preserve fine text reading, pointing, verification, and tool reliability without measurement. Keep the OSWorld desktop machines separate from model-serving memory estimates.

The current [bootstrap](../infra/host_bootstrap.sh) pins vLLM 0.11.0 and Transformers 4.57.3 for EvoCUA. It is not a shared current environment for all these releases. Use an isolated serving environment for each model family, validate image requests and tool parsing, then pin the working versions. The reviewed Qwen3.8 vLLM recipe explicitly says its validated coverage is text serving; a running text endpoint alone does not validate screenshot inference. [Current Qwen3.8 serving recipe](https://recipes.vllm.ai/Qwen/Qwen3.8-27B).

Avoid treating hosted dollars per task from model announcements as AWS self-hosting prices. Measure GPU instance-hours plus the desktop VM fleet, storage, retries, and warm-up. The experiment's useful cost measure is total cost per successfully completed task, alongside latency and score.

**Proposed experiment order**

1. **Check the adapter.** On a small disjoint set, verify screenshot input, coordinates, tool output parsing, ledger calls, and actual commit gating. The existing Qwen3-VL and GUI-Owl runners are starting points; ClosureFirst currently subclasses the Claude agent and is not implemented as a model-independent wrapper.
2. **Measure graphs offline.** Compare Qwen3.5-9B and GPT-OSS-20B on fresh labeled tasks. Measure missing/spurious edges, complete-writer coverage, premature closure, invalid JSON, latency, and tokens. Existing ClosureBench has only eight scenarios, and prompts were developed against them; this is not sufficient held-out evidence.
3. **Run the small visual pair.** Evaluate Qwen3.5-9B and UI-Mate-9B under end-check, after-change, closure detection without reordering, and ClosureFirst. Reuse task IDs, initial states, model settings, action permissions, and precomputed plans/graphs where the comparison requires them.
4. **Add the stronger general model.** Run Qwen3.8-27B after the adapters work and the primary outcome is fixed. Add GLM or Gemma if a claim about generalization across model families is important.
5. **Expand the task set and repeat.** The current 30-task pilot is diagnostic; it did not establish a success improvement. Use a broader frozen evaluation set and repeated trials. Choose the primary contrast before examining results, report task-paired uncertainty, and handle multiple comparisons explicitly.

Include a plan-only control if claiming a gain over the raw agent: the current `none` policy bypasses the planning/ledger machinery. Otherwise, a comparison with `none` combines planning, prompting, verification, and scheduling changes. To isolate reordering, compare ClosureFirst against closure detection with the same graph. To isolate graph generation, change only the graph model while fixing visual execution.

Report strict completion and average partial score separately. Count all model calls and generated tokens, including planning, graph review, reasoning, ledger-only turns, and retries. Audit whether verification evidence matches the actual artifact. Compare success at matched total inference cost as well as matched verification-call counts; calls have unequal costs.

**Decision**

For the next funded round, I would run Qwen3.5-9B and UI-Mate-9B sequentially on one 48 GB GPU, evaluate GPT-OSS-20B on graph generation, and reserve a single 80–96 GB GPU for Qwen3.8-27B once the common policy integration is validated. That produces a focused test of model capability, GUI specialization, and graph quality without launching a broad model sweep.
