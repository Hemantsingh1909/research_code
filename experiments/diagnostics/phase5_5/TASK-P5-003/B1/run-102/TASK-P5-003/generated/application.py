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
        self.books[isbn] = {'title': title, 'available': True}
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID cannot be empty')
        if isbn not in self.books or not self.books[isbn]['available']:
            return False
        if isbn in self.borrowed_books:
            if member_id in self.borrowed_books[isbn]:
                return False
            self.borrowed_books[isbn][member_id] = True
        else:
            self.borrowed_books[isbn] = {member_id: True}
        self.books[isbn]['available'] = False
        return True

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        if isbn not in self.books or self.books[isbn]['available']:
            return False
        if isbn in self.borrowed_books:
            for member_id, is_borrowed in self.borrowed_books[isbn].items():
                if is_borrowed:
                    self.borrowed_books[isbn][member_id] = False
                    self.books[isbn]['available'] = True
                    return True
        return False

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN cannot be empty')
        if isbn not in self.books:
            raise LookupError('Unknown ISBN')
        return self.books[isbn]['available']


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
