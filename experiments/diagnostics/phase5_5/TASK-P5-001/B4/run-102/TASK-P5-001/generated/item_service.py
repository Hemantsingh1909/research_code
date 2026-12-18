from item_model import Item
from typing import Dict, Optional

class ItemService:
    def __init__(self):
        self.items: Dict[str, Item] = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_id in self.items:
            raise ValueError('Duplicate item ID')
        item = Item(item_id, name)
        self.items[item_id] = item
        return {'item_id': item_id, 'name': name}

    def read(self, item_id: str) -> Optional[dict]:
        item = self.items.get(item_id)
        if item:
            return {'item_id': item.item_id, 'name': item.name}
        return None

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_id not in self.items:
            return False
        self.items[item_id].name = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False
