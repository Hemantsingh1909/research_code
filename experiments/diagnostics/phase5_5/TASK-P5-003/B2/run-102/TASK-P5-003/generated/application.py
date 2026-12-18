class Library:
    def __init__(self):
        self.catalog = {}
        self.borrowed_books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.catalog:
            return False
        self.catalog[isbn] = title
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID cannot be empty')
        if isbn not in self.catalog or isbn in self.borrowed_books:
            return False
        self.borrowed_books[isbn] = member_id
        return True

    def return_book(self, isbn: str) -> bool:
        if isbn not in self.borrowed_books:
            return False
        del self.borrowed_books[isbn]
        return True

    def is_available(self, isbn: str) -> bool:
        return isbn not in self.borrowed_books


library = Library()


# Public interface functions
def add_book(isbn: str, title: str) -> bool:
    return library.add_book(isbn, title)

def borrow(isbn: str, member_id: str) -> bool:
    return library.borrow(isbn, member_id)

def return_book(isbn: str) -> bool:
    return library.return_book(isbn)

def is_available(isbn: str) -> bool:
    return library.is_available(isbn)
