"""Local disk implementation of StorageBackend."""

from io import BytesIO
from pathlib import Path

from app.core.config import settings
from app.storage.base import StorageBackend


class LocalStorage(StorageBackend):
    """Stores files on the local filesystem under STORAGE_LOCAL_PATH."""

    def __init__(self) -> None:
        self.root = Path(settings.storage_local_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        """Resolve key to an absolute path, rejecting traversal attempts."""
        # Prevent path traversal
        if ".." in key.split("/"):
            raise ValueError(f"Invalid key: {key!r} — path traversal not allowed")
        full = (self.root / key).resolve()
        if not str(full).startswith(str(self.root)):
            raise ValueError(f"Invalid key: {key!r} — resolved path outside root")
        return full

    async def put(self, key: str, data: bytes, content_type: str | None = None) -> None:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    async def get(self, key: str) -> BytesIO:
        path = self._resolve(key)
        if not path.exists():
            raise FileNotFoundError(f"Storage key not found: {key!r}")
        return BytesIO(path.read_bytes())

    async def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            path.unlink()

    async def exists(self, key: str) -> bool:
        path = self._resolve(key)
        return path.exists()

    async def list(self, prefix: str) -> list[str]:
        dir_path = self._resolve(prefix)
        if not dir_path.is_dir():
            return []
        keys: list[str] = []
        for abs_path in dir_path.rglob("*"):
            if abs_path.is_file():
                rel = str(abs_path.relative_to(self.root))
                keys.append(rel)
        return sorted(keys)
