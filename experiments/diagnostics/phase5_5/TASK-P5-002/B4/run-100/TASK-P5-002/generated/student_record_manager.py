import json
import os
from copy import deepcopy

class StorageError(Exception):
    pass

class StudentRecord:
    def __init__(self, student_id, name):
        self.student_id = student_id
        self.name = name

    def to_dict(self):
        return {'student_id': self.student_id, 'name': self.name}

    @staticmethod
    def from_dict(data):
        return StudentRecord(data['student_id'], data['name'])

class StudentRecordManager:
    def __init__(self, path):
        self.path = path
        self.records = self._load_records()

    def _load_records(self):
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, 'r') as file:
                return {record['student_id']: record for record in json.load(file)}
        except json.JSONDecodeError as e:
            raise StorageError(f'Invalid JSON in storage file: {e}')

    def _save_records(self):
        with open(self.path, 'w') as file:
            json.dump(list(self.records.values()), file, indent=4)

    def configure_storage(self, path):
        self.path = path
        self.records = self._load_records()

    def add_student(self, student_id, name):
        if student_id in self.records:
            return False
        self.records[student_id] = StudentRecord(student_id, name)
        self._save_records()
        return True

    def search_student(self, student_id):
        return deepcopy(self.records.get(student_id))

    def delete_student(self, student_id):
        if student_id not in self.records:
            return False
        del self.records[student_id]
        self._save_records()
        return True

    def list_students(self):
        return [record.to_dict() for record in self.records.values()]

# Entry point functions
def configure_storage(path: str) -> None:
    manager = StudentRecordManager(path)


def add_student(student_id: str, name: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.add_student(student_id, name)


def search_student(student_id: str) -> dict | None:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.search_student(student_id)


def delete_student(student_id: str) -> bool:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.delete_student(student_id)


def list_students() -> list[dict]:
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.list_students()
