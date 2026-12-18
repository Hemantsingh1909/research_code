from catalog import catalog

borrowed_books = {}

def borrow(isbn: str, member_id: str) -> bool:
    if not isbn or not member_id:
        raise ValueError('ISBN and member ID are required')
    if isbn not in catalog or not catalog[isbn]['available']:
        return False
    catalog[isbn]['available'] = False
    if member_id not in borrowed_books:
        borrowed_books[member_id] = []
    borrowed_books[member_id].append(isbn)
    return True

def return_book(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN is required')
    if isbn not in borrowed_books:
        return False
    catalog[isbn]['available'] = True
    return True
