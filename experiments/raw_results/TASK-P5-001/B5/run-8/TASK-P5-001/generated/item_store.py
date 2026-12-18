from typing import Dict, Optional

class ItemStore:
    def __init__(self):
        self.items: Dict[str, Dict[str, str]] = {}

    def create(self, item_id: str, name: str) -> Dict[str, str]:
        if not item_id or not name:
            raise ValueError('Invalid ID or name')
        if item_id in self.items:
            raise ValueError('Duplicate ID')
        self.items[item_id] = {'item_id': item_id, 'name': name}
        return self.items[item_id]

    def read(self, item_id: str) -> Optional[Dict[str, str]]:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Invalid ID or name')
        if item_id not in self.items:
            return False
        self.items[item_id]['name'] = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id not in self.items:
            return False
        del self.items[item_id]
        return True
