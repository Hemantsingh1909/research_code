from item import Item

class ItemRepository:
    def __init__(self):
        self.items = {}

    def save_item(self, item: Item) -> None:
        self.items[item.id] = item

    def get_item(self, item_id: str) -> Item | None:
        return self.items.get(item_id)

    def update_item(self, item_id: str, name: str) -> bool:
        if item_id in self.items:
            self.items[item_id].name = name
            return True
        return False

    def delete_item(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False
