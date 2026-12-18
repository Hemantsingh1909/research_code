class Item:
    def __init__(self, item_id: str, name: str):
        self.item_id = item_id
        self.name = name

    def to_dict(self) -> dict:
        return {'item_id': self.item_id, 'name': self.name}
