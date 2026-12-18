from item_store import ItemStore

item_store = ItemStore()

def create(item_id: str, name: str) -> Dict[str, str]:
    return item_store.create(item_id, name)

def read(item_id: str) -> Optional[Dict[str, str]]:
    return item_store.read(item_id)

def update(item_id: str, name: str) -> bool:
    return item_store.update(item_id, name)

def delete(item_id: str) -> bool:
    return item_store.delete(item_id)
