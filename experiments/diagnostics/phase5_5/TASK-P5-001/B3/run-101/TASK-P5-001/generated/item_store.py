item_storage = {}

def create(item_id: str, name: str) -> dict:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id in item_storage:
        raise ValueError('Duplicate item ID')
    item_storage[item_id] = {'item_id': item_id, 'name': name}
    return item_storage[item_id]

def read(item_id: str) -> dict | None:
    return item_storage.get(item_id)

def update(item_id: str, name: str) -> bool:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id not in item_storage:
        return False
    item_storage[item_id]['name'] = name
    return True

def delete(item_id: str) -> bool:
    if item_id in item_storage:
        del item_storage[item_id]
        return True
    return False
