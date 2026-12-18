class ReturnManager:
    def __init__(self, catalog_manager):
        self.catalog_manager = catalog_manager

    def return_book(self, isbn: str) -> bool:
        if not isbn:
            raise ValueError('ISBN is required')
        if self.catalog_manager.is_available(isbn):
            return False
        self.catalog_manager.books[isbn]['available'] = True
        return True
