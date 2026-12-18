import json
from typing import Dict, List, Optional

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path: str):
        self.path = path
        self.students: List[Dict[str, str]] = self._load_students()

    def _load_students(self) -> List[Dict[str, str]]:
        try:
            with open(self.path, 'r') as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Corrupted storage: {e}')

    def _save_students(self) -> None:
        with open(self.path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def configure_storage(self, path: str) -> None:
        self.path = path
        self.students = self._load_students()

    def add_student(self, student_id: str, name: str) -> bool:
        if any(student['student_id'] == student_id for student in self.students):
            return False
        self.students.append({'student_id': student_id, 'name': name})
        self._save_students()
        return True

    def search_student(self, student_id: str) -> Optional[Dict[str, str]]:
        for student in self.students:
            if student['student_id'] == student_id:
                return student
        return None

    def delete_student(self, student_id: str) -> bool:
        student = next((s for s in self.students if s['student_id'] == student_id), None)
        if student:
            self.students.remove(student)
            self._save_students()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return self.students.copy()

# Entry-point functions
manager = StudentRecordManager('/tmp/task-p5-002.json')

def configure_storage(path: str) -> None:
    manager.configure_storage(path)

def add_student(student_id: str, name: str) -> bool:
    return manager.add_student(student_id, name)

def search_student(student_id: str) -> Optional[Dict[str, str]]:
    return manager.search_student(student_id)

def delete_student(student_id: str) -> bool:
    return manager.delete_student(student_id)

def list_students() -> List[Dict[str, str]]:
    return manager.list_students()
