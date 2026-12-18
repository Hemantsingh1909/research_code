import json

class JSONHandler:
    def __init__(self, file_path: str):
        self.file_path = file_path

    def load_records(self) -> List[StudentRecord]:
        try:
            with open(self.file_path, 'r') as file:
                return [StudentRecord(**record) for record in json.load(file)]
        except json.JSONDecodeError:
            raise StorageError('Invalid JSON in storage file')

    def save_records(self, records: List[StudentRecord]) -> None:
        with open(self.file_path, 'w') as file:
            json.dump([record.__dict__ for record in records], file, indent=4)
