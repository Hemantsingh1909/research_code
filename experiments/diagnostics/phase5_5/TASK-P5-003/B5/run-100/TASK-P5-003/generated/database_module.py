class DatabaseModule:
    def __init__(self):
        self.borrow_records = {}

    def add_book(self, isbn: str, title: str) -> bool:
        return self.catalog_module.add_book(isbn, title)

    def borrow_book(self, isbn: str, member_id: str) -> bool:
        if isbn not in self.catalog_module.books:
            raise LookupError('Unknown ISBN')
        if isbn in self.borrow_records:
            return False
        self.borrow_records[isbn] = member_id
        return True

    def return_book(self, isbn: str) -> bool:
        if isbn not in self.borrow_records:
            return False
        del self.borrow_records[isbn]
        return True
