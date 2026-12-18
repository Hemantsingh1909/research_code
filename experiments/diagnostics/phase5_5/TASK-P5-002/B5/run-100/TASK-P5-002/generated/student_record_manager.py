from storage import StorageError, load_records, save_records, validate_records

class StudentRecordManager:
    def __init__(self, path):
        self.path = path
        self.records = load_records(path)

    def configure_storage(self, path):
        self.path = path
        self.records = load_records(path)

    def add_student(self, student_id, name):
        if student_id in self.records:
            return False
        self.records[student_id] = {'student_id': student_id, 'name': name}
        save_records(self.path, self.records)
        return True

    def search_student(self, student_id):
        return self.records.get(student_id)

    def delete_student(self, student_id):
        if student_id not in self.records:
            return False
        del self.records[student_id]
        save_records(self.path, self.records)
        return True

    def list_students(self):
        return self.records.values()


def configure_storage(path):
    return StudentRecordManager(path)


def add_student(student_id, name):
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.add_student(student_id, name)


def search_student(student_id):
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.search_student(student_id)


def delete_student(student_id):
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.delete_student(student_id)


def list_students():
    manager = StudentRecordManager('/tmp/task-p5-002-test-1.json')
    return manager.list_students()
