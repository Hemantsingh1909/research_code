class Catalog:
    def __init__(self):
        self.books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.books:
            return False
        self.books[isbn] = {'title': title, 'available': True}
        return True

catalog = Catalog()

def add_book(isbn: str, title: str) -> bool:
    return catalog.add_book(isbn, title)
