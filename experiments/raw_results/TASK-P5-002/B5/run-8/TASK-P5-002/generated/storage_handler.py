import json
import os
from error_handler import StorageError, JSONDecodeError

class StorageHandler:
    def __init__(self, storage_path):
        self.storage_path = storage_path

    def is_valid_id(self, student_id):
        return isinstance(student_id, str)

    def is_valid_name(self, name):
        return isinstance(name, str)

    def exists(self, student_id):
        records = self.read_records()
        return student_id in records

    def add_record(self, student_id, name):
        records = self.read_records()
        records[student_id] = name
        self.write_records(records)

    def get_record(self, student_id):
        records = self.read_records()
        return records.get(student_id)

    def delete_record(self, student_id):
        records = self.read_records()
        if student_id in records:
            del records[student_id]
            self.write_records(records)
            return True
        return False

    def list_records(self):
        return list(self.read_records().values())

    def read_records(self):
        try:
            with open(self.storage_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
        except JSONDecodeError as e:
            raise StorageError('Invalid JSON in storage file') from e

    def write_records(self, records):
        with open(self.storage_path, 'w') as f:
            json.dump(records, f, indent=4)

# Error handling
class StorageError(Exception):
    pass

class JSONDecodeError(Exception):
    pass
