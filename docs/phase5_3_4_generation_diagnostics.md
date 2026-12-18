# Phase 5.3.4 — LLM Code-Generation Diagnostics

## Objective

This phase investigated why B1 and B5 failed canonical interface compliance
after contract standardization. It records exact prompts, raw Ollama responses,
 extracted files, written files, hashes and interface results.

## Actual root cause

The original contract was present in the task prompt, but the generation
instructions did not explicitly require required public callables to be
module-level functions in the exact entry-point file.

The old run-9 evidence showed:

- B1 TASK-P5-001 generated `application.py` with class methods only.
- B5 TASK-P5-001 generated `application.py` as a wrapper that imported a
  service, while required callables were absent from the entry point.
- B1 TASK-P5-002 generated `student_record_manager.py`, not
  `application.py`.
- B5 TASK-P5-002 generated `student_record_manager.py`, not
  `application.py`.

The source writer preserved returned paths. The extraction parser did not
discard the generated source. The failure occurred at model instruction
following, not file extraction.

A later post-fix B5 generation (`reliability_final/run-6`) chose
`crud_interface.py` instead of the required `application.py`. This was a
model variability limitation even after the module-level-function instruction.
The stronger prompt explicitly lists `ENTRY_POINT_FILE` and
`REQUIRED_MODULE_LEVEL_CALLABLES`.

## Exact prompt findings

The common generation prompt now contains:

- `PUBLIC_INTERFACE` with every callable and signature.
- `INDEPENDENT_ACCEPTANCE_TESTS` with operation inputs and sequence data.
- `ERROR_HANDLING`.
- `ADAPTER_CONTRACT`.
- `ENTRY_POINT_FILE`.
- `REQUIRED_MODULE_LEVEL_CALLABLES`.

Acceptance expected outputs and expected-error assertions are removed from
the generation prompt. Error-handling contract names remain as interface
requirements.

B1 receives the same common task prompt as B5. B5 passes the complete prompt
through:

1. Requirement Analyst.
2. Software Designer.
3. Code Generator.

The B5 run-1 stronger-prompt diagnostic verified:

- Requirement Analyst prompt: entry point present, callables present,
  expected output absent.
- Software Designer prompt: entry point present, callables present,
  expected output absent.
- Code Generator prompt: entry point present, callables present,
  expected output absent.

Prompt hashes and approximate prompt token counts are preserved in
`generation_diagnostic.json`. Ollama `prompt_eval_count` is used as the
approximate token count.

## Raw Ollama response findings

Raw, unmodified Ollama response strings are now logged in
`agent_completed` events. The diagnostic report stores:

- Agent name.
- Raw response.
- Raw response SHA-256.
- Output token count (`eval_count`).

Controlled run findings:

- B1 returned valid structured JSON containing source code.
- B5 returned valid structured JSON for all three agents.
- Required source filenames were mentioned in the prompt, but the model
  occasionally chose a different filename.
- Responses were not truncated.
- Markdown fences appeared in source content; `_clean_code()` removed the
  fences while preserving source.
- The B5 post-fix alternate-entry-point run returned `crud_interface.py`
  rather than `application.py`.

## Source extraction findings

The diagnostic reports compare:

- Parsed `CodeGenerationOutput.files` contents.
- Written `generated/` files.
- Source hashes.

For every stronger-prompt run, extracted file names and written file names
matched exactly. Source hashes were identical between extracted and written
content. Source extraction is therefore not the root cause.

## Changes implemented

- Added explicit module-level public-function instructions to B1 and B5.
- Added explicit `ENTRY_POINT_FILE` and
  `REQUIRED_MODULE_LEVEL_CALLABLES` to the common prompt.
- Removed acceptance expected outputs from generation prompts.
- Added complete system/user prompt logging to agent events.
- Added raw Ollama response logging.
- Added generation-only baseline execution (`verify=False`).
- Added `GenericVerifier.assess_interface()`.
- Added `generation_diagnostics.py` and generation-only reports.
- Added alias normalization for `typing.Dict`, `typing.List` and
  `typing.Optional` annotations.
- Added a diagnostic report with prompts, raw responses, extracted/written
  source, hashes and compliance.

## Controlled generation results

One controlled generation-only B1 and B5 run was executed for
TASK-P5-001:

| Baseline | Interface compliance |
|---|---|
| B1 | PASS |
| B5 | PASS |

No acceptance tests were executed in the controlled generation test.

## Post-fix reliability generations

Three fresh stronger-prompt generations were performed for each baseline.

| Baseline | Interface compliance | Entry-point success | Callable success | Generation failure | Infrastructure failure |
|---|---:|---:|---:|---:|---:|
| B1 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 |
| B5 | 3/3 | 3/3 | 3/3 | 0/3 | 0/3 |

Generation latency:

- B1: 25.0563 s, 18.3643 s, 25.0959 s.
- B5 total: 143.0184 s, 159.2134 s, 127.7456 s.

These observations are limited to TASK-P5-001 and do not establish general
benchmark reliability.

## Regression validation

Full automated test suite:

```text
86 passed
```

All ten reference-oracle tests:

```text
11 passed
```

Docker reference smoke:

```text
TASK-P5-001: PASS, 5 passed, 0 failed, 0 infrastructure errors
TASK-P5-002: PASS, 4 passed, 0 failed, 0 infrastructure errors
```

The deliberately incorrect implementation test remains part of the
reference-oracle suite.

## Historical preservation

- Run-9 source hashes were rechecked and matched recorded hashes.
- Original TASK-001 verification, traceability, requirements, design,
  code-generation, experiment log, recovery manifest and generated source
  matched the preserved baseline copy.
- Existing experiment runs were not overwritten.
- Diagnostics are stored separately under
  `experiments/diagnostics/phase5_3_4/`.

## Limitations

- A passing interface compliance result does not prove behavior is correct.
- Three generations per baseline are not a general reliability estimate.
- Ollama stochastic generation remains variable.
- One earlier B5 post-fix run chose an alternate entry point; this is
  recorded as model variability, not a source-extraction defect.
- B2, B3 and B4 remain outside this phase.
- Full benchmark execution was not started.
- Docker remains an isolation layer, not a complete security boundary.

## Reproducibility

Run generation-only diagnostics:

```bash
PYTHONPATH=src ./.venv/bin/python -m research_framework.experiments.generation_diagnostics \
  --task-id TASK-P5-001 \
  --baseline B1 \
  --run-number 1 \
  --experiment-id P5_3_4_TASK-P5-001_B1 \
  --output experiments/diagnostics/phase5_3_4/manual
```

Run the full suite:

```bash
./.venv/bin/python -m pytest -q
```
