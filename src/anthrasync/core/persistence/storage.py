"""Object storage for original documents.

Offline: write bytes under ``STORAGE_DIR`` and keep the path in Postgres.
Live: upload to a Supabase Storage bucket. Both return the same ``storage_path``
string, so callers are storage-agnostic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from anthrasync.config import settings
from anthrasync.core.logging import get_logger

log = get_logger(__name__)


@runtime_checkable
class ObjectStore(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> str: ...
    def get(self, storage_path: str) -> bytes: ...


class FsStore:
    def __init__(self, root: str | None = None):
        self.root = Path(root or settings.storage_dir)

    def put(self, key: str, data: bytes, content_type: str) -> str:
        dest = self.root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return str(dest)

    def get(self, storage_path: str) -> bytes:
        return Path(storage_path).read_bytes()


class SupabaseStore:
    def __init__(self):
        from supabase import create_client  # optional dep in live mode

        self.bucket = settings.supabase_storage_bucket
        self._client = create_client(settings.supabase_url, settings.supabase_service_key)

    def put(self, key: str, data: bytes, content_type: str) -> str:
        self._client.storage.from_(self.bucket).upload(
            key, data, {"content-type": content_type, "upsert": "true"}
        )
        return f"{self.bucket}/{key}"

    def get(self, storage_path: str) -> bytes:
        _, _, key = storage_path.partition("/")
        return self._client.storage.from_(self.bucket).download(key)


def get_object_store() -> ObjectStore:
    if settings.is_offline or not settings.supabase_url:
        return FsStore()
    return SupabaseStore()
