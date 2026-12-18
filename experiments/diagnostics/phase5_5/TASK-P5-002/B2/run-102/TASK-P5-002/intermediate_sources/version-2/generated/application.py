from typing import List, Dict, Optional
import json
import os

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path: str):
        self.path = path
        self.students = self._load_students()

    def _load_students(self) -> List[Dict[str, str]]:
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, 'r') as file:
                return json.load(file)
        except json.JSONDecodeError:
            raise StorageError('Corrupted storage')

    def _save_students(self) -> None:
        with open(self.path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def configure_storage(self, path: str) -> None:
        self.path = path
        self.students = self._load_students()

    def add_student(self, student_id: str, name: str) -> bool:
        if student_id in (student['student_id'] for student in self.students):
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
        student = next((student for student in self.students if student['student_id'] == student_id), None)
        if student:
            self.students.remove(student)
            self._save_students()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return self.students.copy()

# Entry point functions
def configure_storage(path: str) -> None:
    global manager
    manager = StudentRecordManager(path)

def add_student(student_id: str, name: str) -> bool:
    return manager.add_student(student_id, name)

def search_student(student_id: str) -> Optional[Dict[str, str]]:
    return manager.search_student(student_id)

def delete_student(student_id: str) -> bool:
    return manager.delete_student(student_id)

def list_students() -> List[Dict[str, str]]:
    return manager.list_students()
