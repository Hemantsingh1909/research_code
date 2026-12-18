from storage import StudentStorage

student_storage = StudentStorage()

def add_student(student_id: str, name: str) -> bool:
    return student_storage.add_student(student_id, name)

def search_student(student_id: str) -> dict | None:
    return student_storage.search_student(student_id)

def delete_student(student_id: str) -> bool:
    return student_storage.delete_student(student_id)

def list_students() -> list[dict]:
    return student_storage.list_students()
