"""Amazon S3 storage provider."""

from __future__ import annotations

from typing import BinaryIO

from storage.base import StorageProvider


class S3StorageProvider(StorageProvider):
    """Store files in an Amazon S3 bucket.

    Requires the ``boto3`` package (``pip install boto3``).

    Parameters
    ----------
    bucket:
        S3 bucket name.
    prefix:
        Optional key prefix (e.g. ``"uploads/"``).  A trailing ``/`` is added
        automatically when missing.
    region:
        AWS region name (e.g. ``"us-east-1"``).  Falls back to the
        ``AWS_DEFAULT_REGION`` environment variable / boto3 defaults.
    """

    def __init__(
        self, bucket: str, prefix: str = "", region: str | None = None
    ) -> None:
        try:
            import boto3
        except ImportError as exc:
            raise ImportError(
                "boto3 is required for S3 storage. Install it with: pip install boto3"
            ) from exc

        self._bucket_name = bucket
        self._prefix = prefix.rstrip("/") + "/" if prefix else ""
        self._s3 = boto3.client("s3", region_name=region)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _key(self, filename: str) -> str:
        return f"{self._prefix}{filename}"

    # ------------------------------------------------------------------
    # Core CRUD
    # ------------------------------------------------------------------

    def save(self, filename: str, data: bytes | BinaryIO) -> str:
        key = self._key(filename)
        if isinstance(data, bytes):
            self._s3.put_object(Bucket=self._bucket_name, Key=key, Body=data)
        else:
            self._s3.upload_fileobj(data, self._bucket_name, key)
        return f"s3://{self._bucket_name}/{key}"

    def read(self, filename: str) -> bytes:
        key = self._key(filename)
        try:
            response = self._s3.get_object(Bucket=self._bucket_name, Key=key)
            return response["Body"].read()
        except self._s3.exceptions.NoSuchKey as exc:
            raise FileNotFoundError(
                f"File not found in S3: s3://{self._bucket_name}/{key}"
            ) from exc

    def delete(self, filename: str) -> bool:
        key = self._key(filename)
        if not self.exists(filename):
            return False
        self._s3.delete_object(Bucket=self._bucket_name, Key=key)
        return True

    def exists(self, filename: str) -> bool:
        key = self._key(filename)
        try:
            self._s3.head_object(Bucket=self._bucket_name, Key=key)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def get_path(self, filename: str) -> str:
        return f"s3://{self._bucket_name}/{self._key(filename)}"

    def list_files(self, prefix: str = "") -> list[str]:
        full_prefix = f"{self._prefix}{prefix}"
        paginator = self._s3.get_paginator("list_objects_v2")
        names: list[str] = []
        for page in paginator.paginate(Bucket=self._bucket_name, Prefix=full_prefix):
            for obj in page.get("Contents", []):
                # Strip the common prefix to return logical filenames.
                name = obj["Key"].removeprefix(self._prefix)
                names.append(name)
        return sorted(names)
