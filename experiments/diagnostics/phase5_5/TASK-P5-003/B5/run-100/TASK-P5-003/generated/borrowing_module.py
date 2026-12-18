class BorrowingModule:
    def __init__(self, catalog_module, database_module):
        self.catalog_module = catalog_module
        self.database_module = database_module

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not self.catalog_module.is_available(isbn):
            return False
        if not self.database_module.borrow_book(isbn, member_id):
            return False
        return True

    def return_book(self, isbn: str) -> bool:
        if not self.database_module.return_book(isbn):
            return False
        return True
