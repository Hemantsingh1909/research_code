import json
from typing import List, Dict
from config import get_storage_path

StudentRecord = Dict[str, str]

class StorageError(Exception):
    pass

def load_students() -> List[StudentRecord]:
    try:
        with open(get_storage_path(), 'r') as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        raise StorageError(f'Invalid JSON: {e}')


def save_students(students: List[StudentRecord]) -> None:
    with open(get_storage_path(), 'w') as file:
        json.dump(students, file, indent=4)


def validate_student(student: StudentRecord) -> bool:
    return 'student_id' in student and 'name' in student
