# application.py

# Library catalog to store books
library_catalog = {}

# List to store borrowed books
borrowed_books = {}

# Function to add a unique book
def add_book(isbn: str, title: str) -> bool:
    if not isbn or not title:
        raise ValueError('ISBN and title cannot be empty')
    if isbn in library_catalog:
        return False
    library_catalog[isbn] = title
    return True

# Function to borrow an available book
def borrow(isbn: str, member_id: str) -> bool:
    if not isbn or not member_id:
        raise ValueError('ISBN and member ID cannot be empty')
    if isbn not in library_catalog:
        raise LookupError('Unknown ISBN')
    if isbn in borrowed_books:
        return False
    borrowed_books[isbn] = member_id
    return True

# Function to return a borrowed book
def return_book(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN cannot be empty')
    if isbn not in borrowed_books:
        return False
    del borrowed_books[isbn]
    return True

# Function to report availability
def is_available(isbn: str) -> bool:
    if not isbn:
        raise ValueError('ISBN cannot be empty')
    return isbn not in borrowed_books
