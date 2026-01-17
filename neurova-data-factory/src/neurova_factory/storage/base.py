from abc import ABC, abstractmethod
from typing import Iterable

class Storage(ABC):
    @abstractmethod
    def list_jsonl(self, prefix: str) -> list[str]:
        ...

    @abstractmethod
    def read_jsonl_bytes(self, path: str) -> Iterable[bytes]:
        ...

    @abstractmethod
    def append_bytes(self, path: str, content: bytes) -> None:
        ...

    @abstractmethod
    def write_bytes(self, path: str, content: bytes) -> None:
        ...
