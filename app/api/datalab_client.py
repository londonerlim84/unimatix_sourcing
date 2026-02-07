from app.api.naver_base import NaverBaseClient, RateLimiter
from app.config import settings


class DataLabClient(NaverBaseClient):
    """네이버 데이터랩 쇼핑인사이트 API 클라이언트."""

    BASE_URL = "https://openapi.naver.com"

    def __init__(self) -> None:
        limiter = RateLimiter(settings.datalab_rps)
        headers = {
            "X-Naver-Client-Id": settings.naver_client_id,
            "X-Naver-Client-Secret": settings.naver_client_secret,
        }
        super().__init__(limiter, headers=headers)

    async def get_category_keywords(
        self,
        category_id: str,
        category_name: str,
        time_unit: str = "month",
        top_n: int = 20,
    ) -> list[str]:
        """데이터랩 쇼핑인사이트 - 카테고리별 인기 키워드 조회.

        /v1/datalab/shopping/category/keywords 엔드포인트 사용.
        """
        import datetime

        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=30)

        body = {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "timeUnit": time_unit,
            "category": category_id,
            "device": "",
            "gender": "",
            "ages": [],
        }

        try:
            data = await self._request(
                "POST",
                "/v1/datalab/shopping/category/keywords",
                json_body=body,
            )
        except Exception:
            # Fallback: 카테고리명 자체를 시드로 반환
            return [category_name]

        keywords: list[str] = []
        if isinstance(data, dict):
            results = data.get("results", [])
            for result in results:
                for item in result.get("data", []):
                    kw = item.get("keyword", "")
                    if kw:
                        keywords.append(kw)
        return keywords[:top_n] if keywords else [category_name]

    async def get_category_click_keywords(
        self,
        category_id: str,
        category_name: str,
        top_n: int = 20,
    ) -> list[str]:
        """데이터랩 쇼핑인사이트 - 카테고리 클릭 트렌드 키워드.

        /v1/datalab/shopping/category/keyword/age 등의 엔드포인트 사용.
        이 API가 지원되지 않으면 카테고리명을 반환.
        """
        import datetime

        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=30)

        body = {
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "timeUnit": "month",
            "category": category_id,
            "keyword": category_name,
            "device": "",
            "gender": "",
            "ages": [],
        }

        try:
            data = await self._request(
                "POST",
                "/v1/datalab/shopping/category/keyword/age",
                json_body=body,
            )
        except Exception:
            return [category_name]

        # 이 엔드포인트는 트렌드 데이터 반환. 키워드 목록이 아닌 경우 fallback.
        return [category_name]
