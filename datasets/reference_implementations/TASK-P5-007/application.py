import json
from pathlib import Path

class StorageError(ValueError):
    pass

_path = Path("/tmp/phase5-task-p5-007.json")

def _load() -> list[dict[str, object]]:
    if not _path.exists():
        return []
    try:
        value = json.loads(_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StorageError("corrupt storage") from exc
    return value

def _save(tasks: list[dict[str, object]]) -> None:
    _path.parent.mkdir(parents=True, exist_ok=True)
    _path.write_text(json.dumps(tasks), encoding="utf-8")

def add_task(title: str) -> str:
    if not title.strip():
        raise ValueError("title is required")
    tasks = _load()
    task_id = str(len(tasks) + 1)
    tasks.append({"task_id": task_id, "title": title, "completed": False})
    _save(tasks)
    return task_id

def complete_task(task_id: str) -> bool:
    tasks = _load()
    for task in tasks:
        if task["task_id"] == task_id:
            task["completed"] = True
            _save(tasks)
            return True
    return False

def list_tasks() -> list:
    return [dict(task) for task in _load()]

def configure_storage(path: str) -> None:
    global _path
    _path = Path(path)
    _load()
