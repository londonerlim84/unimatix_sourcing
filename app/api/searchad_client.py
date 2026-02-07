import base64
import hashlib
import hmac
import time

from app.api.naver_base import NaverBaseClient, RateLimiter
from app.config import settings


class SearchAdClient(NaverBaseClient):
    """네이버 검색광고 API 클라이언트 (HMAC-SHA256 인증)."""

    BASE_URL = "https://api.searchad.naver.com"

    def __init__(self) -> None:
        limiter = RateLimiter(settings.searchad_rps)
        super().__init__(limiter)

    def _generate_signature(self, timestamp: str, method: str, uri: str) -> str:
        message = f"{timestamp}.{method}.{uri}"
        sign = hmac.new(
            settings.naver_ad_secret_key.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return base64.b64encode(sign).decode("utf-8")

    def _auth_headers(self, method: str, uri: str) -> dict:
        timestamp = str(int(time.time() * 1000))
        signature = self._generate_signature(timestamp, method, uri)
        return {
            "X-Timestamp": timestamp,
            "X-API-KEY": settings.naver_ad_api_key,
            "X-Customer": settings.naver_ad_customer_id,
            "X-Signature": signature,
        }

    async def get_related_keywords(
        self, seed_keyword: str, include_stats: bool = True
    ) -> list[dict]:
        """키워드 도구 API로 연관 키워드 + 검색수/경쟁강도 조회.

        Returns list of dicts with keys:
        - relKeyword, monthlyPcQcCnt, monthlyMobileQcCnt, compIdx
        """
        uri = "/keywordstool"
        params = {
            "hintKeywords": seed_keyword,
            "showDetail": "1" if include_stats else "0",
        }
        headers = self._auth_headers("GET", uri)
        data = await self._request("GET", uri, params=params, extra_headers=headers)
        if isinstance(data, dict):
            return data.get("keywordList", [])
        return []

    async def get_related_keywords_batch(
        self, seed_keywords: list[str]
    ) -> list[dict]:
        """여러 시드 키워드를 한 번에 조회 (최대 5개씩 묶어서)."""
        all_results: list[dict] = []
        # API allows up to 5 hint keywords comma-separated
        batch_size = 5
        for i in range(0, len(seed_keywords), batch_size):
            batch = seed_keywords[i : i + batch_size]
            hint = ",".join(batch)
            results = await self.get_related_keywords(hint)
            all_results.extend(results)
        return all_results
