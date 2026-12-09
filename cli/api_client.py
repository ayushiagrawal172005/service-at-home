"""HTTP access to the Service at Home API."""

from typing import Any

import httpx


class ApiError(Exception):
    """A request failed; the message is safe to show to the user."""


class ApiClient:
    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None) -> None:
        self._base_url = base_url
        self._http = httpx.Client(base_url=base_url, timeout=10.0, transport=transport)

    def get(self, path: str) -> Any:
        return self._send("GET", path)

    def _send(self, method: str, path: str) -> Any:
        try:
            response = self._http.request(method, path)
        except httpx.ConnectError as error:
            raise ApiError(
                f"Cannot reach the server at {self._base_url}. Start it with: sah-server run"
            ) from error
        except httpx.TimeoutException as error:
            raise ApiError("The server took too long to respond. Please try again.") from error
        if response.is_error:
            raise ApiError(f"The server responded with an error ({response.status_code}).")
        return response.json()
