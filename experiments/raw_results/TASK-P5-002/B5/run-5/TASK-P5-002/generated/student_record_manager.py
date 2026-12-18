from student_record_storage import StudentRecordStorage
from student_record import StudentRecord, StudentRecordManagerError

class StudentRecordManager:
    def __init__(self, storage_path):
        self.storage = StudentRecordStorage(storage_path)
        self.records = self.storage.load_records()

    def add_student(self, student_id, name):
        if student_id in self.records:
            raise StudentRecordManagerError('Duplicate student ID')
        student = StudentRecord(student_id, name)
        self.records[student_id] = student
        self.storage.save_records(self.records)
        return True

    def search_student(self, student_id):
        return self.records.get(student_id)

    def delete_student(self, student_id):
        if student_id not in self.records:
            return False
        del self.records[student_id]
        self.storage.save_records(self.records)
        return True

    def list_students(self):
        return [record.to_dict() for record in self.records.values()]

class StudentRecordManagerError(Exception):
    pass
