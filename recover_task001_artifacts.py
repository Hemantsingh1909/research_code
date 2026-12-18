"""Recreate TASK-001 artifacts from the transcript-based recovery record."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent / "recovered_experiment" / "TASK-001"
SOURCE = '''import json
from typing import List, Dict, Optional

class StudentRecord:
    def __init__(self, student_id: str, name: str):
        self.student_id = student_id
        self.name = name

    def to_dict(self) -> Dict[str, str]:
        return {
            'student_id': self.student_id,
            'name': self.name
        }

    @staticmethod
    def from_dict(data: Dict[str, str]) -> 'StudentRecord':
        return StudentRecord(data['student_id'], data['name'])

class StudentRecordStorage:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.records: List[StudentRecord] = self.load_records()

    def load_records(self) -> List[StudentRecord]:
        try:
            with open(self.file_path, 'r') as file:
                data = json.load(file)
                return [StudentRecord.from_dict(item) for item in data]
        except FileNotFoundError:
            return []

    def save_records(self) -> None:
        with open(self.file_path, 'w') as file:
            json.dump([record.to_dict() for record in self.records], file, indent=4)

    def add_record(self, student_record: StudentRecord) -> None:
        if any(record.student_id == student_record.student_id for record in self.records):
            raise ValueError('Student ID already exists')
        self.records.append(student_record)
        self.save_records()

    def list_records(self) -> List[StudentRecord]:
        return self.records

    def search_record(self, student_id: str) -> Optional[StudentRecord]:
        for record in self.records:
            if record.student_id == student_id:
                return record
        return None

    def delete_record(self, student_id: str) -> None:
        self.records = [record for record in self.records if record.student_id != student_id]
        self.save_records()

class CLIInterface:
    def __init__(self, storage: StudentRecordStorage):
        self.storage = storage

    def add_student(self) -> None:
        student_id = input('Enter student ID: ')
        name = input('Enter student name: ')
        try:
            self.storage.add_record(StudentRecord(student_id, name))
            print('Student added successfully')
        except ValueError as e:
            print(e)

    def list_students(self) -> None:
        records = self.storage.list_records()
        if records:
            for record in records:
                print(f'Student ID: {record.student_id}, Name: {record.name}')
        else:
            print('No students found')

    def search_student(self) -> None:
        student_id = input('Enter student ID to search: ')
        record = self.storage.search_record(student_id)
        if record:
            print(f'Student ID: {record.student_id}, Name: {record.name}')
        else:
            print('Student not found')

    def delete_student(self) -> None:
        student_id = input('Enter student ID to delete: ')
        try:
            self.storage.delete_record(student_id)
            print('Student deleted successfully')
        except ValueError as e:
            print(e)

if __name__ == '__main__':
    storage = StudentRecordStorage('students.json')
    cli = CLIInterface(storage)
    while True:
        print('\\nStudent Record Manager\\n1. Add Student\\n2. List Students\\n3. Search Student\\n4. Delete Student\\n5. Exit\\n')
        choice = input('Enter your choice: ')
        if choice == '1':
            cli.add_student()
        elif choice == '2':
            cli.list_students()
        elif choice == '3':
            cli.search_student()
        elif choice == '4':
            cli.delete_student()
        elif choice == '5':
            break
        else:
            print('Invalid choice. Please try again.')
'''

requirements = {
  "task_summary": "Build a command-line student record manager that allows adding, listing, searching, and deleting students. Validate unique student IDs and persist records in a local JSON file.",
  "scope_in": ["Command-line interface for student record management", "Add student functionality", "List students functionality", "Search students functionality", "Delete students functionality", "Validation of unique student IDs", "Persistence of records in a local JSON file"],
  "scope_out": ["Graphical user interface", "Real-time database integration", "Cloud-based storage"],
  "ambiguities": ["Format of the student record", "User interface design", "Error handling and user feedback"],
  "assumptions": ["The local JSON file will be stored on the user's machine", "The student record will include basic information such as name and ID", "The command-line interface will be compatible with common operating systems"],
  "requirements": [
    {"requirement_id":"REQ-001","description":"The system must allow adding a new student record.","rationale":"This is a core functionality of the student record manager.","acceptance_criteria":["The system should prompt the user to enter student details.","The system should validate the uniqueness of the student ID.","The system should add the student record to the local JSON file."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]},
    {"requirement_id":"REQ-002","description":"The system must allow listing all student records.","rationale":"This functionality is essential for users to view all student records.","acceptance_criteria":["The system should display all student records in a readable format.","The system should allow the user to navigate through the list of records."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]},
    {"requirement_id":"REQ-003","description":"The system must allow searching for a student record by student ID.","rationale":"This functionality enables users to quickly find specific student records.","acceptance_criteria":["The system should prompt the user to enter a student ID.","The system should search for the student record with the provided ID.","The system should display the student record if found."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]},
    {"requirement_id":"REQ-004","description":"The system must allow deleting a student record.","rationale":"This functionality is necessary for removing outdated or incorrect records.","acceptance_criteria":["The system should prompt the user to enter a student ID.","The system should search for the student record with the provided ID.","The system should delete the student record if found."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]},
    {"requirement_id":"REQ-005","description":"The system must validate the uniqueness of student IDs.","rationale":"This ensures that no two students have the same ID, preventing data duplication.","acceptance_criteria":["The system should check if the entered student ID already exists in the records.","The system should prompt the user to enter a different ID if the entered ID is already in use."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]},
    {"requirement_id":"REQ-006","description":"The system must persist student records in a local JSON file.","rationale":"This ensures that student records are not lost when the system is closed.","acceptance_criteria":["The system should save all student records to a local JSON file upon exiting.","The system should load all student records from the local JSON file upon starting."],"priority":"high","risk_level":"low","mandatory":True,"assumptions":[]}
  ],
  "clarification_needed": False
}

design = {
  "architecture_summary": "The architecture consists of a single module responsible for managing student records. It includes functionalities for adding, listing, searching, and deleting students, as well as validating unique student IDs and persisting records in a local JSON file.",
  "modules": [{"module_name":"StudentRecordManager","responsibility":"Manages student records, including adding, listing, searching, and deleting students, and validating unique student IDs.","interfaces":["CLIInterface","StudentRecordStorage"],"dependencies":["json"]}],
  "data_models": ["StudentRecord"],
  "public_interfaces": ["CLIInterface"],
  "design_decisions": [
    {"decision":"Use a single module for all functionalities.","rationale":"This simplifies the implementation and reduces the risk of inconsistencies between different modules.","alternatives_considered":["Separate modules for each functionality","Use a microservices architecture"]},
    {"decision":"Use a local JSON file for persistence.","rationale":"This is a simple and reliable solution for local storage.","alternatives_considered":["Real-time database integration","Cloud-based storage"]}
  ],
  "requirement_to_module_mapping": ["REQ-001","REQ-002","REQ-003","REQ-004","REQ-005","REQ-006"],
  "error_handling": ["Display error messages to the user","Log errors for debugging purposes"],
  "testing_strategy": ["Unit tests for individual functions","Integration tests for end-to-end functionality","Manual testing for user interface and edge cases"]
}

code_generation = {
  "implementation_summary": "The implementation consists of a single Python module named `student_record_manager.py` that manages student records. It includes functionalities for adding, listing, searching, and deleting students, as well as validating unique student IDs and persisting records in a local JSON file.",
  "files": [{"path":"src/student_record_manager.py","purpose":"Main module for managing student records","content":"```python\n" + SOURCE + "```"}],
  "implementation_notes": ["The `StudentRecord` class represents a student record with a student ID and name.","The `StudentRecordStorage` class handles the storage and retrieval of student records from a local JSON file.","The `CLIInterface` class provides a command-line interface for interacting with the student record manager.","The `main` block creates an instance of `StudentRecordStorage` and `CLIInterface`, and runs the command-line interface in a loop until the user chooses to exit."],
  "known_limitations": ["The implementation assumes that the local JSON file is stored on the user's machine.","The implementation does not include error handling for file I/O operations.","The implementation does not include user authentication or authorization."]
}

(ROOT / "generated" / "src").mkdir(parents=True, exist_ok=True)
(ROOT / "requirements.json").write_text(json.dumps(requirements, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
(ROOT / "design.json").write_text(json.dumps(design, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
(ROOT / "code_generation.json").write_text(json.dumps(code_generation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
(ROOT / "generated" / "src" / "student_record_manager.py").write_text(SOURCE, encoding="utf-8")
manifest = {
  "task_id": "TASK-001",
  "recovery_status": "reconstructed_from_conversation_transcript",
  "source_of_reconstruction": "User-provided terminal output and code_generation.json content shared in the conversation on 2026-12-16",
  "original_filesystem_copy_available": False,
  "original_experiment_jsonl_recovered": False,
  "original_model_telemetry_available": False,
  "notes": [
    "requirements.json, design.json and code_generation.json are reconstructed from the transcript content.",
    "student_record_manager.py is reconstructed from the source code embedded in the transcript's code_generation.json.",
    "This recovery is intended to preserve the original generated behavior, not to claim byte-for-byte recovery of the deleted files.",
    "Do not treat this recovery manifest as original experiment runtime telemetry."
  ]
}
(ROOT / "recovery_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
with (ROOT / "experiment.jsonl").open("w", encoding="utf-8") as handle:
    handle.write(json.dumps({"event_type":"recovery_record_created","experiment_id":"TASK-001","provider":"unknown_from_recovered_record","original_runtime_log_recovered":False,"provenance":"conversation_transcript_reconstruction"}) + "\n")
print(f"Reconstructed TASK-001 at {ROOT}")
