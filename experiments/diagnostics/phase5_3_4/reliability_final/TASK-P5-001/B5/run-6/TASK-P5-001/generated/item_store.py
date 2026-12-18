class ItemStore:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if item_id in self.items:
            raise ValueError('Duplicate ID')
        item = Item(item_id, name)
        self.items[item_id] = item
        return item.to_dict()

    def read(self, item_id: str) -> dict | None:
        return self.items.get(item_id, None).to_dict() if item_id in self.items else None

    def update(self, item_id: str, name: str) -> bool:
        if item_id not in self.items:
            return False
        self.items[item_id].name = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id not in self.items:
            return False
        del self.items[item_id]
        return True
