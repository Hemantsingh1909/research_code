from catalog import is_available

def return_book(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN is required')
    if is_available(isbn):
        return False
    return True
