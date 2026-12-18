class ItemStore:
    def __init__(self):
        self.items = {}

    def get_item(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def set_item(self, item_id: str, name: str) -> None:
        self.items[item_id] = {'item_id': item_id, 'name': name}

    def delete_item(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False
