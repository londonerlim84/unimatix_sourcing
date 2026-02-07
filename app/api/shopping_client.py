from app.api.naver_base import NaverBaseClient, RateLimiter
from app.config import settings


class ShoppingClient(NaverBaseClient):
    """네이버 쇼핑검색 API 클라이언트 (/v1/search/shop)."""

    BASE_URL = "https://openapi.naver.com"

    def __init__(self) -> None:
        limiter = RateLimiter(settings.shopping_rps)
        headers = {
            "X-Naver-Client-Id": settings.naver_client_id,
            "X-Naver-Client-Secret": settings.naver_client_secret,
        }
        super().__init__(limiter, headers=headers)

    async def get_product_count(self, keyword: str) -> int:
        """키워드로 쇼핑 검색하여 총 상품수(total) 반환."""
        data = await self._request(
            "GET",
            "/v1/search/shop.json",
            params={"query": keyword, "display": 1},
        )
        if isinstance(data, dict):
            return data.get("total", 0)
        return 0

    async def get_product_counts_batch(
        self, keywords: list[str]
    ) -> dict[str, int]:
        """여러 키워드의 상품수를 조회. Rate limit에 의해 순차 호출."""
        counts: dict[str, int] = {}
        for kw in keywords:
            counts[kw] = await self.get_product_count(kw)
        return counts
