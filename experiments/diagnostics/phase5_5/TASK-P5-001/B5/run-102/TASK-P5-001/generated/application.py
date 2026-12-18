# application.py

# Define the in-memory storage for items
item_store = {}


# Function to create a new item
def create(item_id: str, name: str) -> dict:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id in item_store:
        raise ValueError('Duplicate item ID')
    item_store[item_id] = {'item_id': item_id, 'name': name}
    return item_store[item_id]


# Function to read an item by ID
def read(item_id: str) -> dict | None:
    return item_store.get(item_id)


# Function to update an existing item
def update(item_id: str, name: str) -> bool:
    if not item_id or not name:
        raise ValueError('Item ID and name cannot be empty')
    if item_id not in item_store:
        return False
    item_store[item_id]['name'] = name
    return True


# Function to delete an existing item
def delete(item_id: str) -> bool:
    if item_id in item_store:
        del item_store[item_id]
        return True
    return False
