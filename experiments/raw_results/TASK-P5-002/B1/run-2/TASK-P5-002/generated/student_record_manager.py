import json
import os

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, file_path='students.json'):
        self.file_path = file_path
        self.students = self._load_students()

    def _load_students(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as file:
                    return json.load(file)
            except json.JSONDecodeError:
                raise StorageError('Invalid JSON in storage file')
        return {}

    def _save_students(self):
        with open(self.file_path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def add_student(self, student_id, name):
        if student_id in self.students:
            return False
        self.students[student_id] = {'name': name}
        self._save_students()
        return True

    def search_student(self, student_id):
        return self.students.get(student_id)

    def delete_student(self, student_id):
        if student_id in self.students:
            del self.students[student_id]
            self._save_students()
            return True
        return False

    def list_students(self):
        return self.students.copy()
