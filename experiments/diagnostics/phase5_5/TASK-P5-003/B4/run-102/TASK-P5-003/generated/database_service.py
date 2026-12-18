from database import Database

class DatabaseService:
    def __init__(self, database: Database):
        self.database = database

    def add_book(self, isbn: str, title: str) -> bool:
        return self.database.add_book(isbn, title)

    def borrow_book(self, isbn: str, member_id: str) -> bool:
        return self.database.borrow_book(isbn, member_id)

    def return_book(self, isbn: str) -> bool:
        return self.database.return_book(isbn)

    def is_book_available(self, isbn: str) -> bool:
        return self.database.is_book_available(isbn)

database_service = DatabaseService(Database())
