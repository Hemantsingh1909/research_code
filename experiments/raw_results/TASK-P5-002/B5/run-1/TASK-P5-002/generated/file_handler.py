import os

class FileHandler:
    def __init__(self, file_path: str):
        self.file_path = file_path

    def read_records(self) -> List[StudentRecord]:
        if not os.path.exists(self.file_path):
            return []
        with open(self.file_path, 'r') as file:
            return [StudentRecord(**record) for record in json.load(file)]

    def write_records(self, records: List[StudentRecord]) -> None:
        with open(self.file_path, 'w') as file:
            json.dump([record.__dict__ for record in records], file, indent=4)
