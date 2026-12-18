class ItemValidator:
    def validate_id(self, id: str) -> None:
        if not id:
            raise ValueError('Empty ID is not allowed')

    def validate_name(self, name: str) -> None:
        if not name:
            raise ValueError('Empty name is not allowed')
