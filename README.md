# Reliability-Aware Multi-Agent Framework for Autonomous Software Engineering

A local-first research prototype for the project **“A Reliability-Aware Multi-Agent Framework for Autonomous Software Engineering with Evidence-Based Verification.”** It includes the research foundation (Phase 1), three Ollama-backed agents and append-only experiment logging (Phase 2), independent verification tools (Phase 3), and a recovered TASK-001 case study.

> **Research integrity:** `recovered_experiment/TASK-001` is reconstructed from the terminal output and code shared in the conversation. It is not the original deleted filesystem copy. The original complete `experiment.jsonl` was not available, so `recovery_manifest.json` and `experiment.jsonl` explicitly identify the recovery record. Do not report reconstructed logs as original runtime telemetry.

## Requirements

- macOS on Apple Silicon or Intel; Python 3.11 or newer
- [Ollama](https://ollama.com/download/mac)
- Docker Desktop for isolated functional testing (optional for static-only Phase 3)
- Free local model; the default is `qwen2.5-coder:7b`

No OpenAI API key or paid API is used.

## 1. Setup

From the extracted project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Copy `.env.example` to `.env` if you want to override defaults:

```bash
cp .env.example .env
```

Install and start Ollama, then pull the model:

```bash
ollama pull qwen2.5-coder:7b
ollama list
curl http://localhost:11434/api/tags
```

The framework reads `OLLAMA_HOST`, `OLLAMA_MODEL` and `OLLAMA_TEMPERATURE` from the environment and loads `.env` automatically through `python-dotenv`. The default settings work without a `.env` file.

## 2. Phase 1 — Research foundation

Implemented in:

- `models.py`: Pydantic schemas for requirements, design, generated files and evidence.
- `reliability.py`: Beta-Bernoulli reliability estimator. Updates are rejected unless outcomes are independently verified.
- `traceability.py`: directed graph connecting requirements, artifacts and verification evidence.

Run foundation tests:

```bash
pytest -q
```

Reliability estimate:

\[
R_i = \frac{S_i + \alpha}{S_i + F_i + \alpha + \beta}
\]

The default prior is Beta(1,1). Do not update this estimator using an agent's self-reported confidence or unverified generation success.

## 3. Phase 2 — Three-agent Ollama pipeline

Start Ollama, then run:

```bash
python -m research_framework.phase2 \
  --task-id TASK-002 \
  --task "Describe the software to be built, including its expected behavior."
```

The agents execute sequentially:

1. Requirement Analyst — creates atomic requirements and acceptance criteria.
2. Software Designer — creates modules, interfaces, design decisions and requirement mappings.
3. Code Generator — generates source files from the requirements and design.

Outputs are saved under `runs/TASK-002/`:

- `requirements.json`
- `design.json`
- `code_generation.json`
- `generated/` source tree
- `experiment.jsonl` append-only run events

The logger records provider, model tag and digest when available, Ollama version, prompt/schema versions and hashes, model-reported token counts when available, latency and structured-output validity. Ollama token counts are not equivalent to provider-billed token counts. Also record machine configuration and experiment settings for reproducibility.

Do not reuse a task ID for a new run if you need a pristine record. Use a new ID, such as `TASK-003`; outputs for the same ID are written to that task directory and may be replaced. Back up the directory before rerunning.

## 4. Phase 3 — Independent verification

For a Phase 2 task, ensure Docker Desktop is running and pull the image once:

```bash
docker pull python:3.11-slim
```

Run:

```bash
python -m research_framework.phase3 --task-id TASK-002
```

Static-only mode (does not execute generated code):

```bash
python -m research_framework.phase3 --task-id TASK-002 --no-docker
```

Phase 3 performs:

- Python AST syntax parsing
- Ruff linting (if installed)
- Bandit static security analysis (if installed)
- a standard-library `unittest` harness in a Docker container, with networking disabled, read-only source mount, dropped Linux capabilities, non-root user, memory/CPU/PID limits and a read-only container filesystem
- five transparent, task-specific mutation operators executed in the same isolated container; the mutation score uses only core tests that pass on the unmutated baseline

The current functional harness is intentionally tailored to the recovered student-record-manager example. For other tasks, author an independent test harness that matches the task's public interface and acceptance criteria before running Phase 3. Never run untrusted generated code directly on the host.

Reports: `runs/TASK-002/verification.json` and `runs/TASK-002/traceability.json`. The traceability report links the hand-authored TASK-001 test-to-requirement mapping to evidence nodes. For a new task, review and update that mapping; do not reuse it blindly.

### Important test interpretation

The recovered TASK-001 code has known defects. Some robustness tests are expected to fail (empty fields, deleting unknown IDs, corrupted JSON, mutable list exposure). These are useful detected failures, not a failed setup. The harness also distinguishes additional robustness expectations from the six original functional requirements.

Docker is an isolation layer, not a complete security boundary. Do not mount the Docker socket, home directory, credentials or other sensitive host paths into the container.

## 5. Recovered TASK-001

`recovered_experiment/TASK-001/` contains:

- `requirements.json` reconstructed from the original terminal output
- `design.json` reconstructed from the original terminal output
- `code_generation.json` reconstructed from the original terminal output
- `generated/src/student_record_manager.py` reconstructed from the code embedded in `code_generation.json`
- `recovery_manifest.json` documenting provenance and limitations
- `experiment.jsonl` containing a recovery event, not original model telemetry

To verify the recovered source syntax:

```bash
python -m py_compile recovered_experiment/TASK-001/generated/src/student_record_manager.py
```

To test the recovered task directly with Phase 3, point `--runs` at the recovered experiment folder:

```bash
python -m research_framework.phase3 --task-id TASK-001 --runs recovered_experiment
```

Keep the recovered source immutable as the baseline. If you repair it, save the repaired implementation as a separate version/task (for example `TASK-001-REPAIRED`) and preserve the baseline results.

## 6. Phase 5.1 — Benchmark task dataset

The reproducible Phase 5 task dataset is stored in `datasets/tasks/`.
It currently contains ten new `TASK-P5-*` benchmark tasks with independent,
hand-authored acceptance oracles. The recovered `TASK-001` artifacts remain
historical and unchanged.

Validate the dataset:

```bash
python -m research_framework.experiments.task_dataset \
  --tasks datasets/tasks
```

The loader rejects malformed JSON, duplicate task IDs, mismatched task IDs and
filenames, unknown requirement/test references, and model-generated oracle
provenance.

## 7. Phase 5.2 — B1 and B5 baseline adapters

The first baseline adapters are implemented in
`research_framework.experiments.baseline_runner`.

- B1: one direct LLM generation call using the shared task specification.
- B5: the existing three-agent Phase 2 pipeline, independent Phase 3
  verification, reliability ingestion and Phase 4 acceptance.

Both adapters receive the same task prompt. B2, B3 and B4 are deliberately
reported as pending rather than silently approximated.

Run the adapter CLI:

```bash
python -m research_framework.experiments.baseline_runner \
  --tasks datasets/tasks \
  --baselines B1 B5 \
  --output experiments/raw_results \
  --runs-per-task 1
```

The adapter CLI requires Ollama for B1/B5 generation. The repository tests
use injected fake clients/runners, so they validate adapter composition
without contacting Ollama or Docker. A real two-task smoke experiment remains
required before scaling to larger runs.

## 8. Phase 5.3 — Generic independent verifier

The task-aware verifier is implemented in
`research_framework.experiments.generic_verifier`.

- Explicit adapter contracts: Python callable, CLI, JSON stdin/stdout and REST.
- Docker-isolated generated application execution with the Phase 3 security
  restrictions.
- Structured test statuses: passed, failed, skipped, unsupported and
  infrastructure_error.
- Requirement coverage and requirement satisfaction calculated separately.
- Ruff and Bandit findings recorded consistently.
- Generic comparison-operator mutation policy over isolated source copies.
- B1 and B5 use the same verifier.

The current benchmark task files do not yet declare adapter contracts. Their
verification reports are therefore `unsupported` until an explicit adapter
is added to the task specification. This is intentional: the verifier does
not guess interfaces or derive expected behavior from generated code.

Run the generic verifier tests:

```bash
python -m pytest -q tests/test_generic_verifier.py
```

An actual Docker execution was validated with `python:3.11-slim`; the real
Ollama B1/B5 two-task smoke also completed. The smoke reports remain
`unsupported` because benchmark adapter contracts are pending.

## 9. Phase 5.3.1 — Benchmark adapter and oracle completion

All ten `TASK-P5-*` specifications now declare explicit Python callable
adapter contracts. The contract identifies `application.py`, maps every
acceptance-test operation to a callable, and is included in the common B1/B5
task prompt.

Reference-only implementations are stored in
`datasets/reference_implementations/`. They are not baseline outputs and are
used only to validate independent oracles. The full reference suite passes
all ten task specifications, and a deliberately incorrect implementation is
tested to ensure relevant acceptance tests fail.

Run the reference-oracle validation:

```bash
python -m pytest -q tests/test_reference_oracles.py
```

The real run-2 B1/B5 smoke for TASK-P5-001 and TASK-P5-002 completed with
fresh experiment IDs. Its verification reports contain meaningful failed
test outcomes because generated entry points or mapped operations did not
match the explicit adapter contracts. These are recorded as software
verification failures, not infrastructure failures.

## 10. Suggested next phases

- Phase 4: decision engine combining independently verified agent reliability, evidence completeness and mandatory risk gates (accept / repair / reject). Do not use a weighted average to override a critical security or mandatory functional failure.
- Phase 5: benchmark comparison, ablation studies, cost/latency analysis, repeated trials and statistical evaluation.

Suggested baselines: single-agent generation, single-agent self-correction, fixed-role multi-agent, multi-agent plus independent verification, and the complete reliability-aware framework.

## Project layout

```text
src/research_framework/
  agents.py
  experiment_logger.py
  models.py
  ollama_client.py
  phase2.py
  phase3.py
  reliability.py
  traceability.py
tests/
  test_foundation.py
recovered_experiment/TASK-001/
  requirements.json
  design.json
  code_generation.json
  experiment.jsonl
  recovery_manifest.json
  generated/src/student_record_manager.py
```
