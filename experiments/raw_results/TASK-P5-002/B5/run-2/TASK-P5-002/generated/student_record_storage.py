import json

class StudentRecordStorageError(Exception):
    pass

class InvalidStudentRecordError(Exception):
    pass

class StudentRecordStorage:
    def __init__(self, storage_path):
        self.storage_path = storage_path

    def load_records(self):
        try:
            with open(self.storage_path, 'r') as file:
                records = json.load(file)
                if not isinstance(records, dict):
                    raise StudentRecordStorageError('Invalid storage format')
                return records
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError:
            raise StudentRecordStorageError('Corrupted storage file')

    def save_records(self, records):
        try:
            with open(self.storage_path, 'w') as file:
                json.dump(records, file, indent=4)
        except IOError:
            raise StudentRecordStorageError('Failed to save records')

    def is_valid_record(self, record):
        return isinstance(record, dict) and 'id' in record and 'name' in record and isinstance(record['id'], str) and isinstance(record['name'], str)
