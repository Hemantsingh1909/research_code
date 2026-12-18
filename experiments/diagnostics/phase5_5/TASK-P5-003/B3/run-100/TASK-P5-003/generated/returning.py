from catalog import is_available

def return_book(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN cannot be empty')
    if is_available(isbn):
        return False
    return _catalog[isbn].return_book()
