from student_record_storage import StudentRecordStorage, StudentRecordStorageError, InvalidStudentRecordError

class StudentRecordManager:
    def __init__(self, storage_path):
        self.storage = StudentRecordStorage(storage_path)
        self.records = self.storage.load_records()

    def add_student(self, student_id, name):
        if not self.storage.is_valid_record({'id': student_id, 'name': name}):
            raise InvalidStudentRecordError('Invalid student record')
        if student_id in self.records:
            raise ValueError('Duplicate student ID')
        self.records[student_id] = name
        self.storage.save_records(self.records)

    def get_student(self, student_id):
        return self.records.get(student_id, None)

    def delete_student(self, student_id):
        if student_id in self.records:
            del self.records[student_id]
            self.storage.save_records(self.records)
            return True
        return False

    def list_students(self):
        return self.records.copy()
