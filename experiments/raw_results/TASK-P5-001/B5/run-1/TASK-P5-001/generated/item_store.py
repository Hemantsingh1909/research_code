from item import Item
from item_validator import ItemValidator
from concurrent_access_handler import ConcurrentAccessHandler

class ItemStore:
    def __init__(self):
        self.store = {}
        self.validator = ItemValidator()
        self.lock_handler = ConcurrentAccessHandler()

    def create_item(self, id: str, name: str) -> str:
        self.validator.validate_id(id)
        self.validator.validate_name(name)
        with self.lock_handler.acquire_lock(id):
            if id in self.store:
                raise ValueError(f'Item with ID {id} already exists')
            self.store[id] = Item(id, name)
            return id

    def read_item(self, id: str) -> str:
        self.validator.validate_id(id)
        with self.lock_handler.acquire_lock(id):
            if id not in self.store:
                raise ValueError(f'Item with ID {id} not found')
            return self.store[id].get_name()

    def update_item(self, id: str, name: str) -> bool:
        self.validator.validate_id(id)
        self.validator.validate_name(name)
        with self.lock_handler.acquire_lock(id):
            if id not in self.store:
                return False
            self.store[id].set_name(name)
            return True

    def delete_item(self, id: str) -> bool:
        self.validator.validate_id(id)
        with self.lock_handler.acquire_lock(id):
            if id not in self.store:
                return False
            del self.store[id]
            return True
