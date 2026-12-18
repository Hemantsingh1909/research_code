from item_store import item_store
from item_validator import validate_id, validate_name


def create(item_id: str, name: str) -> dict:
    validate_id(item_id)
    validate_name(name)
    return item_store.create(item_id, name)


def read(item_id: str) -> dict | None:
    validate_id(item_id)
    return item_store.read(item_id)


def update(item_id: str, name: str) -> bool:
    validate_id(item_id)
    validate_name(name)
    return item_store.update(item_id, name)


def delete(item_id: str) -> bool:
    validate_id(item_id)
    return item_store.delete(item_id)
