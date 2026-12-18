import json
import os
from storage import read_records, write_records
from errors import StorageError

STORAGE_PATH = None
STUDENT_RECORDS = []


def configure_storage(path: str) -> None:
    global STORAGE_PATH
    STORAGE_PATH = path
    try:
        global STUDENT_RECORDS
        STUDENT_RECORDS = read_records(path)
    except json.JSONDecodeError:
        raise StorageError('Corrupted storage')


def add_student(student_id: str, name: str) -> bool:
    if not student_id or not name:
        raise ValueError('Invalid student ID or name')
    if any(record['student_id'] == student_id for record in STUDENT_RECORDS):
        return False
    STUDENT_RECORDS.append({'student_id': student_id, 'name': name})
    write_records(STORAGE_PATH, STUDENT_RECORDS)
    return True


def search_student(student_id: str) -> dict | None:
    return next((record for record in STUDENT_RECORDS if record['student_id'] == student_id), None)


def delete_student(student_id: str) -> bool:
    global STUDENT_RECORDS
    student_record = search_student(student_id)
    if student_record:
        STUDENT_RECORDS.remove(student_record)
        write_records(STORAGE_PATH, STUDENT_RECORDS)
        return True
    return False


def list_students() -> list[dict]:
    return STUDENT_RECORDS.copy()
