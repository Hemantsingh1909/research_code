from item_store import ItemStore
from item_repository import ItemRepository

class ItemService:
    def __init__(self):
        self.item_store = ItemStore()
        self.item_repository = ItemRepository(self.item_store)

    def run(self):
        # Placeholder for running the application
        pass

    def create(self, item_id: str, name: str) -> dict:
        return self.item_repository.create(item_id, name)

    def read(self, item_id: str) -> dict | None:
        return self.item_repository.read(item_id)

    def update(self, item_id: str, name: str) -> bool:
        return self.item_repository.update(item_id, name)

    def delete(self, item_id: str) -> bool:
        return self.item_repository.delete(item_id)
