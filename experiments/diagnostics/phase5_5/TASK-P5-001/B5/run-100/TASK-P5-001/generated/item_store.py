item_store = {}

def create(item_id: str, name: str) -> dict:
    if item_id in item_store:
        raise ValueError('Duplicate ID')
    item_store[item_id] = {'id': item_id, 'name': name}
    return item_store[item_id]

def read(item_id: str) -> dict | None:
    return item_store.get(item_id)

def update(item_id: str, name: str) -> bool:
    if item_id not in item_store:
        return False
    item_store[item_id]['name'] = name
    return True

def delete(item_id: str) -> bool:
    if item_id in item_store:
        del item_store[item_id]
        return True
    return False
