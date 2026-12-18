import threading

class ConcurrentAccessHandler:
    def __init__(self):
        self.locks = {}

    def acquire_lock(self, id: str) -> None:
        if id not in self.locks:
            self.locks[id] = threading.Lock()
        self.locks[id].acquire()

    def release_lock(self, id: str) -> None:
        if id in self.locks:
            self.locks[id].release()
