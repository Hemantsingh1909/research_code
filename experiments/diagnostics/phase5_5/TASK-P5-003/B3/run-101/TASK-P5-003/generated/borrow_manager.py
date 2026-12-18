class BorrowManager:
    def __init__(self, catalog_manager):
        self.catalog_manager = catalog_manager

    def borrow(self, isbn: str, member_id: str) -> bool:
        if not isbn or not member_id:
            raise ValueError('ISBN and member ID are required')
        if not self.catalog_manager.is_available(isbn):
            return False
        self.catalog_manager.books[isbn]['available'] = False
        return True
