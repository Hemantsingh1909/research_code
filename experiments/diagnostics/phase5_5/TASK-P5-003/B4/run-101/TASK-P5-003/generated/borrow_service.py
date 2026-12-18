from catalog_service import is_available
from database_service import DatabaseService

borrow_db = DatabaseService()

def borrow(isbn: str, member_id: str) -> bool:
    if not isbn or not member_id:
        raise ValueError('ISBN and member ID are required')
    if not is_available(isbn):
        return False
    return borrow_db.borrow_book(isbn, member_id)

def return_book(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN is required')
    return borrow_db.return_book(isbn)
