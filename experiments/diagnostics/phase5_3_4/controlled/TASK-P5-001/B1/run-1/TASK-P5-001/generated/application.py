class ItemStore:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_id in self.items:
            raise ValueError('Item ID already exists')
        self.items[item_id] = {'id': item_id, 'name': name}
        return self.items[item_id]

    def read(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_id not in self.items:
            return False
        self.items[item_id]['name'] = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id not in self.items:
            return False
        del self.items[item_id]
        return True

# Entry point for the application
item_store = ItemStore()

# Public interface functions
def create(item_id: str, name: str) -> dict:
    return item_store.create(item_id, name)

def read(item_id: str) -> dict | None:
    return item_store.read(item_id)

def update(item_id: str, name: str) -> bool:
    return item_store.update(item_id, name)

def delete(item_id: str) -> bool:
    return item_store.delete(item_id)
