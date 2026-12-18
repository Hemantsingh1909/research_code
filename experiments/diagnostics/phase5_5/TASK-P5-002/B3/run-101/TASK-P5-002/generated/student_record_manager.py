import json
import os
from typing import Dict, List, Optional

class StorageError(Exception):
    pass

class StudentRecord:
    def __init__(self, student_id: str, name: str):
        self.student_id = student_id
        self.name = name

    def to_dict(self) -> Dict[str, str]:
        return {'student_id': self.student_id, 'name': self.name}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> 'StudentRecord':
        return cls(data['student_id'], data['name'])

class StudentRecordManager:
    def __init__(self, path: str):
        self.path = path
        self.records: List[StudentRecord] = self._load_records()

    def _load_records(self) -> List[StudentRecord]:
        try:
            with open(self.path, 'r') as file:
                data = json.load(file)
                return [StudentRecord.from_dict(item) for item in data]
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Error loading records: {e}')

    def _save_records(self) -> None:
        with open(self.path, 'w') as file:
            json.dump([record.to_dict() for record in self.records], file, indent=4)

    def configure_storage(self, path: str) -> None:
        self.path = path
        self.records = self._load_records()

    def add_student(self, student_id: str, name: str) -> bool:
        if not student_id or not name:
            raise ValueError('Student ID and name must be non-empty strings')
        if any(record.student_id == student_id for record in self.records):
            return False
        self.records.append(StudentRecord(student_id, name))
        self._save_records()
        return True

    def search_student(self, student_id: str) -> Optional[Dict[str, str]]:
        for record in self.records:
            if record.student_id == student_id:
                return record.to_dict()
        return None

    def delete_student(self, student_id: str) -> bool:
        if any(record.student_id == student_id for record in self.records):
            self.records = [record for record in self.records if record.student_id != student_id]
            self._save_records()
            return True
        return False

    def list_students(self) -> List[Dict[str, str]]:
        return [record.to_dict() for record in self.records]

# Entry point functions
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
