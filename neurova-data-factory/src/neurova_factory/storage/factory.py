from neurova_factory.config import STORAGE_BACKEND, DATA_DIR
from neurova_factory.storage.local import LocalStorage

def get_storage():
    # V1: local only
    return LocalStorage(DATA_DIR)
