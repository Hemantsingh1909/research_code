from json_handler import load_students, save_students, validate_student_record

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path):
        self.path = path
        self.students = load_students(path)

    def configure_storage(self, path):
        self.path = path
        self.students = load_students(path)

    def add_student(self, student_id, name):
        if not validate_student_record(student_id, name):
            raise ValueError('Invalid student record')
        if student_id in self.students:
            return False
        self.students[student_id] = {'student_id': student_id, 'name': name}
        save_students(self.path, self.students)
        return True

    def search_student(self, student_id):
        return self.students.get(student_id)

    def delete_student(self, student_id):
        if student_id not in self.students:
            return False
        del self.students[student_id]
        save_students(self.path, self.students)
        return True

    def list_students(self):
        return list(self.students.values())

# Entry point functions
def configure_storage(path):
    manager = StudentRecordManager(path)
    return manager

def add_student(student_id, name):
    manager = configure_storage('/tmp/task-p5-002-test-1.json')
    return manager.add_student(student_id, name)

def search_student(student_id):
    manager = configure_storage('/tmp/task-p5-002-test-1.json')
    return manager.search_student(student_id)

def delete_student(student_id):
    manager = configure_storage('/tmp/task-p5-002-test-1.json')
    return manager.delete_student(student_id)

def list_students():
    manager = configure_storage('/tmp/task-p5-002-test-1.json')
    return manager.list_students()
