from __future__ import annotations

from pydantic import BaseModel


class CategoryInfo(BaseModel):
    id: str
    name: str
    param: str  # DataLab API용 카테고리 파라미터
    seeds: list[str] = []  # 시드 키워드 목록


class KeywordResult(BaseModel):
    keyword: str
    category: str = ""
    monthly_search_pc: int = 0
    monthly_search_mobile: int = 0
    total_search: int = 0
    product_count: int = 0
    competition: str = ""  # 높음/중간/낮음
    competition_value: float = 0.0
    opportunity_score: float = 0.0  # 검색수 / 상품수 비율


class ResearchProgress(BaseModel):
    status: str = "idle"  # idle, running, done, error
    step: str = ""
    current: int = 0
    total: int = 0
    message: str = ""
    results: list[KeywordResult] = []
