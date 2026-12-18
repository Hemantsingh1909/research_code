from database import Database

database = Database()

catalog_db = database.get_catalog_db()
borrow_db = database.get_borrow_db()

class DatabaseService:
    def add_book(self, isbn: str, title: str) -> bool:
        return catalog_db.add_book(isbn, title)

    def borrow_book(self, isbn: str, member_id: str) -> bool:
        return borrow_db.borrow_book(isbn, member_id)

    def return_book(self, isbn: str) -> bool:
        return borrow_db.return_book(isbn)

    def is_book_available(self, isbn: str) -> bool:
        return catalog_db.is_book_available(isbn)
