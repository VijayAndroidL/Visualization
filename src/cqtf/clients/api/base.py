"""HTTP client with auth, bounded retries, logging and typed responses."""

import logging
from typing import Any

import httpx
from pydantic import BaseModel, SecretStr

from cqtf.core.retry import pause

log = logging.getLogger(__name__)

RETRYABLE_STATUS = frozenset({502, 503, 504})


class ApiError(Exception):
    def __init__(self, response: httpx.Response) -> None:
        self.status_code = response.status_code
        request = response.request
        super().__init__(
            f"{request.method} {request.url.path} returned {response.status_code}: "
            f"{response.text[:500]}"
        )


class ApiClient:
    """Only GET is retried: repeating a write could create duplicates or hide a defect."""

    def __init__(
        self,
        base_url: str,
        *,
        token: SecretStr | None = None,
        transport: httpx.BaseTransport | None = None,
        retries: int = 2,
        backoff_s: float = 0.5,
    ) -> None:
        headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
        self._http = httpx.Client(
            base_url=base_url, headers=headers, transport=transport, timeout=30
        )
        self._retries = retries
        self._backoff_s = backoff_s

    def get[M: BaseModel](self, path: str, model: type[M]) -> M:
        return model.model_validate_json(self._request("GET", path).content)

    def post[M: BaseModel](self, path: str, body: dict[str, Any], model: type[M]) -> M:
        return model.model_validate_json(self._request("POST", path, json=body).content)

    def delete(self, path: str) -> None:
        self._request("DELETE", path)

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        retries = self._retries if method == "GET" else 0
        for attempt in range(retries + 1):
            last = attempt == retries
            try:
                response = self._http.request(method, path, **kwargs)
            except httpx.TransportError as error:
                if last:
                    raise
                reason = type(error).__name__
            else:
                # Headers and bodies may hold secrets, so log neither.
                log.info("%s %s -> %s", method, path, response.status_code)
                if response.is_success:
                    return response
                if last or response.status_code not in RETRYABLE_STATUS:
                    raise ApiError(response)
                reason = str(response.status_code)
            log.warning("Retry %d of %s %s after %s", attempt + 1, method, path, reason)
            pause(self._backoff_s * 2**attempt)
        raise AssertionError("unreachable")
