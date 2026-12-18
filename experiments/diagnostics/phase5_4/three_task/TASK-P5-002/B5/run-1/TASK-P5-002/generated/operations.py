from typing import List, Dict
from storage import load_students, save_students, validate_student, StorageError

StudentRecord = Dict[str, str]

students: List[StudentRecord] = []


def add_student(student_id: str, name: str) -> bool:
    if not validate_student({'student_id': student_id, 'name': name}):
        return False
    if any(student['student_id'] == student_id for student in students):
        return False
    students.append({'student_id': student_id, 'name': name})
    save_students(students)
    return True


def search_student(student_id: str) -> Dict[str, str] | None:
    for student in students:
        if student['student_id'] == student_id:
            return student
    return None


def delete_student(student_id: str) -> bool:
    global students
    students = [student for student in students if student['student_id'] != student_id]
    save_students(students)
    return True


def list_students() -> List[Dict[str, str]]:
    return students.copy()
