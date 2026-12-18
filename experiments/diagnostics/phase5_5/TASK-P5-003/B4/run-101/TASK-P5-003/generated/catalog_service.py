from database_service import DatabaseService

catalog_db = DatabaseService()

def add_book(isbn: str, title: str) -> bool:
    if not isbn or not title:
        raise ValueError('ISBN and title are required')
    return catalog_db.add_book(isbn, title)

def is_available(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN is required')
    return catalog_db.is_book_available(isbn)
