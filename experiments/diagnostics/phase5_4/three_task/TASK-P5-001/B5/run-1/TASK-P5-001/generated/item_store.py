from threading import Lock

Item = dict[str, str]

class ItemStore:
    def __init__(self):
        self.items = {}
        self.lock = Lock()

    def create(self, item_id: str, name: str) -> dict:
        with self.lock:
            if item_id in self.items:
                raise ValueError('Duplicate ID')
            self.items[item_id] = {'id': item_id, 'name': name}
            return self.items[item_id]

    def read(self, item_id: str) -> dict | None:
        with self.lock:
            return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        with self.lock:
            if item_id not in self.items:
                return False
            self.items[item_id]['name'] = name
            return True

    def delete(self, item_id: str) -> bool:
        with self.lock:
            if item_id in self.items:
                del self.items[item_id]
                return True
            return False

item_store = ItemStore()
