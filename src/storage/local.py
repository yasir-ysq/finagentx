"""Local-filesystem storage provider."""

from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

from storage.base import StorageProvider


class LocalStorageProvider(StorageProvider):
    """Store files on the local filesystem.

    Parameters
    ----------
    base_dir:
        Absolute path to the directory where uploads are kept.
        Created automatically if it does not exist.
    """

    def __init__(self, base_dir: str) -> None:
        self._base = Path(base_dir)
        self._base.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Core CRUD
    # ------------------------------------------------------------------

    def save(self, filename: str, data: bytes | BinaryIO) -> str:
        dest = self._base / filename
        if isinstance(data, bytes):
            dest.write_bytes(data)
        else:
            with dest.open("wb") as fh:
                # Read in 8 KiB chunks to avoid loading huge files into memory.
                while chunk := data.read(8192):
                    fh.write(chunk)
        return str(dest)

    def read(self, filename: str) -> bytes:
        path = self._base / filename
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        return path.read_bytes()

    def delete(self, filename: str) -> bool:
        path = self._base / filename
        if path.exists():
            path.unlink()
            return True
        return False

    def exists(self, filename: str) -> bool:
        return (self._base / filename).exists()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def get_path(self, filename: str) -> str:
        return str(self._base / filename)

    def list_files(self, prefix: str = "") -> list[str]:
        return sorted(
            p.name
            for p in self._base.iterdir()
            if p.is_file() and p.name.startswith(prefix)
        )
