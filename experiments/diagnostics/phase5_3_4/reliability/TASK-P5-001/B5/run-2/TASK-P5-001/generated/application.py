from item_manager import ItemManager

item_manager = ItemManager()

__all__ = ['create', 'read', 'update', 'delete']

def create(item_id: str, name: str) -> dict:
    return item_manager.create(item_id, name)

def read(item_id: str) -> dict | None:
    return item_manager.read(item_id)

def update(item_id: str, name: str) -> bool:
    return item_manager.update(item_id, name)

def delete(item_id: str) -> bool:
    return item_manager.delete(item_id)
