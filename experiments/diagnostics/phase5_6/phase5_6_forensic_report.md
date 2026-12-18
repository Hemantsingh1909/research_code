# Phase 5.6 Forensic Failure Analysis

This audit uses only existing Phase 5.5 evidence.

## Metric integrity

- Original runs: 45
- Successful generations: 40
- Run-record verification fields: 43
- Final verification files: 35
- Repair-attempt verification files: 18

The 43 verification fields equal 40 successful generations plus three failed B2 original runs that still contain repair-attempt verification reports. The 53 physical verification files equal 35 final verification.json files plus 18 intermediate repair reports.

## Baseline comparison

| Baseline | Original runs | Generation successes | Interface pass | Functional eligible | Functional pass | Functional fail |
|---|---:|---:|---:|---:|---:|---:|
| B1 | 9 | 8 | 7 | 7 | 1 | 6 |
| B2 | 9 | 5 | 5 | 5 | 2 | 3 |
| B3 | 9 | 9 | 7 | 7 | 0 | 7 |
| B4 | 9 | 9 | 6 | 6 | 1 | 5 |
| B5 | 9 | 9 | 6 | 6 | 1 | 5 |

## Confirmed findings

- B3 is generation-only; its verification reports are an additional independent audit, not baseline behavior.
- B4 has no Phase 4 decision.json.
- B5 has nine decision.json files, all repair.
- B5 reliability reports contain zero accepted evidence.
- B5 Bandit results are placeholder evidence because Bandit reported 'Skipping directory'.
- Docker helper imports are missing from sys.path; this explains many ModuleNotFoundError failures.
- Several generated implementations lose state between module-level calls.
- TASK-P5-001 generated outputs use 'id' instead of 'item_id'.

## Failure classification

| Category | Count |
|---|---:|
| A - Incorrect algorithm/business logic | 0 |
| B - Incorrect function signature/interface | 0 |
| C - Input validation defect | 0 |
| D - Output format/return mismatch | 14 |
| E - State/persistence defect | 14 |
| F - Edge-case failure | 1 |
| G - Acceptance test/oracle problem | 0 |
| H - Harness/adapter/environment problem | 71 |
| I - Unsupported/unexecuted verification | 0 |

The 71 H failures are explained by the Docker harness not adding `/workspace` to `sys.path`. This was a confirmed harness defect and has been corrected in the current source without changing Phase 5.5 evidence.

The reference oracles passed for TASK-P5-001, TASK-P5-002 and TASK-P5-003. No G category failure was confirmed.

## B2 repair effectiveness

- Original B2 runs: 9
- Repair calls: 13
- Final repaired passes: 2
- Repair effectiveness: 0.222

B2 did not consistently improve correctness. It improved interface compliance in some runs, but task001 run-102 worsened from 2 to 4 failed tests before returning to 2, and task003 run-101 remained functionally failed after interface repair.

## B5 decision audit

- B5 decision files: 9
- All nine decisions were repair.
- All nine reliability reports had zero accepted evidence.
- Bandit placeholder evidence: 9/9.

All nine repair decisions were justified by actual non-security mandatory gates (functional failure, Ruff failure, mutation evidence, traceability evidence or missing reliability evidence). Bandit was unavailable as real security evidence because it reported 'Skipping directory'.

## Research assessment

1. Baselines are implemented as distinct conditions: confirmed.
2. Evaluation fairness: partially confirmed; B3 verification reports are an audit, not baseline behavior.
3. Verification pipeline: not trustworthy until harness and Bandit scanning defects are revalidated.
4. Low functional pass rates: 71/100 failed tests were harness/import failures; remaining failures were generated implementation defects.
5. B2 correctness improvement: not established; 2/9 final repairs passed.
6. B5 repair decisions: justified by actual mandatory gates, but security evidence was placeholder.
7. Current metrics: not suitable for the main benchmark.
8. Required correction: fix and re-run representative real Ollama/Docker executions before the 150-cell experiment.

## Confirmed findings vs hypotheses

Confirmed: harness import defect, Bandit directory skip, reference oracles pass, B2 repair effectiveness 2/9, B5 missing reliability evidence, and all nine B5 repair decisions.

Hypothesis: improved harness and recursive Bandit scanning will raise functional pass rates. This requires a fresh controlled re-run; it is not claimed here.

## Readiness decision

NOT READY for the 150-cell benchmark. The current evidence shows distinct baselines, but interface variability, verification-harness defects, B2 repair limitations and placeholder security evidence prevent a trustworthy main benchmark.

