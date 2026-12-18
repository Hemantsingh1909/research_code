# Reference-only benchmark implementations

These implementations exist solely to validate the independent benchmark oracles.
They are never used as baseline-generated outputs.

Run the reference-oracle tests to verify each task:

```bash
python -m pytest -q tests/test_reference_oracles.py
```
