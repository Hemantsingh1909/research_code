import json
from student_record import StudentRecord, StudentRecordManagerError

class StorageError(Exception):
    pass

class StudentRecordStorage:
    def __init__(self, storage_path):
        self.storage_path = storage_path

    def load_records(self):
        try:
            with open(self.storage_path, 'r') as file:
                records = json.load(file)
                self.validate_records(records)
                return {record['student_id']: StudentRecord(**record) for record in records}
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError('Invalid storage') from e

    def save_records(self, records):
        try:
            with open(self.storage_path, 'w') as file:
                json.dump([record.to_dict() for record in records.values()], file, indent=4)
        except Exception as e:
            raise StorageError('Failed to save records') from e

    def validate_records(self, records):
        if not isinstance(records, dict):
            raise StorageError('Invalid storage format')
        for record in records.values():
            if not isinstance(record, dict) or 'student_id' not in record or 'name' not in record:
                raise StorageError('Invalid student record')

class StudentRecord:
    def __init__(self, student_id, name):
        self.student_id = student_id
        self.name = name

    def to_dict(self):
        return {'student_id': self.student_id, 'name': self.name}
