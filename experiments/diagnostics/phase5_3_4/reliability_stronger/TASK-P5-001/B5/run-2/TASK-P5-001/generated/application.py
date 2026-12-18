from item_service import ItemService

item_service = ItemService()


def create(item_id: str, name: str) -> dict:
    return item_service.create(item_id, name)


def read(item_id: str) -> dict | None:
    return item_service.read(item_id)


def update(item_id: str, name: str) -> bool:
    return item_service.update(item_id, name)


def delete(item_id: str) -> bool:
    return item_service.delete(item_id)
