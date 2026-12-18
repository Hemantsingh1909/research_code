# Phase 5.5 Baseline Validation Report

This report summarizes real Ollama generation and Docker verification.
The sample is small and no statistical significance claim is made.

## Baseline architecture audit

- B1: one direct Ollama generation call.
- B2: one direct generation plus at most two independent-verification repair attempts.
- B3: Requirement Analyst -> Software Designer -> Code Generator; generation only.
- B4: the B3 workflow followed by generic independent verification; no Phase 4 decision engine.
- B5: the B3 workflow, generic verification, traceability, reliability integration and Phase 4 acceptance.

B3 has no acceptance decision. B4 has no decision.json. B5 alone writes decision.json and invokes the Phase 4 acceptance engine.

| Baseline/task | Runs | Generation success | Interface pass | Functional pass | Generation infra | Verification infra | Repair success |
|---|---:|---:|---:|---:|---:|---:|---:|
| B1/TASK-P5-001 | 3 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | None |
| B1/TASK-P5-002 | 3 | 0.6666666666666666 | 0.5 | 0.0 | 0.3333333333333333 | 0.0 | None |
| B1/TASK-P5-003 | 3 | 1.0 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | None |
| B2/TASK-P5-001 | 3 | 0.3333333333333333 | 1.0 | 0.0 | 0.6666666666666666 | 0.0 | 0.0 |
| B2/TASK-P5-002 | 3 | 0.6666666666666666 | 1.0 | 0.5 | 0.3333333333333333 | 0.0 | 0.3333333333333333 |
| B2/TASK-P5-003 | 3 | 0.6666666666666666 | 1.0 | 0.3333333333333333 | 0.3333333333333333 | 0.0 | 0.3333333333333333 |
| B3/TASK-P5-001 | 3 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | None |
| B3/TASK-P5-002 | 3 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | 0.0 | None |
| B3/TASK-P5-003 | 3 | 1.0 | 1.0 | 0.0 | 0.0 | 0.0 | None |
| B4/TASK-P5-001 | 3 | 1.0 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | None |
| B4/TASK-P5-002 | 3 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | 0.0 | None |
| B4/TASK-P5-003 | 3 | 1.0 | 0.6666666666666666 | 0.0 | 0.0 | 0.0 | None |
| B5/TASK-P5-001 | 3 | 1.0 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | None |
| B5/TASK-P5-002 | 3 | 1.0 | 0.3333333333333333 | 0.0 | 0.0 | 0.0 | None |
| B5/TASK-P5-003 | 3 | 1.0 | 0.6666666666666666 | 0.0 | 0.0 | 0.0 | None |

## Failure analysis

Failures are preserved in per-run records.

- B1/TASK-P5-002: run-100 success/FAIL, run-101 failed/None
- B2/TASK-P5-001: run-100 failed/None, run-101 failed/None
- B2/TASK-P5-002: run-101 failed/None
- B2/TASK-P5-003: run-100 failed/None
- B3/TASK-P5-002: run-101 success/FAIL, run-102 success/FAIL
- B4/TASK-P5-002: run-100 success/FAIL, run-101 success/FAIL
- B4/TASK-P5-003: run-102 success/FAIL
- B5/TASK-P5-002: run-100 success/FAIL, run-102 success/FAIL
- B5/TASK-P5-003: run-102 success/FAIL

## Readiness assessment

CONDITIONALLY READY: all five baselines executed through real Ollama and independent Docker verification, but task interface variability and B2 generation/repair failures remain. The 45-run sample is insufficient for statistical claims or full benchmark readiness.

