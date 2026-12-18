# application.py

class Library:
    def __init__(self):
        self.books = {}
        self.borrowed_books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if not isbn or not title:
            raise ValueError('ISBN and title cannot be empty')
        if isbn in self.books:
            return False
        self.books[isbn] = title
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID cannot be empty')
        if isbn not in self.books:
            raise LookupError('Unknown ISBN')
        if isbn in self.borrowed_books:
            return False
        self.borrowed_books[isbn] = member_id
        return True

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        if isbn not in self.borrowed_books:
            return False
        del self.borrowed_books[isbn]
        return True

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        return isbn not in self.borrowed_books


# Entry point functions

def add_book(isbn: str, title: str) -> bool:
    library = Library()
    return library.add_book(isbn, title)


def borrow(isbn: str, member_id: str) -> bool:
    library = Library()
    return library.borrow(isbn, member_id)


def return_book(isbn: str) -> bool:
    library = Library()
    return library.return_book(isbn)


def is_available(isbn: str) -> bool:
    library = Library()
    return library.is_available(isbn)
