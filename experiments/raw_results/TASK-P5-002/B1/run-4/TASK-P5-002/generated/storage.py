import json
import os
from typing import Dict, List, Optional

class StorageError(Exception):
    pass

class StudentStorage:
    def __init__(self, file_path: str = 'students.json'):
        self.file_path = file_path
        self._load()

    def _load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as file:
                    self.students = json.load(file)
            except json.JSONDecodeError:
                raise StorageError('Corrupted JSON file')
        else:
            self.students = {}

    def _save(self):
        with open(self.file_path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def add_student(self, student_id: str, name: str) -> bool:
        if student_id in self.students:
            return False
        self.students[student_id] = {'id': student_id, 'name': name}
        self._save()
        return True

    def search_student(self, student_id: str) -> Optional[Dict[str, str]]:
        return self.students.get(student_id)

    def delete_student(self, student_id: str) -> bool:
        if student_id in self.students:
            del self.students[student_id]
            self._save()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return list(self.students.values())
