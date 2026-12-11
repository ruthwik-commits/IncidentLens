# Evaluation protocol and interpretation

Run `python -m incidentlens.evaluate` from the repository root. The CLI records case IDs, gold and predicted labels, policy support, action correctness, tool counts, model calls, token counts, latency and errors. Labels are used for evaluation and simulated recovery only; planner and analyst contexts receive alert, service and tool output, not gold labels. The rule catalog contains known signatures shared with fixture generation. This is a closed-set regression suite, not an independent test set.

| Metric | Definition |
|---|---|
| Root-cause accuracy | Exact cause match / all cases, including failures |
| Supported correct rate | Correct diagnosis with policy-validated citations / all cases |
| Correct action proposal rate | Correct proposed action / all multi-stage cases; not measured for other strategies |
| Incorrect action proposals | Number of proposed actions different from gold action |
| Mean tool calls and latency | Successful runs only, including local Python execution overhead |
| Tokens | Counts reported by Ollama; zero for deterministic demo |

The default run evaluates 40 incidents x 3 strategies = 120 investigations. The 40 fixture variations are not 40 independent real incidents. The single and adaptive multi-role strategies are both expected to achieve 100% on this simple deterministic taxonomy. Adaptive collection does not necessarily reduce calls because it also retrieves runbooks. The raw-log baseline misses one quarter of cases due to missing logs and cannot pass the two-signal policy. This is a sanity check, not evidence that multi-agent architectures outperform single agents.

Security regression tests separately cover forged IDs, wrong scope, conflicting evidence, invalid tools, malicious model fields, unauthorized approval, rejection and idempotency. These are targeted tests, not comprehensive red teaming.

## Live model experiment

Use `--mode ollama --engine langgraph --limit 4` first. The model can fail to follow the schema or select poor tools, and the system must fail closed or abstain. Save full 40-case results separately with `--out results/live_full`. Do not overwrite the demo results. Record model name/tag, machine specifications and run date manually. Re-run with multiple seeds or repetitions before drawing conclusions. For a credible portfolio benchmark, build a disjoint holdout with new paraphrased signals, compound incidents and unknown causes; the current exact-match policy intentionally abstains on unknown signatures.
