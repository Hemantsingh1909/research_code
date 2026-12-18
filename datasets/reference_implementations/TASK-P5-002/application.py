import json
from pathlib import Path

class StorageError(ValueError):
    pass

_storage_path = Path("/tmp/phase5-task-p5-002.json")

def configure_storage(path: str) -> None:
    global _storage_path
    _storage_path = Path(path)
    _load()

def _load() -> list[dict[str, str]]:
    if not _storage_path.exists():
        return []
    try:
        value = json.loads(_storage_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StorageError("corrupt storage") from exc
    if not isinstance(value, list):
        raise StorageError("invalid storage")
    return value

def _save(records: list[dict[str, str]]) -> None:
    _storage_path.parent.mkdir(parents=True, exist_ok=True)
    _storage_path.write_text(json.dumps(records), encoding="utf-8")

def add_student(student_id: str, name: str) -> bool:
    if not student_id or not name:
        raise ValueError("student_id and name are required")
    records = _load()
    if any(record["student_id"] == student_id for record in records):
        raise ValueError("duplicate student_id")
    records.append({"student_id": student_id, "name": name})
    _save(records)
    return True

def search_student(student_id: str) -> dict | None:
    return next((dict(r) for r in _load() if r["student_id"] == student_id), None)

def delete_student(student_id: str) -> bool:
    records = _load()
    kept = [r for r in records if r["student_id"] != student_id]
    if len(kept) == len(records):
        return False
    _save(kept)
    return True

def list_students() -> list:
    return [dict(r) for r in _load()]
