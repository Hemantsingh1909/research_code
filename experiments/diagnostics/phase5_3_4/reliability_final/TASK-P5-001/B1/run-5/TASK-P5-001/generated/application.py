# application.py

class ItemStore:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Empty item ID or name')
        if item_id in self.items:
            raise ValueError('Duplicate item ID')
        self.items[item_id] = {'id': item_id, 'name': name}
        return self.items[item_id]

    def read(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Empty item ID or name')
        if item_id not in self.items:
            return False
        self.items[item_id]['name'] = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False

# Entry point functions
def create(item_id: str, name: str) -> dict:
    store = ItemStore()
    return store.create(item_id, name)

def read(item_id: str) -> dict | None:
    store = ItemStore()
    return store.read(item_id)

def update(item_id: str, name: str) -> bool:
    store = ItemStore()
    return store.update(item_id, name)

def delete(item_id: str) -> bool:
    store = ItemStore()
    return store.delete(item_id)
