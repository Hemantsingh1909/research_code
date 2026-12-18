from typing import List
from student_record import StudentRecord
from file_handler import FileHandler
from json_handler import JSONHandler
from storage_error import StorageError

class StudentRecordManager:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_handler = FileHandler(file_path)
        self.json_handler = JSONHandler(file_path)
        self.records = self.json_handler.load_records()

    def add_record(self, record: StudentRecord) -> bool:
        if any(r.id == record.id for r in self.records):
            return False
        self.records.append(record)
        self.json_handler.save_records(self.records)
        return True

    def search_record(self, id: str) -> StudentRecord:
        for record in self.records:
            if record.id == id:
                return record
        raise ValueError('Record not found')

    def delete_record(self, id: str) -> bool:
        try:
            self.records.remove(self.search_record(id))
            self.json_handler.save_records(self.records)
            return True
        except ValueError:
            return False

    def list_students(self) -> List[StudentRecord]:
        return self.records[:]
