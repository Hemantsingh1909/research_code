from item_store import ItemStore

item_store = ItemStore()

def create(item_id: str, name: str) -> dict:
    return item_store.create(item_id, name)

def read(item_id: str) -> dict | None:
    return item_store.read(item_id)

def update(item_id: str, name: str) -> bool:
    return item_store.update(item_id, name)

def delete(item_id: str) -> bool:
    return item_store.delete(item_id)
