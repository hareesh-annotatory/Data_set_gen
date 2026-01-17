import os
from neurova_factory.storage.base import Storage

class LocalStorage(Storage):
    def __init__(self, base_dir: str):
        self.base_dir = base_dir

    def _abs(self, path: str) -> str:
        if path.startswith("./"):
            path = path[2:]
        return os.path.join(self.base_dir, path) if not path.startswith(self.base_dir) else path

    def list_jsonl(self, prefix: str) -> list[str]:
        abs_prefix = self._abs(prefix)
        out = []
        for root, _, files in os.walk(abs_prefix):
            for f in files:
                if f.endswith(".jsonl"):
                    out.append(os.path.join(root, f))
        return out

    def read_jsonl_bytes(self, path: str):
        with open(path, "rb") as f:
            for line in f:
                yield line

    def append_bytes(self, path: str, content: bytes) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "ab") as f:
            f.write(content)

    def write_bytes(self, path: str, content: bytes) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
