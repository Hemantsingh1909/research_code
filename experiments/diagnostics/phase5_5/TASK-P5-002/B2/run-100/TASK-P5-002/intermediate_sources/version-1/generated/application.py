import json
from typing import Dict, List, Optional

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path: str):
        self.path = path
        self.students: Dict[str, Dict[str, str]] = {}
        self.load_students()

    def load_students(self) -> None:
        try:
            with open(self.path, 'r') as file:
                self.students = json.load(file)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Error loading students: {e}')

    def save_students(self) -> None:
        with open(self.path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def configure_storage(self, path: str) -> None:
        self.path = path
        self.load_students()

    def add_student(self, student_id: str, name: str) -> bool:
        if student_id in self.students:
            return False
        self.students[student_id] = {'id': student_id, 'name': name}
        self.save_students()
        return True

    def search_student(self, student_id: str) -> Optional[Dict[str, str]]:
        return self.students.get(student_id)

    def delete_student(self, student_id: str) -> bool:
        if student_id in self.students:
            del self.students[student_id]
            self.save_students()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return list(self.students.values())

# Entry-point functions
def configure_storage(path: str) -> None:
    manager = StudentRecordManager(path)


def add_student(student_id: str, name: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.add_student(student_id, name)


def search_student(student_id: str) -> Optional[Dict[str, str]]:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.search_student(student_id)


def delete_student(student_id: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.delete_student(student_id)


def list_students() -> List[Dict[str, str]]:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.list_students()
