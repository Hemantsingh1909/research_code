from item_store import ItemStore

item_store = ItemStore()

class ItemManager:
    def create_item(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('ID and name must not be empty')
        if item_store.get_item(item_id) is not None:
            raise ValueError('Duplicate ID')
        item_store.set_item(item_id, name)
        return {'item_id': item_id, 'name': name}

    def read_item(self, item_id: str) -> dict | None:
        return item_store.get_item(item_id)

    def update_item(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('ID and name must not be empty')
        if item_store.get_item(item_id) is None:
            return False
        item_store.set_item(item_id, name)
        return True

    def delete_item(self, item_id: str) -> bool:
        return item_store.delete_item(item_id)
