"""Cliente de la API REST de Jellyfin (biblioteca única, v0.4).

La clave de API se lee de una variable de entorno, nunca del repositorio.
"""

from __future__ import annotations

import os

import httpx


class JellyfinNotConfigured(Exception):
    pass


class JellyfinService:
    def __init__(self, url: str, api_key_env: str = "JELLYFIN_API_KEY") -> None:
        self._url = url.rstrip("/")
        self._api_key_env = api_key_env

    @property
    def _api_key(self) -> str:
        key = os.environ.get(self._api_key_env)
        if not key:
            raise JellyfinNotConfigured(f"Define la variable de entorno {self._api_key_env}")
        return key

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f'MediaBrowser Token="{self._api_key}"'}

    async def list_items(self, parent_id: str | None = None, limit: int = 50) -> list[dict]:
        params: dict[str, str | int] = {
            "Recursive": "true",
            "IncludeItemTypes": "Movie,Series,Episode,Video",
            "Fields": "Overview,PrimaryImageAspectRatio",
            "Limit": limit,
        }
        if parent_id:
            params["ParentId"] = parent_id
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{self._url}/Items", params=params, headers=self._headers())
            r.raise_for_status()
            return [
                {
                    "id": item["Id"],
                    "name": item.get("Name"),
                    "type": item.get("Type"),
                    "overview": item.get("Overview"),
                }
                for item in r.json().get("Items", [])
            ]

    def stream_url(self, media_id: str) -> str:
        return f"{self._url}/Videos/{media_id}/stream?static=true&api_key={self._api_key}"

    def image_url(self, media_id: str) -> str:
        return f"{self._url}/Items/{media_id}/Images/Primary"
