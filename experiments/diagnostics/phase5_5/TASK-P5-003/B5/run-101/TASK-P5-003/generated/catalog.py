class Book:
    def __init__(self, isbn: str, title: str, available: bool):
        self.isbn = isbn
        self.title = title
        self.available = available

    def borrow(self, member_id: str) -> bool:
        if self.available:
            self.available = False
            return True
        return False

    def return_book(self) -> bool:
        if not self.available:
            self.available = True
            return True
        return False

    def is_available(self) -> bool:
        return self.available

_catalog = {}

def add_book(isbn: str, title: str) -> bool:
    if isbn in _catalog:
        return False
    _catalog[isbn] = Book(isbn, title, True)
    return True

def is_available(isbn: str) -> bool:
    if isbn not in _catalog:
        raise LookupError(f'Unknown ISBN: {isbn}')
    return _catalog[isbn].is_available()
