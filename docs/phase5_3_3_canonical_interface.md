# Phase 5.3.3 — Canonical Benchmark Interface

## Purpose

Phase 5.3.3 removes the mismatch between public interface callables and
hidden scenario functions. Every benchmark acceptance test now invokes the
canonical public API, either directly or through an explicit public-callable
sequence.

## Previous inconsistencies

The Phase 5.3.2 audit found:

- TASK-P5-001 and TASK-P5-003 through TASK-P5-005 used scenario names that
  mapped to hidden scenario functions instead of public callables.
- TASK-P5-006 mapped `read_csv` and `write_csv` to helper names
  `read_csv_content` and `write_csv_content`.
- TASK-P5-007 and TASK-P5-009 used hidden scenario functions for multi-step
  workflows.
- TASK-P5-002 and TASK-P5-007 did not expose storage-path configuration
  as a public callable.
- TASK-P5-006 acceptance tests supplied CSV content while the public
  `read_csv` signature required a file path.
- TASK-P5-005's public `amount` signature was `float`, while acceptance
  tests supplied decimal strings.
- Some tests expected internal scenario dictionaries rather than public
  API outputs.

The source writer was not the cause: returned file paths were preserved.
The verifier was also resolving the source directory correctly after the
absolute-path fix. The contract itself was ambiguous.

## Canonical interface decisions

All tasks use `application.py` as the explicit entry point. The canonical
public callables are:

| Task | Public callables |
|---|---|
| TASK-P5-001 | `create`, `read`, `update`, `delete` |
| TASK-P5-002 | `configure_storage`, `add_student`, `search_student`, `delete_student`, `list_students` |
| TASK-P5-003 | `add_book`, `borrow`, `return_book`, `is_available` |
| TASK-P5-004 | `add_stock`, `reserve`, `release`, `stock_level` |
| TASK-P5-005 | `add_expense`, `total_by_category`, `monthly_total` |
| TASK-P5-006 | `read_csv`, `filter_rows`, `write_csv` |
| TASK-P5-007 | `configure_storage`, `add_task`, `complete_task`, `list_tasks` |
| TASK-P5-008 | `normalize_whitespace`, `word_count`, `unique_terms` |
| TASK-P5-009 | `post_item`, `get_item`, `delete_item` |
| TASK-P5-010 | `validate_records`, `summarize`, `render_report` |

Acceptance tests now use:

- A direct public callable for single-operation tests.
- An explicit `operation_sequence` of public callables for workflows.
- Independent setup actions for file creation and corrupt-file scenarios.
- `capture` for combining public-call results.
- `mutate_result: clear` for defensive-collection testing.
- `result_transform: first` or `titles` for public collection results.
- `result_source: file` for deterministic file output.

No acceptance test requires a hidden scenario function. Adapter
`operation_map` targets are validated as public interface names.

## Benchmark specification changes

- Added `CallableInvocation` and `SetupAction` schemas.
- Added `operation_sequence`, `setup`, `result_source`, and `result_path`
  to acceptance tests.
- Added `configure_storage` to TASK-P5-002 and TASK-P5-007.
- Changed TASK-P5-005's amount contract to decimal string.
- Changed TASK-P5-006 tests to create files through independent setup and
  invoke `read_csv(path)` / `write_csv(path, rows)`.
- Added a duplicate-ID test to TASK-P5-001.
- Updated TASK-P5-002 and TASK-P5-007 persistence tests to use explicit
  public storage configuration and sequential API calls.
- Removed hidden scenario functions from reference implementations.

## Reference implementation validation

All ten reference-only implementations passed their independent acceptance
oracles:

```text
10/10 tasks passed
11 reference-oracle tests passed
```

A deliberately incorrect implementation with a compliant interface was
verified to fail relevant functional tests.

Docker reference smoke:

```text
TASK-P5-001: interface PASS, passed=5, failed=0, infrastructure_errors=0
TASK-P5-002: interface PASS, passed=4, failed=0, infrastructure_errors=0
```

## Prompt parity

B1 and B5 receive the same task prompt, including the canonical adapter
contract. B5 now passes the complete contract through:

1. Requirement Analyst.
2. Software Designer.
3. Code Generator.

The Code Generator receives the complete contract as an explicit generation
contract. B1 receives the same contract in its common system/task prompt.
No reference implementation source or expected-output derivation is supplied
to generation agents.

Unavoidable differences remain: B1 performs one generation call, while B5
performs requirement analysis, design and code generation.

## Fresh diagnostic smoke

Fresh run-9 artifacts were created for TASK-P5-001 and TASK-P5-002, B1 and B5.

| Task | Baseline | Interface | Functional executed | Passed/failed | Unsupported | Infrastructure |
|---|---|---|---:|---:|---:|---:|
| TASK-P5-001 | B1 | FAIL | 0 | 0/0 | 5 | 0 |
| TASK-P5-001 | B5 | FAIL | 0 | 0/0 | 5 | 0 |
| TASK-P5-002 | B1 | FAIL | 0 | 0/0 | 4 | 0 |
| TASK-P5-002 | B5 | FAIL | 0 | 0/0 | 4 | 0 |

Generation latency:

- TASK-P5-001 B1: 23.234 s
- TASK-P5-001 B5: 23.1713, 38.1971, 115.5051 s
- TASK-P5-002 B1: 59.2075 s
- TASK-P5-002 B5: 46.3720, 40.9138, 77.8940 s

Verification latency:

- TASK-P5-001 B1: 0.006279 s
- TASK-P5-001 B5: 0.002619 s
- TASK-P5-002 B1: 0.002066 s
- TASK-P5-002 B5: 0.001217 s

B5 decisions were `repair`. Functional tests were not executed because
interface compliance failed. This is not evidence of functional correctness.

Run-9 does not demonstrate interface improvement. The failures are:

- TASK-P5-001 B1: required public callables missing.
- TASK-P5-001 B5: required public callables missing.
- TASK-P5-002 B1: required `application.py` entry point missing.
- TASK-P5-002 B5: required `application.py` entry point missing.

## Automated test results

The full suite was run after the canonical-contract changes:

```text
83 passed
```

Tests cover:

- Every public callable in all ten tasks.
- Incorrect signatures.
- Missing callables.
- Multiple-file imports.
- Sequential public API operations.
- State persistence across sequence steps.
- Correct and incorrect outputs.
- Interface failure versus functional failure.
- Infrastructure-error distinguishability.
- Contract consistency for every acceptance operation.
- Prompt parity and complete B5 contract propagation.
- Historical run-directory overwrite protection.

## Historical preservation

Run-1 and run-2 source hashes were rechecked and matched their recorded
verification hashes. Existing run-1, run-2 and run-8 artifacts were not
overwritten. The baseline runner rejects existing run directories.

## Limitations

- A canonical interface does not prove behavioral correctness.
- Static signature matching is not a runtime type-contract proof.
- Fresh smoke results remain interface-incomplete.
- Ollama generation variability remains significant.
- B2, B3 and B4 are intentionally outside this phase.
- Full benchmark execution is not part of this phase.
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

Use a new run number and fresh output directory for every diagnostic smoke.
The runner refuses to overwrite an existing run directory.
