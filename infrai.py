"""Small typed-enough REST client for the two Infrai capabilities used here."""
import os
import time
from typing import Any

import requests


class InfraiError(RuntimeError):
    """An ordinary Infrai envelope rejection."""

    def __init__(self, error: dict[str, Any], status: int):
        self.error = error
        self.status = status
        super().__init__(str(error))


class Infrai:
    def __init__(self, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.base_url = base_url.rstrip("/")
        self.key = os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.key}"}
        for attempt in range(4):
            response = requests.request(
                method=method, url=f"{self.base_url}{path}", headers=headers,
                timeout=30, **kwargs
            )
            envelope = response.json()
            if not envelope.get("ok"):
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(envelope.get("error") or {}, response.status_code)
            if response.status_code >= 500:
                raise requests.HTTPError(f"Infrai server response: {response.status_code}")
            return envelope.get("data") or {}
        raise requests.HTTPError("Infrai request was not completed")

    def cron_create(self, cron_expr: str, task: str) -> dict[str, Any]:
        return self._request("POST", "/cron/create", json={"cron_expr": cron_expr, "task": task})

    def storage_bucket_create(self, name: str) -> dict[str, Any]:
        return self._request("POST", "/storage/bucket/create", json={"name": name})

    def storage_object_presign(self, bucket: str, key: str, content_type: str) -> dict[str, Any]:
        body = {
            "op": "put", "content_type": content_type, "expires_seconds": 900,
            "idempotency_key": f"{bucket}:{key}",
        }
        return self._request("POST", f"/storage/object/presign/{bucket}/{key}", json=body)


class _Cron:
    def __init__(self, client: Infrai) -> None:
        self.client = client

    def create(self, *, cron_expr: str, task: str) -> dict[str, Any]:
        return self.client.cron_create(cron_expr, task)


class _StorageObject:
    def __init__(self, client: Infrai) -> None:
        self.client = client

    def presign(self, bucket: str, key: str, *, content_type: str) -> dict[str, Any]:
        return self.client.storage_object_presign(bucket, key, content_type)


class _StorageBucket:
    def __init__(self, client: Infrai) -> None:
        self.client = client

    def create(self, *, name: str) -> dict[str, Any]:
        return self.client.storage_bucket_create(name)


class InfraiSurface:
    def __init__(self, client: Infrai) -> None:
        self.cron = _Cron(client)
        self.storage = type("Storage", (), {
            "bucket": _StorageBucket(client), "object": _StorageObject(client)
        })()


def surface() -> InfraiSurface:
    return InfraiSurface(Infrai())

