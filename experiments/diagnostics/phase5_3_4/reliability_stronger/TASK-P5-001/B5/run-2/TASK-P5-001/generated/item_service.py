from item_store import ItemStore

item_store = ItemStore()


class ItemService:
    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_store.exists(item_id):
            raise ValueError('Item ID already exists')
        item_store.add(item_id, name)
        return {'item_id': item_id, 'name': name}

    def read(self, item_id: str) -> dict | None:
        if not item_id:
            raise ValueError('Item ID cannot be empty')
        return item_store.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if not item_store.exists(item_id):
            return False
        item_store.update(item_id, name)
        return True

    def delete(self, item_id: str) -> bool:
        if not item_id:
            raise ValueError('Item ID cannot be empty')
        return item_store.delete(item_id)
