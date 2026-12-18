class ItemStore:
    def __init__(self):
        self.items = {}

    def add(self, item_id: str, name: str) -> None:
        self.items[item_id] = name

    def get(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> None:
        self.items[item_id] = name

    def delete(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False

    def exists(self, item_id: str) -> bool:
        return item_id in self.items
