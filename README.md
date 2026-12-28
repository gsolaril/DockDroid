# DockDroid

**A deterministic harness for LLM agents that drive Android apps.**

An agent looks at a phone screen as data, decides one action at a time, and
executes it through a small, typed tool surface. The model is rented; the harness
is ours. This repository is that harness, plus the evaluation rig that keeps it
honest.

> Status: **0.1**. The phone is a Python state machine, so the entire loop runs
> offline: ten tasks, no API key, no containers. The Docker/redroid phone plugs
> in behind the same two methods without the loop noticing.

---

## Why this exists

Most agent demos work and most agent products do not. The gap is almost never
the model: it is the unglamorous middle layer — what the model is allowed to do,
what it is shown, what is verified after each action, and what stops it. In
trading terms, the model is the strategy and this repository is the order
gateway, the risk engine and the blotter. Nobody's Sharpe ratio saves them from
a broken execution stack.

So the rule the whole project is built on:

> **The model never touches the phone. It only emits requests. The harness
> validates them, executes them, and re-reads the phone to find out what
> actually happened.**

Everything else — the tool schema, the budgets, the scorer — is a consequence
of that rule.

---

## How it is put together

```
  model (rented)      writes one JSON action per step, sees only text
        ^
        |  observation (text)          action (validated)
        v
  harness             the loop, the tool schema, the budgets, the transcript
        ^
        |  observe()                   perform(action)
        v
  phone               fake today; redroid container tomorrow
```

The layout mirrors the author's other Python projects: an importable `src/`
package, a `tests/` folder beside it, and `log/` for the file sink.

```
src/
  main.py                 the CLI (`python -m src`)
  models/                 TaskRequest, Step, TaskResult, TaskRecord, BasePhone/BaseBrain
  phone/                  base.py (contract + ToolError), fake.py (state machine)
  harness/                tools.py (schema), render.py (observation), loop.py,
                          scorer.py
  brains/                 scripted.py (oracle), broken.py (injection profiles),
                          qwen.py (self-hosted model), llm.py (hosted model)
  tasks/                  demo.py (the ten tasks), plans.py (reference traces)
  utils/                  base.py (Config), logger.py (loguru sinks),
                          metrics.py (microsecond timings),
                          vault.py (KV secrets)
scripts/                  probe_qwen.py, the manual check against the server
tests/                    phone, brains, metrics and scorer tests (unittest)
log/                      one file per day; gitignored, created at runtime
db/                       telemetry.sqlite; gitignored, created at runtime
```

| Path | Role | Deterministic? |
|---|---|---|
| `src/phone/fake.py` | The phone: state machine + `observe()` / `perform()` | yes |
| `src/harness/loop.py` | The loop, the budgets, the transcript | yes |
| `src/harness/tools.py` | The tool schema and the system prompt | yes |
| `src/harness/scorer.py` | The scorer and the report | yes |
| `src/brains/scripted.py` | `ScriptedBrain`: the oracle | yes |
| `src/brains/broken.py` | `BrokenBrain`: fault injection profiles | yes |
| `src/brains/qwen.py` | `QwenBrain`: the self-hosted model | no |
| `src/brains/llm.py` | `LLMBrain`: the hosted model | no |
| `src/tasks/demo.py` | The eval set: 10 tasks, each with an automatic check | yes |
| `src/tasks/plans.py` | The shortest known trace for each task | yes |

The phone and the brain are swappable. If replacing either one requires editing
`src/harness/loop.py`, the abstraction has leaked and that is a bug.

---

## Quickstart

Requires Python 3.10+ and `loguru` (`pip install -e .`, or `pip install loguru`
to run in place).

```bash
python -m src                        # ten tasks, scripted brain
python -m src -v                     # same, with the DEBUG log and transcripts
python -m src -t apply_job -v
python -m src --brain broken         # the four fault-injection profiles
python -m src --brain broken -m rush
python -m src --brain qwen           # the self-hosted model; needs a server
python -m src --brain llm            # the hosted one; needs ANTHROPIC_API_KEY
python -m unittest discover -s tests -t .   # the rig tests itself
python -m ruff check .                      # the linter; zero findings
```

Logs go to stdout at `INFO` (`DEBUG` with `-v`) and to `log/YYYYMMDD.log` at
`DEBUG`, always.

## Delay profiling

Every operation in the loop is timed in microseconds — `reset`, `observe`,
`render` (prompt assembly), `decide` and `perform` — three ways at once:

- `-v` prints one `[time]` line per operation through the normal log sink.
- `Step.micros` carries the per-step breakdown, so a transcript explains itself.
- `db/telemetry.sqlite` keeps the timeseries: one row per measurement, with
  `ts`, `run_id`, `task_id`, `step`, `operation` and `micros`. No server, no
  dependency, readable with any SQLite client:

```sql
SELECT operation, COUNT(*), AVG(micros) FROM timing GROUP BY operation;
```

`DOCKDROID_PROFILE=0` keeps the log lines and stops the writes, for a run where
writing to the database would distort what it measures. The report closes with
the mean microseconds per operation and the mean wall clock per task, which is
the number to quote when someone asks whether the harness or the model is slow.

## The model is self-hosted

