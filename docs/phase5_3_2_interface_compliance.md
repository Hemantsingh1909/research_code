# Phase 5.3.2 — Interface Compliance and Generation Diagnostics

## Purpose

Phase 5.3.2 distinguishes a generated application's interface-contract failure
from a functional test failure. It also improves common generation instructions
without changing independent benchmark expectations.

## Root causes of earlier run-2 failures

The run-2 evidence shows that the source writer and verifier path resolution
were not the primary cause:

- B1 TASK-P5-001 wrote `generated/application.py`, as required, but that file
  contained a `CRUDApplication` class and did not expose the required
  `create_then_read`, `create_update_read`, `create_delete_read` or
  `create_invalid` callables. The adapter contract was present in the task
  prompt, but the B1 system instruction did not explicitly require the exact
  entry point and callable names.
- B1 TASK-P5-002 wrote `generated/student_record_manager.py`, not the required
  `generated/application.py`. Its generated class also did not expose the
  scenario callables.
- B5 TASK-P5-001 wrote `generated/item_manager.py`; the task contract was
  present in the initial task prompt but was not passed to the code-generator
  prompt after requirement analysis and design.
- B5 TASK-P5-002 wrote `generated/student_record_manager.py` and
  `generated/student_record_storage.py`; the required `application.py`
  entry point was absent.
- The run-2 source writers preserved the returned `GeneratedFile.path`
  values. They did not silently rename or relocate files.
- The verifier resolved the source directory correctly once it received an
  absolute path. Earlier Docker evidence also identified relative volume
  paths as a separate Docker command issue; this was corrected in Phase
  5.3.1.

## Interface compliance metric

The verification report now contains a separate `interface_compliance`
object:

- `status`: `PASS`, `FAIL`, `UNSUPPORTED` or `INFRASTRUCTURE_ERROR`.
- `entry_point_exists`: whether the exact adapter entry point exists.
- `required_files_exist`: whether required source locations exist.
- `required_callables`: callable name, location, existence, expected
  parameters, actual parameters and signature-match status.
- `input_contract_status`: static callable/signature and input-contract result.
- `output_contract_status`: whether each acceptance test declares an expected
  output or expected error.
- `errors`: explicit compliance diagnostics.

Interface compliance is evaluated before functional execution. If the
interface fails, functional tests are recorded as `unsupported` with an
explicit reason. They are not counted as functional failures. Correct
interfaces with incorrect behavior remain functional failures.

`INFRASTRUCTURE_ERROR` remains distinct from software defects. Docker
infrastructure failures are recorded in the test result and not converted
to passes.

## Generation instruction changes

- B1's common system prompt now explicitly requires the exact entry-point
  filename, callable names, signatures and source-root layout.
- B5's code-generator prompt now receives the complete task prompt, including
  adapter contract, after requirement analysis and design.
- The common task prompt includes the adapter contract and exact entry-point
  information.
- B5 experiment IDs now include task, baseline and run number.
- B1 experiment logging preserves the complete system prompt and task prompt
  in addition to hashes.

The instructions remain task-agnostic. Reference implementation source is
never provided to generation agents.

## Test results

The full suite was run after these changes:

```text
80 passed
```

Automated tests cover:

- Missing entry point.
- Missing callable.
- Incorrect signature.
- Correct interface with incorrect behavior.
- Correct interface and behavior.
- Missing expected output.
- Multiple-file applications.
- Interface failure separated from functional failure.
- Infrastructure failure distinguishability.
- Historical run-directory overwrite protection.

## Reference-oracle validation

All ten reference-only implementations passed their independent acceptance
oracles. A deliberately incorrect implementation with a compliant interface
was verified to fail relevant functional tests.

Docker reference smoke for TASK-P5-001 and TASK-P5-002:

```text
TASK-P5-001: passed=4 failed=0 infrastructure_errors=0 interface=PASS
TASK-P5-002: passed=4 failed=0 infrastructure_errors=0 interface=PASS
```

## Fresh diagnostic smoke

Fresh run-5 artifacts were created for B1/B5 and TASK-P5-001/TASK-P5-002.
TASK-P5-002 B1 had repeated Ollama HTTP 500 generation failures, so a fresh
run-4 successful generation was retained for diagnostic reporting.

Run-5 results:

| Task | Baseline | Interface | Functional passed/failed | Unsupported | Infrastructure |
|---|---|---|---:|---:|---:|
| TASK-P5-001 | B1 | FAIL | 0/0 | 4 | 0 |
| TASK-P5-001 | B5 | FAIL | 0/0 | 4 | 0 |
| TASK-P5-002 | B5 | FAIL | 0/0 | 4 | 0 |

The successful TASK-P5-002 B1 run-4 result:

| Task | Baseline | Interface | Functional passed/failed | Unsupported | Infrastructure |
|---|---|---|---:|---:|---:|
| TASK-P5-002 | B1 | FAIL | 0/0 | 4 | 0 |

The observed compliance failures were:

- TASK-P5-001 B1: `create`, `read`, `update` missing; composite scenario
  callables existed.
- TASK-P5-001 B5: public interface callables existed; all composite scenario
  callables were missing.
- TASK-P5-002 B1: public interface callables existed; all composite scenario
  callables were missing.
- TASK-P5-002 B5: composite scenario callables existed; public interface
  callables were missing.

This demonstrates that the new compliance report identifies a contract
failure separately from functional execution. It does not claim that the
new generation instructions improved correctness; the fresh results remain
interface-incomplete.

## Limitations

- A compliant interface does not prove correct behavior.
- Static signature matching does not execute a generated function.
- Correct callable behavior remains independently tested by acceptance
  oracles.
- Docker is an isolation layer, not a complete security boundary.
- Ollama HTTP 500 failures are infrastructure/model-execution failures and
  are not software defects.
- The current smoke is limited to TASK-P5-001 and TASK-P5-002.
- B2, B3 and B4 remain outside this phase.

## Reproducibility

Run the complete suite:

```bash
./.venv/bin/python -m pytest -q
```

Run reference-oracle validation:

```bash
./.venv/bin/python -m pytest -q tests/test_reference_oracles.py
```

Use a new run number and a fresh output directory for each diagnostic smoke.
The baseline runner rejects an existing run directory instead of overwriting
historical artifacts.
