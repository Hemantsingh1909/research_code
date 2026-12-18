from catalog_service import catalog

class Borrowing:
    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID are required')
        if isbn not in catalog.books or not catalog.books[isbn]['available']:
            return False
        catalog.books[isbn]['available'] = False
        return True

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN is required')
        if isbn not in catalog.books or catalog.books[isbn]['available']:
            return False
        catalog.books[isbn]['available'] = True
        return True

    def is_available(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN is required')
        if isbn not in catalog.books:
            raise LookupError('Unknown ISBN')
        return catalog.books[isbn]['available']

borrowing = Borrowing()

def borrow(isbn: str, member_id: str) -> bool:
    return borrowing.borrow(isbn, member_id)

def return_book(isbn: str) -> bool:
    return borrowing.return_book(isbn)

def is_available(isbn: str) -> bool:
    return borrowing.is_available(isbn)
