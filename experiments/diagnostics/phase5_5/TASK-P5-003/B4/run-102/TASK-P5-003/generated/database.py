class Database:
    def __init__(self):
        self.books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.books:
            return False
        self.books[isbn] = {'title': title, 'available': True}
        return True

    def borrow_book(self, isbn: str, member_id: str) -> bool:
        if isbn not in self.books or not self.books[isbn]['available']:
            return False
        self.books[isbn]['available'] = False
        return True

    def return_book(self, isbn: str) -> bool:
        if isbn not in self.books or self.books[isbn]['available']:
            return False
        self.books[isbn]['available'] = True
        return True

    def is_book_available(self, isbn: str) -> bool:
        return isbn in self.books and self.books[isbn]['available']

    def __getitem__(self, isbn: str):
        return self.books[isbn]

    def __contains__(self, isbn: str):
        return isbn in self.books
