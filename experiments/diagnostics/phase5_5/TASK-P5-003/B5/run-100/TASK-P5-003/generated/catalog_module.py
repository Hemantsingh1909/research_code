class CatalogModule:
    def __init__(self):
        self.books = {}

    def add_book(self, isbn: str, title: str) -> bool:
        if isbn in self.books:
            return False
        self.books[isbn] = title
        return True

    def is_available(self, isbn: str) -> bool:
        return isbn in self.books
