import json


def read_records(path: str) -> list[dict]:
    with open(path, 'r') as file:
        return json.load(file)


def write_records(path: str, records: list[dict]) -> None:
    with open(path, 'w') as file:
        json.dump(records, file, indent=4)