The baseline comes from a Qwen model served on the author's own GPU, not from a
metered API. Anything that speaks the OpenAI chat-completions shape works —
vLLM is the reference — so the brain is one HTTP POST per step with no provider
SDK in the tree.

```bash
# the server, on the machine with the GPU
export DOCKDROID_QWEN_URL=http://gpu.lan:8000/v1
export DOCKDROID_QWEN_MODEL=qwen3-27b      # the name the server was started with

python -m scripts.probe_qwen              # one prompt, one answer, one latency
python -m src --brain qwen                # all ten tasks against it
```

`scripts/probe_qwen.py` is deliberately outside `tests/`: unittest discovery
must never import a script that needs a GPU, a socket and a key.

Two protocols exist because a self-hosted server may not have a function-call
parser in its chat template. Native `tool_calls` is tried first; a 400 or 422
switches the whole run to "answer with one JSON object in the text", and that
decision is made once, not on every step.

The key is never a file in this repository. `Secrets` resolves it in order:

1. `DOCKDROID_API_KEY`, if the shell sets it — the operator's choice for this
   process, and the way to override the machine for one run.
2. Hashicorp Vault KV v2, through `VAULT_ADDR` and `VAULT_TOKEN`, reading the
   field `api_key` at `DOCKDROID_VAULT_PATH` (default `dockdroid/model`).
3. Nothing — and then the call is sent unauthenticated, which is what a local
   vLLM started without `--api-key` expects.

To put the key in Vault once:

```bash
vault kv put secret/dockdroid/model api_key="$(cat ~/.secrets/qwen)"
```

`Vault` is read-only on purpose: the harness consumes a secret, it never
writes one. The value is never logged or printed; only its source is.

## What the numbers mean

```
task               result       steps  tools  errors  tokens
apply_job          PASS             6      5       0    1384
apply_then_cancel  FALSE-DONE       5      4       2    1183
```

- **result** — `PASS` / `FAIL` / `FALSE-DONE`. The verdict comes from the task's
  own check reading the phone's state, never from the model's claim.
- **FALSE-DONE** — the agent said it finished and the check disagreed. This is
  the most expensive failure mode in production agents, so it gets its own
  column.
- **steps / tools** — what the success cost in round trips.
- **errors** — actions the phone refused. A bad action costs one step, never the
  run.
- **tokens** — estimated as `characters / 4` while running without an API key.
  Provider-reported usage replaces this as soon as a model is in the loop.

---

## Reference measurements

Scripted oracle, ten tasks, one run:

| metric | value |
|---|---|
| success | **10/10 (100%)** |
| false-done | 0/10 |
| mean steps | 3.40 |
| mean estimated tokens | 681 |

### Fault injection

A scorer that only ever agrees with a correct plan is a cheerleader. Each
profile below is the reference plan with exactly one thing broken, so the only
difference between two runs is the failure we want to catch. They run in tests
and from the CLI, and they are how the rig proves that a red verdict means
something.

| brain | success | false-done | tool errors | mean steps | what it exercises |
|---|---|---|---|---|---|
| `scripted` | 10/10 | 0 | 0 | 3.40 | nothing is broken |
| `rush` | 0/10 | **10** | 0 | 1.00 | a claim with no work behind it |
| `skip` | 7/10 | 3 | 1 | 3.00 | three tasks needing a field, and they lie |
| `wrong` | 7/10 | 3 | 2 | 3.40 | submit-instead-of-cancel, with its end screen |
| `ghost` | 0/10 | 0 | 24 | 9.50 | nonexistent elements, refused but never fatal |

The `rush` profile already earned its keep: `jobs_then_home` used to check only
that the agent ended on `home`, which is where it starts, so doing nothing
passed. The check now requires the phone to have actually entered `jobs`.

No real-model baseline exists yet: the self-hosted server has not been run
against the ten tasks, only probed with a single prompt. That is the next
measurement.

---

## Roadmap

| Milestone | Scope | Status |
|---|---|---|
| 0.1 harness | loop, tool schema, fake phone, eval set, fault injection | done |
| 0.2 model baseline | self-hosted Qwen on the eval set, token accounting | next |
| 0.3 native transcripts | provider tool-call history instead of re-sent text | planned |
| 1.0 container phone | redroid in Docker behind the `BasePhone` base | planned |
| 1.1 device bridge | uiautomator2 / adb implementation of the same base | planned |
| 1.2 observation v2 | screen compression and element ranking | planned |
| 1.3 memory | conversation state and cross-step carry-over | planned |
| 1.4 verification | claim-vs-state checks beyond the task list | planned |
| 1.5 routing | cheaper models for cheap steps, measured | planned |

---

## Scope and responsible use

DockDroid drives apps through their user interface, which means it is subject to
those apps' terms of service. Automating a service you do not own or have
permission to automate can get accounts restricted or banned, and several large
platforms explicitly forbid it. The intended uses are your own accounts for
assistive workflows, and services that expose no API. Do not point it at other
people's accounts, and do not use it to submit things on someone else's behalf
without their approval on the final action.

Not affiliated with, endorsed by, or supported by LinkedIn or any other app
vendor.

## License

Mozilla Public License 2.0 — see `LICENSE`.
