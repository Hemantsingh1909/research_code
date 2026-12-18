class Database:
    def __init__(self):
        self.catalog_db = CatalogDB()
        self.borrow_db = BorrowDB()

    def get_catalog_db(self):
        return self.catalog_db

    def get_borrow_db(self):
        return self.borrow_db

class CatalogDB:
    def add_book(self, isbn: str, title: str) -> bool:
        # Add book logic here
        pass

    def is_book_available(self, isbn: str) -> bool:
        # Check availability logic here
        pass

class BorrowDB:
    def borrow_book(self, isbn: str, member_id: str) -> bool:
        # Borrow book logic here
        pass

    def return_book(self, isbn: str) -> bool:
        # Return book logic here
        pass
