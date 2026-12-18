class CRUDApplication:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Empty IDs and names are not allowed.')
        if item_id in self.items:
            raise ValueError('Duplicate ID is not allowed.')
        self.items[item_id] = {'item_id': item_id, 'name': name}
        return self.items[item_id]

    def read(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if item_id not in self.items:
            return False
        self.items[item_id]['name'] = name
        return True

    def delete(self, item_id: str) -> bool:
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False

# Example usage:
# app = CRUDApplication()
# app.create('A1', 'Alpha')
# print(app.read('A1'))
# app.update('A1', 'Beta')
# print(app.read('A1'))
# app.delete('A1')
# print(app.read('A1'))
