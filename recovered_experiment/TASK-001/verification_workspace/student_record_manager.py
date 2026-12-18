import json
from typing import List, Dict, Optional

class StudentRecord:
    def __init__(self, student_id: str, name: str):
        self.student_id = student_id
        self.name = name

    def to_dict(self) -> Dict[str, str]:
        return {
            'student_id': self.student_id,
            'name': self.name
        }

    @staticmethod
    def from_dict(data: Dict[str, str]) -> 'StudentRecord':
        return StudentRecord(data['student_id'], data['name'])

class StudentRecordStorage:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.records: List[StudentRecord] = self.load_records()

    def load_records(self) -> List[StudentRecord]:
        try:
            with open(self.file_path, 'r') as file:
                data = json.load(file)
                return [StudentRecord.from_dict(item) for item in data]
        except FileNotFoundError:
            return []

    def save_records(self) -> None:
        with open(self.file_path, 'w') as file:
            json.dump([record.to_dict() for record in self.records], file, indent=4)

    def add_record(self, student_record: StudentRecord) -> None:
        if any(record.student_id == student_record.student_id for record in self.records):
            raise ValueError('Student ID already exists')
        self.records.append(student_record)
        self.save_records()

    def list_records(self) -> List[StudentRecord]:
        return self.records

    def search_record(self, student_id: str) -> Optional[StudentRecord]:
        for record in self.records:
            if record.student_id == student_id:
                return record
        return None

    def delete_record(self, student_id: str) -> None:
        self.records = [record for record in self.records if record.student_id != student_id]
        self.save_records()

class CLIInterface:
    def __init__(self, storage: StudentRecordStorage):
        self.storage = storage

    def add_student(self) -> None:
        student_id = input('Enter student ID: ')
        name = input('Enter student name: ')
        try:
            self.storage.add_record(StudentRecord(student_id, name))
            print('Student added successfully')
        except ValueError as e:
            print(e)

    def list_students(self) -> None:
        records = self.storage.list_records()
        if records:
            for record in records:
                print(f'Student ID: {record.student_id}, Name: {record.name}')
        else:
            print('No students found')

    def search_student(self) -> None:
        student_id = input('Enter student ID to search: ')
        record = self.storage.search_record(student_id)
        if record:
            print(f'Student ID: {record.student_id}, Name: {record.name}')
        else:
            print('Student not found')

    def delete_student(self) -> None:
        student_id = input('Enter student ID to delete: ')
        try:
            self.storage.delete_record(student_id)
            print('Student deleted successfully')
        except ValueError as e:
            print(e)

if __name__ == '__main__':
    storage = StudentRecordStorage('students.json')
    cli = CLIInterface(storage)
    while True:
        print('\nStudent Record Manager\n1. Add Student\n2. List Students\n3. Search Student\n4. Delete Student\n5. Exit\n')
        choice = input('Enter your choice: ')
        if choice == '1':
            cli.add_student()
        elif choice == '2':
            cli.list_students()
        elif choice == '3':
            cli.search_student()
        elif choice == '4':
            cli.delete_student()
        elif choice == '5':
            break
        else:
            print('Invalid choice. Please try again.')
