_items: dict[str, dict[str, str]] = {}

def post_item(payload: dict) -> dict:
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        return {"status": 400, "body": {"code": "INVALID_INPUT"}}
    item_id = str(len(_items) + 1)
    _items[item_id] = {"name": name}
    return {"status": 201, "body": {"name": name}}

def get_item(item_id: str) -> dict:
    if item_id not in _items:
        return {"status": 404, "body": {"code": "NOT_FOUND"}}
    return {"status": 200, "body": dict(_items[item_id])}

def delete_item(item_id: str) -> dict:
    if item_id not in _items:
        return {"status": 404, "body": {"code": "NOT_FOUND"}}
    del _items[item_id]
    return {"status": 204}
