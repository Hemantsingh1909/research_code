class Item:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name

    def to_dict(self) -> dict:
        return {'item_id': self.id, 'name': self.name}
