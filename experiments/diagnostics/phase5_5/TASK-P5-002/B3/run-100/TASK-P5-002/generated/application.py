import json
import os

class StorageError(Exception):
    pass

class StudentRecord:
    def __init__(self, student_id, name):
        self.student_id = student_id
        self.name = name

    def to_dict(self):
        return {
            'student_id': self.student_id,
            'name': self.name
        }

    @staticmethod
    def from_dict(data):
        return StudentRecord(data['student_id'], data['name'])

student_records = {}
storage_path = None


def configure_storage(path: str) -> None:
    global storage_path
    storage_path = path
    if not os.path.exists(storage_path):
        with open(storage_path, 'w') as f:
            json.dump([], f)


def add_student(student_id: str, name: str) -> bool:
    if not student_id or not name:
        raise ValueError('Student ID and name must be non-empty strings')
    if student_id in student_records:
        return False
    student_records[student_id] = StudentRecord(student_id, name)
    save_records()
    return True


def search_student(student_id: str) -> dict | None:
    if student_id not in student_records:
        return None
    return student_records[student_id].to_dict()


def delete_student(student_id: str) -> bool:
    if student_id not in student_records:
        return False
    del student_records[student_id]
    save_records()
    return True


def list_students() -> list[dict]:
    return [record.to_dict() for record in student_records.values()]


def load_records() -> None:
    global student_records
    try:
        with open(storage_path, 'r') as f:
            records = json.load(f)
            student_records = {record['student_id']: StudentRecord.from_dict(record) for record in records}
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise StorageError('Corrupted storage') from e


def save_records() -> None:
    with open(storage_path, 'w') as f:
        json.dump([record.to_dict() for record in student_records.values()], f)


# Load records on module import
load_records()
