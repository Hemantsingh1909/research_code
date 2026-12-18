def validate_id(item_id: str) -> None:
    if not item_id:
        raise ValueError('Empty ID')

def validate_name(name: str) -> None:
    if not name:
        raise ValueError('Empty name')
