from database_service import DatabaseService

class LibraryService:
    def __init__(self):
        self.database_service = DatabaseService()

    def add_book(self, isbn: str, title: str) -> bool:
        return self.database_service.add_book(isbn, title)

    def borrow(self, isbn: str, member_id: str) -> bool:
        return self.database_service.borrow(isbn, member_id)

    def return_book(self, isbn: str) -> bool:
        return self.database_service.return_book(isbn)

    def is_available(self, isbn: str) -> bool:
        return self.database_service.is_available(isbn)

library_service = LibraryService()
