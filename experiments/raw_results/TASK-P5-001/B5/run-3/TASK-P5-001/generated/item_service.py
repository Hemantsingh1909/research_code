from item_repository import ItemRepository
from item import Item
from error_handling import handle_error

class ItemService:
    def __init__(self):
        self.repository = ItemRepository()

    def create(self, item_id: str, name: str) -> dict:
        try:
            if not item_id or not name:
                raise ValueError('Empty IDs and names are not allowed')
            if self.repository.get_item(item_id) is not None:
                raise ValueError('Duplicate ID')
            item = Item(item_id, name)
            self.repository.save_item(item)
            return {'item_id': item_id, 'name': name}
        except Exception as e:
            handle_error(e)

    def read(self, item_id: str) -> dict | None:
        try:
            item = self.repository.get_item(item_id)
            return item.to_dict() if item else None
        except Exception as e:
            handle_error(e)

    def update(self, item_id: str, name: str) -> bool:
        try:
            if not item_id or not name:
                raise ValueError('Empty IDs and names are not allowed')
            if self.repository.get_item(item_id) is None:
                return False
            self.repository.update_item(item_id, name)
            return True
        except Exception as e:
            handle_error(e)

    def delete(self, item_id: str) -> bool:
        try:
            if self.repository.get_item(item_id) is None:
                return False
            self.repository.delete_item(item_id)
            return True
        except Exception as e:
            handle_error(e)
