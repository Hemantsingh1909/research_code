class CRUDApp:
    def __init__(self):
        self.items = {}

    def create(self, item_id: str, name: str) -> dict:
        if not item_id or not name:
            raise ValueError('Empty IDs and names are not allowed')
        if item_id in self.items:
            raise ValueError('Duplicate ID')
        self.items[item_id] = {'item_id': item_id, 'name': name}
        return self.items[item_id]

    def read(self, item_id: str) -> dict | None:
        return self.items.get(item_id)

    def update(self, item_id: str, name: str) -> bool:
        if not item_id or not name:
            raise ValueError('Empty IDs and names are not allowed')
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
app = CRUDApp()

# Helper functions for testing
def create_then_read(item_id: str, name: str) -> dict:
    return app.create(item_id, name)

def create_update_read(item_id: str, old_name: str, new_name: str) -> dict:
    app.create(item_id, old_name)
    app.update(item_id, new_name)
    return app.read(item_id)

def create_delete_read(item_id: str, name: str) -> dict:
    app.create(item_id, name)
    app.delete(item_id)
    return app.read(item_id)

def create_invalid(item_id: str, name: str) -> None:
    try:
        app.create(item_id, name)
    except ValueError as e:
        return str(e)
