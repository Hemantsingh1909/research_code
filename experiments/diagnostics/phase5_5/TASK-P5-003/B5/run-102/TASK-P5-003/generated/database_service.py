from database import Database

class DatabaseService:
    def __init__(self):
        self.database = Database()

    def add_book(self, isbn: str, title: str) -> bool:
        if not isbn or not title:
            raise ValueError('ISBN and title must be provided')
        return self.database.add_book(isbn, title)

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID must be provided')
        return self.database.borrow(isbn, member_id)

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN must be provided')
        return self.database.return_book(isbn)

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN must be provided')
        return self.database.is_available(isbn)

database_service = DatabaseService()
