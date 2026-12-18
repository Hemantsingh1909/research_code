from catalog_manager import CatalogManager
from borrow_manager import BorrowManager
from return_manager import ReturnManager

# Initialize managers
catalog_manager = CatalogManager()
borrow_manager = BorrowManager(catalog_manager)
return_manager = ReturnManager(catalog_manager)

# Public callable functions

def add_book(isbn: str, title: str) -> bool:
    return catalog_manager.add_book(isbn, title)

def borrow(isbn: str, member_id: str) -> bool:
    return borrow_manager.borrow(isbn, member_id)

def return_book(isbn: str) -> bool:
    return return_manager.return_book(isbn)

def is_available(isbn: str) -> bool:
    return catalog_manager.is_available(isbn)
