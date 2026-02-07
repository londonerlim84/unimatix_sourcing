import asyncio
import time

import httpx


class RateLimiter:
    """Token-bucket rate limiter."""

    def __init__(self, calls_per_second: float):
        self._interval = 1.0 / calls_per_second if calls_per_second > 0 else 0
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            wait = self._interval - (now - self._last_call)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call = time.monotonic()


class NaverBaseClient:
    """공통 HTTP 클라이언트 with rate limit + retry."""

    BASE_URL: str = ""
    MAX_RETRIES = 3
    RETRY_BACKOFF = 1.0

    def __init__(self, rate_limiter: RateLimiter, headers: dict | None = None):
        self._limiter = rate_limiter
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers=headers or {},
            timeout=30.0,
        )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: dict | None = None,
        extra_headers: dict | None = None,
    ) -> dict | list:
        for attempt in range(self.MAX_RETRIES):
            await self._limiter.acquire()
            try:
                resp = await self._client.request(
                    method,
                    path,
                    params=params,
                    json=json_body,
                    headers=extra_headers or {},
                )
                if resp.status_code == 429:
                    wait = self.RETRY_BACKOFF * (2**attempt)
                    await asyncio.sleep(wait)
                    continue
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError:
                if attempt == self.MAX_RETRIES - 1:
                    raise
                await asyncio.sleep(self.RETRY_BACKOFF * (2**attempt))
            except httpx.RequestError:
                if attempt == self.MAX_RETRIES - 1:
                    raise
                await asyncio.sleep(self.RETRY_BACKOFF * (2**attempt))
        return {}

    async def close(self) -> None:
        await self._client.aclose()
