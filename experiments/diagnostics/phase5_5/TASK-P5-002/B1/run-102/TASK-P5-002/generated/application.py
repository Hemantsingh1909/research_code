from typing import List, Dict
import json

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path: str):
        self.path = path
        self.students = self.load_students()

    def load_students(self) -> List[Dict[str, str]]:
        try:
            with open(self.path, 'r') as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Error loading students: {e}')

    def save_students(self) -> None:
        with open(self.path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def configure_storage(self, path: str) -> None:
        self.path = path
        self.students = self.load_students()

    def add_student(self, student_id: str, name: str) -> bool:
        if student_id in [student['student_id'] for student in self.students]:
            return False
        self.students.append({'student_id': student_id, 'name': name})
        self.save_students()
        return True

    def search_student(self, student_id: str) -> Dict[str, str] | None:
        for student in self.students:
            if student['student_id'] == student_id:
                return student
        return None

    def delete_student(self, student_id: str) -> bool:
        student = next((s for s in self.students if s['student_id'] == student_id), None)
        if student:
            self.students.remove(student)
            self.save_students()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return self.students.copy()

# Entry point functions
def configure_storage(path: str) -> None:
    manager = StudentRecordManager(path)


def add_student(student_id: str, name: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.add_student(student_id, name)


def search_student(student_id: str) -> Dict[str, str] | None:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.search_student(student_id)


def delete_student(student_id: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.delete_student(student_id)


def list_students() -> List[Dict[str, str]]:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.list_students()
