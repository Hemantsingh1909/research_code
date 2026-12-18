from item_manager import ItemManager

item_manager = ItemManager()

def create(item_id: str, name: str) -> dict:
    return item_manager.create_item(item_id, name)

def read(item_id: str) -> dict | None:
    return item_manager.read_item(item_id)

def update(item_id: str, name: str) -> bool:
    return item_manager.update_item(item_id, name)

def delete(item_id: str) -> bool:
    return item_manager.delete_item(item_id)
