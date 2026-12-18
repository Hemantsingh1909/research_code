from item_store import ItemStore

class ItemService:
    def __init__(self):
        self.item_store = ItemStore()

    def create(self, item_id: str, name: str) -> dict:
        return self.item_store.create(item_id, name)

    def read(self, item_id: str) -> dict | None:
        return self.item_store.read(item_id)

    def update(self, item_id: str, name: str) -> bool:
        return self.item_store.update(item_id, name)

    def delete(self, item_id: str) -> bool:
        return self.item_store.delete(item_id)
