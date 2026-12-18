from item_validator import validate_id, validate_name
from threading import Lock

_item_store = {}
_id_locks = {}

def _get_lock(item_id):
    if item_id not in _id_locks:
        _id_locks[item_id] = Lock()
    return _id_locks[item_id]

def create(item_id: str, name: str) -> dict:
    validate_id(item_id)
    validate_name(name)
    with _get_lock(item_id):
        if item_id in _item_store:
            raise ValueError('Duplicate ID')
        _item_store[item_id] = {'id': item_id, 'name': name}
        return _item_store[item_id]

def read(item_id: str) -> dict | None:
    with _get_lock(item_id):
        return _item_store.get(item_id)

def update(item_id: str, name: str) -> bool:
    validate_id(item_id)
    validate_name(name)
    with _get_lock(item_id):
        if item_id in _item_store:
            _item_store[item_id]['name'] = name
            return True
        return False

def delete(item_id: str) -> bool:
    with _get_lock(item_id):
        if item_id in _item_store:
            del _item_store[item_id]
            return True
        return False
