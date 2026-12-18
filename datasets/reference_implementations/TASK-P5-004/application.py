_stock: dict[str, int] = {}
_reserved: dict[str, int] = {}

def _validate(quantity: int) -> None:
    if quantity <= 0:
        raise ValueError("quantity must be positive")

def add_stock(sku: str, quantity: int) -> int:
    _validate(quantity)
    _stock[sku] = _stock.get(sku, 0) + quantity
    return _stock[sku]

def reserve(sku: str, quantity: int) -> bool:
    _validate(quantity)
    if _stock.get(sku, 0) < quantity:
        return False
    _stock[sku] -= quantity
    _reserved[sku] = _reserved.get(sku, 0) + quantity
    return True

def release(sku: str, quantity: int) -> bool:
    _validate(quantity)
    if _reserved.get(sku, 0) < quantity:
        return False
    _reserved[sku] -= quantity
    _stock[sku] = _stock.get(sku, 0) + quantity
    return True

def stock_level(sku: str) -> int:
    return _stock.get(sku, 0)
