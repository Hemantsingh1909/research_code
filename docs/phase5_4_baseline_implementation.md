# Phase 5.4 — Complete B1–B5 Baseline Implementation

## Baseline architectures

### B1 — Direct single-LLM generation

One Ollama generation call receives the canonical task prompt and produces
`CodeGenerationOutput`. It is independently verified by the generic verifier.

### B2 — Single-LLM self-correction

B2 performs one initial generation and at most two repair attempts. Each
attempt writes a separate `intermediate_sources/version-N` directory.
Independent verification produces interface or functional diagnostics.
Only permitted diagnostic feedback is added to the repair prompt; expected
outputs and hidden assertions are not supplied.

### B3 — Fixed-role multi-agent

B3 uses:

1. Requirement Analyst.
2. Software Designer.
3. Code Generator.

The complete canonical task prompt reaches the Code Generator. B3 does not
run independent verification or reliability-aware acceptance.

### B4 — Multi-agent with independent verification

B4 uses the B3 three-agent workflow, then runs the generic verifier:

- Functional acceptance tests.
- Mutation testing.
- Ruff static analysis.
- Bandit security analysis.

B4 does not invoke the Phase 4 reliability-aware decision engine.

### B5 — Complete framework

B5 uses:

- Three-agent development.
- Generic independent verification.
- Context-sensitive reliability ingestion.
- Evidence provenance.
- Requirement/test traceability graph.
- Phase 4 risk-sensitive acceptance.

Mandatory gates override the weighted acceptance score.

## Fairness controls

All baselines receive the same canonical task prompt, model, temperature,
task specification, interface contract and acceptance criteria. B1 and B2
use one direct generation call; B3–B5 use the three-agent architecture.

The prompt excludes acceptance expected outputs and hidden assertions.
Reference implementation source is never provided.

Resource constraints and Docker verification are shared where applicable.
Generation limits are fixed: B2 uses at most two repair attempts.

## Integration results

Automated tests cover:

- B1–B5 dispatch.
- B2 repair iteration cap.
- Intermediate source preservation.
- B3 prompt handoff.
- B4 independent verification.
- B5 reliability and traceability integration.
- Prompt parity.
- Interface compliance.
- Failure handling.
- Historical run-directory protection.

The full suite passed:

```text
88 passed
```

All ten reference-oracle tests passed:

```text
11 passed
```

Docker reference smoke:

```text
TASK-P5-001: PASS, 5 passed, 0 failed, 0 infrastructure errors
TASK-P5-002: PASS, 4 passed, 0 failed, 0 infrastructure errors
```

## Three-task generation diagnostics

Fresh generation-only diagnostics were executed for TASK-P5-001,
TASK-P5-002 and TASK-P5-003.

| Task | Baseline | Interface |
|---|---|---|
| TASK-P5-001 | B1 | PASS |
| TASK-P5-001 | B5 | PASS |
| TASK-P5-002 | B1 | FAIL: `search_student` signature |
| TASK-P5-002 | B5 | PASS |
| TASK-P5-003 | B1 | FAIL: public callables missing |
| TASK-P5-003 | B5 run 1 | INFRASTRUCTURE_ERROR: Ollama HTTP 500 |
| TASK-P5-003 | B5 retry 2 | PASS |

The original TASK-P5-003 B5 HTTP 500 is preserved as a separate failed
attempt. The retry is recorded separately and is not treated as an independent
experimental observation.

Generation latency:

- TASK-P5-001 B1: 40.196 s
- TASK-P5-001 B5: 29.7067, 28.8669, 52.7914 s
- TASK-P5-002 B1: 64.4788 s
- TASK-P5-002 B5: 52.3152, 47.7031, 76.9448 s
- TASK-P5-003 B1: 83.003 s
- TASK-P5-003 B5 retry: 26.9133, 43.5087, 72.5537 s

No functional verification was run for interface-failed diagnostics.

## Prompt parity

B1 and B5 receive the same canonical task prompt. B5 passes that prompt
through Requirement Analyst, Software Designer and Code Generator. B1 uses
one direct generation call.

The prompt contains exact entry-point file, public callable names, signatures,
input/output sequence structure and error-handling requirements. It excludes
acceptance expected outputs and reference source.

## Historical preservation

- Existing Phase 5.3.4 diagnostics were not overwritten.
- Existing experiment runs were not overwritten.
- Original TASK-001 artifacts were not modified.
- The baseline runner rejects existing run directories.

## Limitations

- This phase does not execute the full 150-cell benchmark.
- B2 repair feedback is limited to interface and functional diagnostic
  status; expected outputs are never supplied.
- Three-task diagnostics are not a general reliability estimate.
- Ollama generation remains stochastic.
- B4 does not invoke the Phase 4 reliability-aware decision engine.
- Docker remains an isolation layer, not a complete security boundary.

## Reproducibility

Run the full suite:

```bash
./.venv/bin/python -m pytest -q
```

Run reference-oracle validation:

```bash
./.venv/bin/python -m pytest -q tests/test_reference_oracles.py
```
