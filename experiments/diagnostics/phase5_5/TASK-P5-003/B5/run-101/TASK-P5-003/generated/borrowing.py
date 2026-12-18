from catalog import is_available

def borrow(isbn: str, member_id: str) -> bool:
    if not isbn or not member_id:
        raise ValueError('ISBN and member ID are required')
    if not is_available(isbn):
        return False
    return True
