import json
import os

class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, path):
        self.path = path
        self.students = self._load_students()

    def _load_students(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, 'r') as file:
                    return json.load(file)
            except json.JSONDecodeError:
                raise StorageError('Invalid JSON in storage file')
        return {}

    def _save_students(self):
        with open(self.path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def configure_storage(self, path):
        self.path = path
        self.students = self._load_students()

    def add_student(self, student_id, name):
        if student_id in self.students:
            return False
        self.students[student_id] = {'student_id': student_id, 'name': name}
        self._save_students()
        return True

    def search_student(self, student_id):
        return self.students.get(student_id)

    def delete_student(self, student_id):
        if student_id in self.students:
            del self.students[student_id]
            self._save_students()
            return True
        return False

    def list_students(self):
        return self.students.copy()

# Entry point for the application
def configure_storage(path):
    manager = StudentRecordManager(path)
    return manager

# Example usage
if __name__ == '__main__':
    manager = configure_storage('/tmp/task-p5-002-test-1.json')
    manager.add_student('S1', 'Ada')
    print(manager.search_student('S1'))
    print(manager.delete_student('S1'))
    print(manager.list_students())
