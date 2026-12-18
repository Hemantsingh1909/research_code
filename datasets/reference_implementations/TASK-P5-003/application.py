_books: dict[str, dict[str, object]] = {}

def add_book(isbn: str, title: str) -> bool:
    if not isbn or not title:
        raise ValueError("isbn and title are required")
    if isbn in _books:
        raise ValueError("duplicate isbn")
    _books[isbn] = {"title": title, "available": True}
    return True

def borrow(isbn: str, member_id: str) -> bool:
    if not member_id:
        raise ValueError("member_id is required")
    if isbn not in _books:
        raise LookupError("unknown isbn")
    if not _books[isbn]["available"]:
        return False
    _books[isbn]["available"] = False
    return True

def return_book(isbn: str) -> bool:
    if isbn not in _books:
        raise LookupError("unknown isbn")
    if _books[isbn]["available"]:
        return False
    _books[isbn]["available"] = True
    return True

def is_available(isbn: str) -> bool:
    if isbn not in _books:
        raise LookupError("unknown isbn")
    return bool(_books[isbn]["available"])
