class LibraryCatalog:
    def __init__(self):
        self.books = {}
        self.borrowed_books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if not isbn or not title:
            raise ValueError('ISBN and title cannot be empty')
        if isbn in self.books:
            return False
        self.books[isbn] = {'title': title, 'available': True}
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID cannot be empty')
        if isbn not in self.books or not self.books[isbn]['available']:
            return False
        if isbn in self.borrowed_books and member_id in self.borrowed_books[isbn]:
            return False
        if isbn not in self.borrowed_books:
            self.borrowed_books[isbn] = {}
        self.borrowed_books[isbn][member_id] = True
        self.books[isbn]['available'] = False
        return True

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        if isbn not in self.books or self.books[isbn]['available']:
            return False
        if isbn not in self.borrowed_books:
            return False
        for member_id in self.borrowed_books[isbn]:
            del self.borrowed_books[isbn][member_id]
        self.books[isbn]['available'] = True
        return True

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        if isbn not in self.books:
            raise LookupError('Unknown ISBN')
        return self.books[isbn]['available']


# Entry point for the library management system
library_catalog = LibraryCatalog()


# Public callable functions
def add_book(isbn: str, title: str) -> bool:
    return library_catalog.add_book(isbn, title)


def borrow(isbn: str, member_id: str) -> bool:
    return library_catalog.borrow(isbn, member_id)


def return_book(isbn: str) -> bool:
    return library_catalog.return_book(isbn)


def is_available(isbn: str) -> bool:
    return library_catalog.is_available(isbn)
