_items: dict[str, dict[str, str]] = {}

def create(item_id: str, name: str) -> dict:
    if not item_id or not name:
        raise ValueError("item_id and name are required")
    if item_id in _items:
        raise ValueError("duplicate item_id")
    _items[item_id] = {"item_id": item_id, "name": name}
    return dict(_items[item_id])

def read(item_id: str) -> dict | None:
    value = _items.get(item_id)
    return dict(value) if value is not None else None

def update(item_id: str, name: str) -> bool:
    if item_id not in _items:
        return False
    _items[item_id]["name"] = name
    return True

def delete(item_id: str) -> bool:
    return _items.pop(item_id, None) is not None
