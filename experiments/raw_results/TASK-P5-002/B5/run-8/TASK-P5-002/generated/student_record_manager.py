from storage_handler import StorageHandler
from error_handler import StorageError, JSONDecodeError

class StudentRecordManager:
    def __init__(self, storage_path):
        self.storage_path = storage_path
        self.storage_handler = StorageHandler(storage_path)

    def configure_storage(self, path):
        self.storage_path = path
        self.storage_handler = StorageHandler(path)

    def add_student(self, student_id, name):
        if not self.storage_handler.is_valid_id(student_id):
            raise ValueError('Invalid student ID')
        if not self.storage_handler.is_valid_name(name):
            raise ValueError('Invalid student name')
        if self.storage_handler.exists(student_id):
            return False
        self.storage_handler.add_record(student_id, name)
        return True

    def search_student(self, student_id):
        return self.storage_handler.get_record(student_id)

    def delete_student(self, student_id):
        return self.storage_handler.delete_record(student_id)

    def list_students(self):
        return self.storage_handler.list_records()

# Public interface
configure_storage = StudentRecordManager.configure_storage
add_student = StudentRecordManager.add_student
search_student = StudentRecordManager.search_student
delete_student = StudentRecordManager.delete_student
list_students = StudentRecordManager.list_students
