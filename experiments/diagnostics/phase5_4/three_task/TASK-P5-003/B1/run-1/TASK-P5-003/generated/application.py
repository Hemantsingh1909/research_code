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


# Test cases

def add_and_check(library: Library):
    return library.add_book('978-1', 'A') and library.is_available('978-1')


def borrow_twice(library: Library):
    library.add_book('978-1', 'A')
    return library.borrow('978-1', 'M1') and not library.borrow('978-1', 'M1')


def borrow_return(library: Library):
    library.add_book('978-1', 'A')
    library.borrow('978-1', 'M1')
    return library.return_book('978-1') and library.is_available('978-1')


def borrow_empty_member(library: Library):
    library.add_book('978-1', 'A')
    return not library.borrow('978-1', '')


# Entry point

if __name__ == '__main__':
    library = Library()
    print('TEST-1:', add_and_check(library))
    print('TEST-2:', borrow_twice(library))
    print('TEST-3:', borrow_return(library))
    print('TEST-4:', borrow_empty_member(library))
