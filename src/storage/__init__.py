"""Pluggable file-storage layer.

Usage::

    from storage import get_storage

    storage = get_storage()          # uses settings from config.py / .env
    ref = storage.save("payslip.pdf", raw_bytes)
    data = storage.read("payslip.pdf")
    storage.delete("payslip.pdf")

To switch backends, set ``STORAGE_BACKEND`` in your ``.env`` file:

- ``local``  – Local filesystem  (default, for development)
- ``s3``     – Amazon S3         (requires ``boto3``)
- ``gcs``    – Google Cloud Storage (requires ``google-cloud-storage``)
- ``azure``  – Azure Blob Storage  (requires ``azure-storage-blob``)
"""

from __future__ import annotations

from functools import lru_cache

from storage.base import StorageProvider


@lru_cache(maxsize=1)
def get_storage() -> StorageProvider:
    """Return a singleton ``StorageProvider`` based on application settings.

    The provider is built once and cached for the lifetime of the process.
    """
    from config import settings  # deferred import to avoid circular deps

    backend = settings.storage_backend

    if backend == "local":
        from storage.local import LocalStorageProvider

        return LocalStorageProvider(base_dir=settings.storage_local_dir)

    if backend == "s3":
        from storage.s3 import S3StorageProvider

        return S3StorageProvider(
            bucket=settings.storage_s3_bucket,
            prefix=settings.storage_s3_prefix,
            region=settings.storage_s3_region,
        )

    if backend == "gcs":
        from storage.gcs import GCSStorageProvider

        return GCSStorageProvider(
            bucket=settings.storage_gcs_bucket,
            prefix=settings.storage_gcs_prefix,
        )

    if backend == "azure":
        from storage.azure import AzureBlobStorageProvider

        return AzureBlobStorageProvider(
            connection_string=settings.storage_azure_connection_string,
            container=settings.storage_azure_container,
            prefix=settings.storage_azure_prefix,
        )

    raise ValueError(
        f"Unknown STORAGE_BACKEND={backend!r}. "
        "Supported values: local, s3, gcs, azure"
    )


__all__ = ["StorageProvider", "get_storage"]
