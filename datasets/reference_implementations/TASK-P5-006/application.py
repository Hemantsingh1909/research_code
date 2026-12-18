import csv
import io

class CsvValidationError(ValueError):
    pass

def read_csv_content(content: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(content))
    if reader.fieldnames != ["id", "name"]:
        raise CsvValidationError("expected id,name")
    rows = list(reader)
    if any(None in row or len(row) != 2 for row in rows):
        raise CsvValidationError("malformed row")
    return rows

def read_csv(path: str) -> list:
    with open(path, encoding="utf-8") as handle:
        return read_csv_content(handle.read())

def filter_rows(rows: list[dict[str, str]], field: str, value: str) -> list[dict[str, str]]:
    if field not in {"id", "name"}:
        raise CsvValidationError("unknown field")
    return [row for row in rows if row.get(field) == value]

def write_csv_content(rows: list[dict[str, str]]) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=["id", "name"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()

def write_csv(path: str, rows: list[dict[str, str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(write_csv_content(rows))
