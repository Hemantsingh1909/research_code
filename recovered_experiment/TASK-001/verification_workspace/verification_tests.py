import importlib.util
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
