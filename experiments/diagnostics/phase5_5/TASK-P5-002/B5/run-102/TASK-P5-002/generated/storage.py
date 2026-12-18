import json
from config import storage_path
from errors import StorageError

def read_storage() -> list[dict]:
    global storage_path
    try:
        with open(storage_path, 'r') as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise StorageError(f'Error reading storage: {e}')

def write_storage(data: list[dict]) -> None:
    global storage_path
    try:
        with open(storage_path, 'w') as file:
            json.dump(data, file, indent=4)
    except Exception as e:
        raise StorageError(f'Error writing storage: {e}')
