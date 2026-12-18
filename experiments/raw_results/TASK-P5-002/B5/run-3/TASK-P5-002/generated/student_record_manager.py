from student_record_storage import StudentRecordStorage

class StudentRecordManager:
    def __init__(self, file_path):
        self.storage = StudentRecordStorage(file_path)
        self.records = self.storage.load_records()

    def add_student(self, student_id, name):
        if student_id in self.records:
            return False
        self.records[student_id] = {'id': student_id, 'name': name}
        self.storage.save_records(self.records)
        return True

    def search_student(self, student_id):
        return self.records.get(student_id)

    def delete_student(self, student_id):
        if student_id in self.records:
            del self.records[student_id]
            self.storage.save_records(self.records)
            return True
        return False

    def list_students(self):
        return list(self.records.values())
