"""Abstract base class for pluggable storage backends."""

from abc import ABC, abstractmethod
from typing import BinaryIO


class StorageProvider(ABC):
    """Interface that every storage backend must implement.

    Concrete implementations live alongside this file:
    - ``LocalStorageProvider``  – filesystem (default for development)
    - ``S3StorageProvider``     – Amazon S3
    - ``GCSStorageProvider``    – Google Cloud Storage
    - ``AzureBlobStorageProvider`` – Azure Blob Storage

    All public methods work with *logical filenames* (e.g. ``"payslip.pdf"``).
    The provider translates that into the physical location (path, key, blob
    name, …) internally.
    """

    # ------------------------------------------------------------------
    # Core CRUD
    # ------------------------------------------------------------------

    @abstractmethod
    def save(self, filename: str, data: bytes | BinaryIO) -> str:
        """Persist *data* under *filename*.

        Parameters
        ----------
        filename:
            Logical file name (no directory component).
        data:
            Raw bytes **or** a file-like object opened in binary mode.

        Returns
        -------
        str
            A canonical reference to the stored object (local path, S3 URI,
            ``gs://`` URI, etc.).
        """

    @abstractmethod
    def read(self, filename: str) -> bytes:
        """Return the full content of *filename* as bytes.

        Raises
        ------
        FileNotFoundError
            If the file does not exist in the backend.
        """

    @abstractmethod
    def delete(self, filename: str) -> bool:
        """Remove *filename* from the backend.

        Returns
        -------
        bool
            ``True`` if the file was deleted, ``False`` if it did not exist.
        """

    @abstractmethod
    def exists(self, filename: str) -> bool:
        """Return ``True`` when *filename* is present in the backend."""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @abstractmethod
    def get_path(self, filename: str) -> str:
        """Return the canonical reference for *filename*.

        For local storage this is an absolute filesystem path; for cloud
        providers it is the full URI (``s3://…``, ``gs://…``,
        ``https://….blob.core.windows.net/…``).
        """

    @abstractmethod
    def list_files(self, prefix: str = "") -> list[str]:
        """List logical filenames, optionally filtered by *prefix*."""
