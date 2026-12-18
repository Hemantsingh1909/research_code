class Database:
    def __init__(self):
        self.books = {}
        self.borrowed_books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.books:
            return False
        self.books[isbn] = {'title': title, 'available': True}
        return True

    def borrow(self, isbn: str, member_id: str) -> bool:
        if isbn not in self.books or not self.books[isbn]['available']:
            return False
        if isbn in self.borrowed_books:
            self.borrowed_books[isbn].append(member_id)
        else:
            self.borrowed_books[isbn] = [member_id]
        self.books[isbn]['available'] = False
        return True

    def return_book(self, isbn: str) -> bool:
        if isbn not in self.borrowed_books or not self.borrowed_books[isbn]:
            return False
        member_id = self.borrowed_books[isbn].pop()
        if not self.borrowed_books[isbn]:
            del self.borrowed_books[isbn]
        self.books[isbn]['available'] = True
        return True

    def is_available(self, isbn: str) -> bool:
        if isbn not in self.books:
            raise LookupError('Unknown catalog entry')
        return self.books[isbn]['available']

database = Database()
