"""Google Cloud Storage provider."""

from __future__ import annotations

from typing import BinaryIO

from storage.base import StorageProvider


class GCSStorageProvider(StorageProvider):
    """Store files in a Google Cloud Storage bucket.

    Requires the ``google-cloud-storage`` package
    (``pip install google-cloud-storage``).

    Parameters
    ----------
    bucket:
        GCS bucket name.
    prefix:
        Optional blob-name prefix (e.g. ``"uploads/"``).  A trailing ``/`` is
        added automatically when missing.
    """

    def __init__(self, bucket: str, prefix: str = "") -> None:
        try:
            from google.cloud import storage as gcs_lib  # noqa: F811
        except ImportError as exc:
            raise ImportError(
                "google-cloud-storage is required for GCS storage. "
                "Install it with: pip install google-cloud-storage"
            ) from exc

        self._prefix = prefix.rstrip("/") + "/" if prefix else ""
        client = gcs_lib.Client()
        self._bucket = client.bucket(bucket)
        self._bucket_name = bucket

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _blob_name(self, filename: str) -> str:
        return f"{self._prefix}{filename}"

    # ------------------------------------------------------------------
    # Core CRUD
    # ------------------------------------------------------------------

    def save(self, filename: str, data: bytes | BinaryIO) -> str:
        blob = self._bucket.blob(self._blob_name(filename))
        if isinstance(data, bytes):
            blob.upload_from_string(data)
        else:
            blob.upload_from_file(data)
        return f"gs://{self._bucket_name}/{self._blob_name(filename)}"

    def read(self, filename: str) -> bytes:
        blob = self._bucket.blob(self._blob_name(filename))
        if not blob.exists():
            raise FileNotFoundError(
                f"File not found in GCS: gs://{self._bucket_name}/{self._blob_name(filename)}"
            )
        return blob.download_as_bytes()

    def delete(self, filename: str) -> bool:
        blob = self._bucket.blob(self._blob_name(filename))
        if not blob.exists():
            return False
        blob.delete()
        return True

    def exists(self, filename: str) -> bool:
        return self._bucket.blob(self._blob_name(filename)).exists()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def get_path(self, filename: str) -> str:
        return f"gs://{self._bucket_name}/{self._blob_name(filename)}"

    def list_files(self, prefix: str = "") -> list[str]:
        full_prefix = f"{self._prefix}{prefix}"
        names: list[str] = []
        for blob in self._bucket.list_blobs(prefix=full_prefix):
            name = blob.name.removeprefix(self._prefix)
            names.append(name)
        return sorted(names)
