import json

class StorageError(Exception):
    pass

class InvalidStudentRecordError(Exception):
    pass

class StudentRecordStorage:
    def __init__(self, file_path):
        self.file_path = file_path

    def load_records(self):
        try:
            with open(self.file_path, 'r') as file:
                records = json.load(file)
                self.validate_records(records)
                return records
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Error loading records: {e}')

    def save_records(self, records):
        try:
            with open(self.file_path, 'w') as file:
                json.dump(records, file, indent=4)
        except Exception as e:
            raise StorageError(f'Error saving records: {e}')

    def validate_records(self, records):
        for record in records.values():
            if not isinstance(record, dict) or 'id' not in record or 'name' not in record:
                raise InvalidStudentRecordError('Invalid student record format')
