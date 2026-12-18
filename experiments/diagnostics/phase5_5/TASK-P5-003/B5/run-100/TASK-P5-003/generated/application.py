from catalog_module import CatalogModule
from borrowing_module import BorrowingModule
from database_module import DatabaseModule

# Initialize modules
catalog_module = CatalogModule()
borrowing_module = BorrowingModule()
database_module = DatabaseModule()

# Public callable functions
def add_book(isbn: str, title: str) -> bool:
    return catalog_module.add_book(isbn, title)

def borrow(isbn: str, member_id: str) -> bool:
    return borrowing_module.borrow(isbn, member_id)

def return_book(isbn: str) -> bool:
    return borrowing_module.return_book(isbn)

def is_available(isbn: str) -> bool:
    return catalog_module.is_available(isbn)
