class Book:
    def __init__(self, isbn: str, title: str, available: bool):
        self.isbn = isbn
        self.title = title
        self.available = available

    def borrow(self):
        if self.available:
            self.available = False
            return True
        return False

    def return_book(self):
        if not self.available:
            self.available = True
            return True
        return False

    def __eq__(self, other):
        return self.isbn == other.isbn

    def __hash__(self):
        return hash(self.isbn)

    def __repr__(self):
        return f'Book(isbn={self.isbn}, title={self.title}, available={self.available})'

_catalog = {}

def add_book(isbn: str, title: str) -> bool:
    if isbn in _catalog:
        return False
    _catalog[isbn] = Book(isbn, title, True)
    return True

def is_available(isbn: str) -> bool:
    return _catalog.get(isbn, Book(isbn, '', False)).available
