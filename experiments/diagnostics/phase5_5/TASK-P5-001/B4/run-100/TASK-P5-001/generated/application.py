# application.py

items = {}


def create(item_id: str, name: str) -> dict:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id in items:
        raise ValueError('Duplicate item ID')
    items[item_id] = {'item_id': item_id, 'name': name}
    return items[item_id]


def read(item_id: str) -> dict | None:
    return items.get(item_id)


def update(item_id: str, name: str) -> bool:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id not in items:
        return False
    items[item_id]['name'] = name
    return True


def delete(item_id: str) -> bool:
    if item_id not in items:
        return False
    del items[item_id]
    return True
