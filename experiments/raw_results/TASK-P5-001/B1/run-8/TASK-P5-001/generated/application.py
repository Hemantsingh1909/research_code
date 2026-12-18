class CRUDApplication:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Item ID and name cannot be empty')
        if item_id in self.items:
            raise ValueError('Duplicate item ID')
        self.items[item_id] = {'item_id': item_id, 'name': name}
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
        if item_id in self.items:
            del self.items[item_id]
            return True
        return False

# Entry point for the application
app = CRUDApplication()

# Example usage
if __name__ == '__main__':
    print(app.create('A1', 'Alpha'))
    print(app.read('A1'))
    print(app.update('A1', 'Beta'))
    print(app.read('A1'))
    print(app.delete('A1'))
    print(app.read('A1'))
