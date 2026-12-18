class Library:
    def __init__(self):
        self.catalog = {}
        self.borrowed = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.catalog:
            return False
        self.catalog[isbn] = title
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID cannot be empty')
        if isbn not in self.catalog or isbn in self.borrowed:
            return False
        self.borrowed[isbn] = member_id
        return True

    def return_book(self, isbn: str) -> bool:
        if isbn not in self.borrowed:
            return False
        del self.borrowed[isbn]
        return True

    def is_available(self, isbn: str) -> bool:
        return isbn not in self.borrowed


library = Library()


# Independent acceptance tests

def add_and_check(isbn: str, title: str) -> bool:
    return library.add_book(isbn, title) and library.is_available(isbn)

def borrow_twice(isbn: str, member_id: str) -> bool:
    library.add_book(isbn, 'A')
    return library.borrow(isbn, member_id) and not library.borrow(isbn, member_id)

def borrow_return(isbn: str, member_id: str) -> bool:
    library.add_book(isbn, 'A')
    library.borrow(isbn, member_id)
    return library.return_book(isbn) and library.is_available(isbn)

def borrow_empty_member(isbn: str) -> bool:
    library.add_book(isbn, 'A')
    try:
        library.borrow(isbn, '')
        return False
    except ValueError:
        return True
