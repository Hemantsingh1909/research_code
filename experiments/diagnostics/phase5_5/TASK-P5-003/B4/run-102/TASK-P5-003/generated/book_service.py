from database_service import DatabaseService

class BookService:
    def __init__(self, database_service: DatabaseService):
        self.database_service = database_service

    def add_book(self, isbn: str, title: str) -> bool:
        if not isbn or not title:
            raise ValueError('ISBN and title are required')
        return self.database_service.add_book(isbn, title)

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID are required')
        return self.database_service.borrow_book(isbn, member_id)

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN is required')
        return self.database_service.return_book(isbn)

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN is required')
        return self.database_service.is_book_available(isbn)

book_service = BookService(DatabaseService())
