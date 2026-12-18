from item_service import ItemService

item_service = ItemService()

if __name__ == '__main__':
    # Example usage
    print(item_service.create('A1', 'Alpha'))
    print(item_service.read('A1'))
    print(item_service.update('A1', 'Beta'))
    print(item_service.delete('A1'))
    print(item_service.delete('A1'))
