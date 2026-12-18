import json

class StorageError(Exception):
    pass


def load_records(path):
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise StorageError(f'Invalid storage: {e}')


def save_records(path, records):
    with open(path, 'w') as f:
        json.dump(records, f, indent=4)


def validate_records(records):
    for record in records.values():
        if not isinstance(record, dict) or 'student_id' not in record or 'name' not in record:
            raise StorageError('Invalid record format')
