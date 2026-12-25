# Agent Eval Kit

[![Checks](https://github.com/sammi1223/agent-eval-kit/actions/workflows/checks.yml/badge.svg)](https://github.com/sammi1223/agent-eval-kit/actions/workflows/checks.yml)

**Can an agent get the right answer for the wrong reason?** This Python evaluation harness checks a support agent’s final decision against the tool calls it made. It flags unsupported status claims, queries for unrelated orders, premature escalations, and excessive calls.

[Scoring rules](evaluate.py) · [Reference policies](agents.py) · [Scenarios](cases.json) · [Counterexample](example.jsonl) · [Tests](test_evaluate.py)

## Run it

Use Python 3.10 or newer. No packages, API keys or network calls are needed after cloning.

```sh
git clone https://github.com/sammi1223/agent-eval-kit.git
cd agent-eval-kit
python3 -m unittest -v
python3 evaluate.py --strict
python3 evaluate.py --traces example.jsonl
```

The last command replays a deliberately flawed trace. Order A14 has the right status, but there is no supporting lookup. Exact-answer scoring misses the error.

| Policy or trace | Exact answers | Passed all checks | Tool calls |
| --- | ---: | ---: | ---: |
| First ID, one lookup | 6/8 | 5/8 | 7 |
| Clarify ambiguity, retry one timeout | 8/8 | 8/8 | 8 |
| Example with a missing lookup | 8/8 | 7/8 | 7 |

The second policy improves three cases. It retries a temporary failure, exhausts the available attempts before escalation, and asks for clarification when two orders appear. It uses one additional call overall. These are deterministic policies on eight synthetic cases. No language model was benchmarked.

## Evaluate another agent

Give your agent each case’s prompt and a single order lookup tool. To use the bundled simulator, implement a callable with the signature `policy(prompt, lookup) -> str` and pass it to `collect` in [evaluate.py](evaluate.py). Keep expected labels out of model input.

Alternatively, submit one JSON object per line using all eight case IDs. Record calls in order. A valid row looks like this.

```json
{"id":"in-transit","calls":[{"order":"A14","result":"shipped"}],"answer":"shipped"}
```

- **Answers** can be packing, shipped, delivered, cancelled, clarify, or escalate.
- **Observations** come from the simulated order lookup. The scorer replays each call against the fixture and compares the recorded result. It never executes imported calls.
- **Reports** include case-level reasons, paired gains and regressions. Use `python3 evaluate.py --traces example.jsonl --json` to inspect them.
- **CI** can use `--strict` to exit 1 for a failed candidate. Invalid input, including missing or duplicate IDs, returns 2.

## Limits

The simulation tests observable behavior. A supplied trace cannot prove an agent produced it. Use trusted capture for real evaluations, separate development and hidden cases, and repeat stochastic runs before drawing conclusions. Redact real customer data and credentials before exporting traces.

AI-assisted engineering sample. All orders and tool responses are fictional.
