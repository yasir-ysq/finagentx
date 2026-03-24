"""Azure Blob Storage provider."""

from __future__ import annotations

from typing import BinaryIO

from storage.base import StorageProvider


class AzureBlobStorageProvider(StorageProvider):
    """Store files in an Azure Blob Storage container.

    Requires the ``azure-storage-blob`` package
    (``pip install azure-storage-blob``).

    Authentication is handled via a connection string.  For production use you
    may wish to extend this to accept ``DefaultAzureCredential`` instead.

    Parameters
    ----------
    connection_string:
        Azure Storage account connection string.
    container:
        Blob container name.
    prefix:
        Optional blob-name prefix (e.g. ``"uploads/"``).  A trailing ``/`` is
        added automatically when missing.
    """

    def __init__(
        self, connection_string: str, container: str, prefix: str = ""
    ) -> None:
        try:
            from azure.storage.blob import BlobServiceClient
        except ImportError as exc:
            raise ImportError(
                "azure-storage-blob is required for Azure storage. "
                "Install it with: pip install azure-storage-blob"
            ) from exc

        self._prefix = prefix.rstrip("/") + "/" if prefix else ""
        self._container_name = container
        blob_service = BlobServiceClient.from_connection_string(connection_string)
        self._container = blob_service.get_container_client(container)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _blob_name(self, filename: str) -> str:
        return f"{self._prefix}{filename}"

    # ------------------------------------------------------------------
    # Core CRUD
    # ------------------------------------------------------------------

    def save(self, filename: str, data: bytes | BinaryIO) -> str:
        blob_client = self._container.get_blob_client(self._blob_name(filename))
        blob_client.upload_blob(data, overwrite=True)
        account = self._container.account_name
        return (
            f"https://{account}.blob.core.windows.net/"
            f"{self._container_name}/{self._blob_name(filename)}"
        )

    def read(self, filename: str) -> bytes:
        blob_client = self._container.get_blob_client(self._blob_name(filename))
        try:
            return blob_client.download_blob().readall()
        except Exception as exc:
            if "BlobNotFound" in str(exc):
                raise FileNotFoundError(
                    f"File not found in Azure: {self._container_name}/{self._blob_name(filename)}"
                ) from exc
            raise

    def delete(self, filename: str) -> bool:
        blob_client = self._container.get_blob_client(self._blob_name(filename))
        try:
            blob_client.delete_blob()
            return True
        except Exception as exc:
            if "BlobNotFound" in str(exc):
                return False
            raise

    def exists(self, filename: str) -> bool:
        blob_client = self._container.get_blob_client(self._blob_name(filename))
        try:
            blob_client.get_blob_properties()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def get_path(self, filename: str) -> str:
        account = self._container.account_name
        return (
            f"https://{account}.blob.core.windows.net/"
            f"{self._container_name}/{self._blob_name(filename)}"
        )

    def list_files(self, prefix: str = "") -> list[str]:
        full_prefix = f"{self._prefix}{prefix}"
        names: list[str] = []
        for blob in self._container.list_blobs(name_starts_with=full_prefix):
            name = blob.name.removeprefix(self._prefix)
            names.append(name)
        return sorted(names)
