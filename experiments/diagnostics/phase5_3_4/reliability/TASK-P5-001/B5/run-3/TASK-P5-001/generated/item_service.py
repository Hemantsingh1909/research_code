from item_store import ItemStore

class ItemService:
    def __init__(self):
        self.item_store = ItemStore()

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Empty ID or name')
        return self.item_store.create(item_id, name)

    def read(self, item_id: str) -> dict | None:
        return self.item_store.read(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Empty ID or name')
        return self.item_store.update(item_id, name)

    def delete(self, item_id: str) -> bool:
        if not item_id:
            raise ValueError('Empty ID')
        return self.item_store.delete(item_id)
