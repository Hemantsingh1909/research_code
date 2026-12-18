import json

storage_path = None

def configure_storage(path: str) -> None:
    global storage_path
    storage_path = path
