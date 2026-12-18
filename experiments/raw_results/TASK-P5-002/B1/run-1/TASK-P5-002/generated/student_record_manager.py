class StorageError(Exception):
    pass

class StudentRecordManager:
    def __init__(self, file_path='students.json'):
        self.file_path = file_path
        self.students = self._load_students()

    def _load_students(self):
        try:
            with open(self.file_path, 'r') as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            raise StorageError(f'Error loading students: {e}')

    def _save_students(self):
        with open(self.file_path, 'w') as file:
            json.dump(self.students, file, indent=4)

    def add_student(self, student_id, name):
        if student_id in self.students:
            return False
        self.students[student_id] = {'name': name}
        self._save_students()
        return True

    def search_student(self, student_id):
        return self.students.get(student_id)

    def delete_student(self, student_id):
        if student_id not in self.students:
            return False
        del self.students[student_id]
        self._save_students()
        return True

    def list_students(self):
        return self.students.copy()
