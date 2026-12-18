class Item:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name


class ItemManager:
    def __init__(self):
        self.items = {}

    def create_item(self, id: str, name: str) -> str:
        if not id or not name:
            raise ValueError('ID and name cannot be empty')
        if id in self.items:
            raise ValueError('Duplicate ID')
        self.items[id] = Item(id, name)
        return id

    def read_item(self, id: str) -> dict:
        if id not in self.items:
            raise ValueError('Item not found')
        return {'id': self.items[id].id, 'name': self.items[id].name}

    def update_item(self, id: str, name: str) -> bool:
        if id not in self.items:
            raise ValueError('Item not found')
        if not name:
            raise ValueError('Name cannot be empty')
        self.items[id].name = name
        return True

    def delete_item(self, id: str) -> bool:
        if id not in self.items:
            return False
        del self.items[id]
        return True
