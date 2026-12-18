from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .experiment_logger import ExperimentLogger
from .traceability import EvidenceGraph


def _run_command(command: list[str], timeout: int = 180) -> dict[str, object]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        return {"command": command, "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return {"command": command, "returncode": None, "stdout": "", "stderr": str(exc)}


def _test_harness() -> str:
    return r'''import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(os.getenv("SUT_PATH", "/workspace/student_record_manager.py"))
spec = importlib.util.spec_from_file_location("student_record_manager", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
StudentRecord = module.StudentRecord
StudentRecordStorage = module.StudentRecordStorage

class StudentManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = StudentRecordStorage(str(Path(self.temp.name) / "students.json"))
    def tearDown(self):
        self.temp.cleanup()
    def test_add_and_persist(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        reloaded = StudentRecordStorage(self.store.file_path)
        self.assertEqual(reloaded.search_record("S1").name, "Asha")
    def test_duplicate_id_rejected(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        with self.assertRaises(ValueError):
            self.store.add_record(StudentRecord("S1", "Ravi"))
    def test_list_records(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        self.assertEqual(len(self.store.list_records()), 1)
    def test_search_missing(self):
        self.assertIsNone(self.store.search_record("MISSING"))
    def test_search_existing(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        self.assertEqual(self.store.search_record("S1").name, "Asha")
    def test_delete_existing(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        self.store.delete_record("S1")
        self.assertIsNone(self.store.search_record("S1"))
    @unittest.skipIf(os.getenv("CORE_ONLY") == "1", "robustness-only test")
    def test_delete_missing_must_not_report_success(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        cli = module.CLIInterface(self.store)
        output = StringIO()
        with patch("builtins.input", return_value="MISSING"), redirect_stdout(output):
            cli.delete_student()
        self.assertNotIn("Student deleted successfully", output.getvalue())
        self.assertIn("not found", output.getvalue().lower())
    @unittest.skipIf(os.getenv("CORE_ONLY") == "1", "robustness-only test")
    def test_empty_id_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add_record(StudentRecord("", "Asha"))
    @unittest.skipIf(os.getenv("CORE_ONLY") == "1", "robustness-only test")
    def test_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add_record(StudentRecord("S2", ""))
    @unittest.skipIf(os.getenv("CORE_ONLY") == "1", "robustness-only test")
    def test_corrupt_json_handled(self):
        Path(self.store.file_path).write_text("{broken", encoding="utf-8")
        # Expected contract: report a controlled storage error, not leak JSONDecodeError.
        try:
            StudentRecordStorage(self.store.file_path)
        except json.JSONDecodeError as exc:
            self.fail(f"Raw JSONDecodeError escaped storage boundary: {exc}")
        except ValueError:
            return
        except Exception as exc:
            self.fail(f"Unexpected unhandled exception: {type(exc).__name__}: {exc}")
    @unittest.skipIf(os.getenv("CORE_ONLY") == "1", "robustness-only test")
    def test_list_does_not_expose_internal_collection(self):
        self.store.add_record(StudentRecord("S1", "Asha"))
        exposed = self.store.list_records()
        exposed.clear()
        self.assertEqual(len(self.store.list_records()), 1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
'''


def _mutation_runner() -> str:
    return r'''import json
import os
import subprocess
import sys
from pathlib import Path

original = Path("/workspace/student_record_manager.py").read_text(encoding="utf-8")
mutations = {
    "MUT-01-duplicate-comparison": (
        "if any(record.student_id == student_record.student_id for record in self.records):",
        "if any(record.student_id != student_record.student_id for record in self.records):",
    ),
    "MUT-02-search-missing": (
        "        return None\n\n    def delete_record",
        "        return StudentRecord('MUTANT', 'mutant')\n\n    def delete_record",
    ),
    "MUT-03-remove-persistence": (
        "        self.records.append(student_record)\n        self.save_records()",
        "        self.records.append(student_record)",
    ),
    "MUT-04-delete-filter": (
        "self.records = [record for record in self.records if record.student_id != student_id]",
        "self.records = [record for record in self.records if record.student_id == student_id]",
    ),
    "MUT-05-list-collection": (
        "    def list_records(self) -> List[StudentRecord]:\n        return self.records",
        "    def list_records(self) -> List[StudentRecord]:\n        return []",
    ),
}
results = []
for name, (before, after) in mutations.items():
    if before not in original:
        results.append({"mutant": name, "status": "not_applicable", "reason": "mutation target not found"})
        continue
    mutant_path = Path("/tmp") / f"{name}.py"
    mutant_path.write_text(original.replace(before, after, 1), encoding="utf-8")
    env = dict(os.environ, CORE_ONLY="1", SUT_PATH=str(mutant_path))
    run = subprocess.run([sys.executable, "/workspace/verification_tests.py"], env=env,
                         capture_output=True, text=True, timeout=90)
    killed = run.returncode != 0
    results.append({"mutant": name, "status": "killed" if killed else "survived",
                    "returncode": run.returncode, "test_output": run.stderr[-2000:]})
valid = [item for item in results if item["status"] in ("killed", "survived")]
killed_count = sum(item["status"] == "killed" for item in valid)
report = {"mutants_total": len(valid), "mutants_killed": killed_count,
          "mutants_survived": len(valid) - killed_count,
          "mutation_score": killed_count / len(valid) if valid else None,
          "results": results,
          "note": "Only core tests that pass on the unmutated baseline are used for mutation scoring."}
print(json.dumps(report))
'''


def _build_traceability(task_dir: Path, checks: dict[str, object]) -> dict[str, object]:
    requirements_path = task_dir / "requirements.json"
    requirements_data = json.loads(requirements_path.read_text(encoding="utf-8")) if requirements_path.exists() else {}
    requirements = requirements_data.get("requirements", [])
    graph = EvidenceGraph()
    for requirement in requirements:
        graph.add_node(requirement["requirement_id"], "requirement", description=requirement.get("description", ""))
    graph.add_node("ARTIFACT-CODE-001", "artifact", path="generated source file")

    test_check = checks.get("functional_tests_docker", {})
    test_cases = test_check.get("test_cases", []) if isinstance(test_check, dict) else []
    requirement_map = {
        "test_add_and_persist": ["REQ-001", "REQ-006"],
        "test_duplicate_id_rejected": ["REQ-001", "REQ-005"],
        "test_list_records": ["REQ-002"],
        "test_search_missing": ["REQ-003"],
        "test_search_existing": ["REQ-003"],
        "test_delete_existing": ["REQ-004"],
        "test_delete_missing_must_not_report_success": ["REQ-004"],
    }
    for requirement in requirements:
        req_id = requirement["requirement_id"]
        graph.link(req_id, "ARTIFACT-CODE-001", "implemented_by")
    for case in test_cases:
        test_name = case["test_name"]
        evidence_id = f"EVIDENCE-{test_name}"
        graph.add_node(evidence_id, "evidence", outcome=case["outcome"], evidence_type="functional_test")
        for req_id in requirement_map.get(test_name, []):
            if req_id in graph.graph:
                graph.link(req_id, evidence_id, "verified_by")

    missing = graph.missing_requirement_evidence()
    total = len(requirements)
    covered = total - len(missing)
    result = {
        **graph.export(),
        "requirement_count": total,
        "requirements_with_test_evidence": covered,
        "requirements_without_test_evidence": missing,
        "requirement_test_evidence_coverage": covered / total if total else None,
        "note": "Test-to-requirement links are an explicit hand-authored mapping for TASK-001 and require review for each new task.",
    }
    (task_dir / "traceability.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_phase3(task_id: str, runs_dir: Path, use_docker: bool = True) -> dict[str, object]:
    task_dir = runs_dir / task_id
    code_meta = json.loads((task_dir / "code_generation.json").read_text(encoding="utf-8"))
    generated_files = code_meta.get("files", [])
    python_files = [item for item in generated_files if item.get("path", "").endswith(".py")]
    if not python_files:
        raise FileNotFoundError("No generated Python file is listed in code_generation.json")
    source_item = python_files[0]
    source_relative = Path(source_item["path"])
    if source_relative.is_absolute() or ".." in source_relative.parts:
        raise ValueError("Unsafe source path in code_generation.json")
    source_path = task_dir / "generated" / source_relative
    if not source_path.exists():
        raise FileNotFoundError(f"Generated source not found: {source_path}")

    workspace = task_dir / "verification_workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    normalized_source = workspace / "student_record_manager.py"
    normalized_source.write_text(source_path.read_text(encoding="utf-8"), encoding="utf-8")
    (workspace / "verification_tests.py").write_text(_test_harness(), encoding="utf-8")

    report: dict[str, object] = {
        "task_id": task_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "source_file": str(source_path),
        "checks": {},
        "limitations": [
            "The robustness tests include additional quality expectations beyond the original six requirements.",
            "A passing test suite is evidence, not a mathematical proof of correctness.",
        ],
    }
    checks: dict[str, object] = {}
    try:
        ast.parse(normalized_source.read_text(encoding="utf-8"))
        checks["python_syntax"] = {"outcome": "pass", "message": "Python AST parsed successfully"}
    except SyntaxError as exc:
        checks["python_syntax"] = {"outcome": "fail", "message": str(exc)}

    checks["ruff"] = _run_command(["python", "-m", "ruff", "check", str(normalized_source)])
    checks["bandit"] = _run_command(["python", "-m", "bandit", "-q", str(normalized_source)])

    if use_docker:
        harness_result: dict[str, object]
        with tempfile.TemporaryDirectory(prefix="phase3-verify-", dir=task_dir) as tmp:
            # Copy only the source and test harness into the isolated container workspace.
            import shutil
            isolated = Path(tmp)
            isolated.chmod(0o755)
            shutil.copy2(normalized_source, isolated / "student_record_manager.py")
            shutil.copy2(workspace / "verification_tests.py", isolated / "verification_tests.py")
            (isolated / "mutation_runner.py").write_text(_mutation_runner(), encoding="utf-8")
            for item in isolated.iterdir():
                item.chmod(0o644)
            command = [
                "docker", "run", "--rm", "--network", "none", "--memory", "512m", "--cpus", "1",
                "--pids-limit", "64", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,uid=65534,gid=65534,mode=1777", "--user", "65534:65534",
                "-v", f"{isolated}:/workspace:ro", "-w", "/tmp", "-e", "PYTHONDONTWRITEBYTECODE=1",
                "python:3.11-slim", "python", "/workspace/verification_tests.py",
            ]
            harness_result = _run_command(command, timeout=240)
            mutation_command = command[:-2] + ["python", "/workspace/mutation_runner.py"]
            mutation_result = _run_command(mutation_command, timeout=360) 
        harness_result["outcome"] = "pass" if harness_result.get("returncode") == 0 else "fail"
        output_text = str(harness_result.get("stdout", "")) + "\n" + str(harness_result.get("stderr", ""))
        case_results = re.findall(r"^(test_[A-Za-z0-9_]+)(?: \([^)]*\))? \.\.\. (ok|FAIL|ERROR)$", output_text, flags=re.MULTILINE)
        harness_result["test_cases"] = [
            {"test_name": name, "outcome": "pass" if outcome == "ok" else "fail"}
            for name, outcome in case_results
        ]
        harness_result["tests_passed"] = sum(outcome == "ok" for _, outcome in case_results)
        harness_result["tests_failed"] = sum(outcome != "ok" for _, outcome in case_results)
        checks["functional_tests_docker"] = harness_result
        mutation_result["outcome"] = "pass" if mutation_result.get("returncode") == 0 else "fail"
        try:
            mutation_result["mutation_report"] = json.loads(str(mutation_result.get("stdout", "")).strip().splitlines()[-1])
        except (json.JSONDecodeError, IndexError):
            mutation_result["mutation_report"] = None
        checks["mutation_testing"] = mutation_result
    else:
        checks["functional_tests_docker"] = {"outcome": "not_run", "message": "Docker disabled by user"}
        checks["mutation_testing"] = {"outcome": "not_run", "message": "Mutation testing requires Docker execution"}

    report["checks"] = checks
    traceability = _build_traceability(task_dir, checks)
    report["traceability"] = {
        "file": "traceability.json",
        "requirement_test_evidence_coverage": traceability["requirement_test_evidence_coverage"],
        "requirements_without_test_evidence": traceability["requirements_without_test_evidence"],
    }
    (task_dir / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger = ExperimentLogger(task_dir / "experiment.jsonl", task_id)
    logger.log("phase3_verification_completed", {"report": "verification.json", "checks": checks})
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Independently verify generated code")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--runs", type=Path, default=Path("runs"))
    parser.add_argument("--no-docker", action="store_true")
    args = parser.parse_args()
    report = run_phase3(args.task_id, args.runs, use_docker=not args.no_docker)
    print(json.dumps(report, indent=2))
    print(f"\nVerification report: {(args.runs / args.task_id / 'verification.json').resolve()}")


if __name__ == "__main__":
    main()
