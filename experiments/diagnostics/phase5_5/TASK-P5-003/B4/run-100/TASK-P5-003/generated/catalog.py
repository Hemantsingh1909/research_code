catalog = {}

def add_book(isbn: str, title: str) -> bool:
    if isbn in catalog:
        return False
    catalog[isbn] = {'title': title, 'available': True}
    return True

def is_available(isbn: str) -> bool:
    return catalog.get(isbn, {'available': False})['available']
