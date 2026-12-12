"""HTTP access to the Service at Home API."""

from typing import Any

import httpx


class ApiError(Exception):
    """A request failed; the message is safe to show to the user."""


class ApiClient:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url
        self._http = httpx.Client(base_url=base_url, timeout=10.0, transport=transport)
        if token:
            self.use_token(token)

    def use_token(self, token: str) -> None:
        self._http.headers["Authorization"] = f"Bearer {token}"

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Query parameters left empty are not sent."""
        given = {name: value for name, value in (params or {}).items() if value not in (None, "")}
        return self._send("GET", path, params=given or None)

    def post(self, path: str, body: dict[str, Any] | None = None) -> Any:
        return self._send("POST", path, body)

    def put(self, path: str, body: dict[str, Any]) -> Any:
        return self._send("PUT", path, body)

    def delete(self, path: str) -> None:
        self._send("DELETE", path)

    def _send(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = self._http.request(method, path, json=body, params=params)
        except httpx.ConnectError as error:
            raise ApiError(
                f"Cannot reach the server at {self._base_url}. Start it with: sah-server run"
            ) from error
        except httpx.TimeoutException as error:
            raise ApiError("The server took too long to respond. Please try again.") from error
        if response.is_error:
            raise ApiError(_error_message(response))
        return response.json() if response.content else None


def _error_message(response: httpx.Response) -> str:
    try:
        return str(response.json()["error"]["message"])
    except (ValueError, KeyError, TypeError):
        return f"The server responded with an error ({response.status_code})."
