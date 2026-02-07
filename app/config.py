from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 네이버 오픈 API
    naver_client_id: str = ""
    naver_client_secret: str = ""

    # 네이버 검색광고 API
    naver_ad_api_key: str = ""
    naver_ad_secret_key: str = ""
    naver_ad_customer_id: str = ""

    # Rate limits (calls per second)
    searchad_rps: float = 0.5
    shopping_rps: float = 5.0
    datalab_rps: float = 0.5

    # 필터 기준
    min_search_volume: int = 5000
    min_product_count: int = 100
    top_k: int = 50

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
