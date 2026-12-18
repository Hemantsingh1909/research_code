from config import storage_path
from storage import read_storage, write_storage
from errors import StorageError

students = []

def add_student(student_id: str, name: str) -> bool:
    global students
    if not student_id or not name:
        raise ValueError('Student ID and name must be provided')
    if any(student['student_id'] == student_id for student in students):
        return False
    students.append({'student_id': student_id, 'name': name})
    write_storage(students)
    return True

def search_student(student_id: str) -> dict | None:
    global students
    return next((student for student in students if student['student_id'] == student_id), None)

def delete_student(student_id: str) -> bool:
    global students
    student = search_student(student_id)
    if student:
        students.remove(student)
        write_storage(students)
        return True
    return False

def list_students() -> list[dict]:
    return students.copy()
