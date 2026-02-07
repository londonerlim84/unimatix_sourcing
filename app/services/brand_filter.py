import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

# 정보성 키워드 패턴 (쇼핑 의도 없음)
INFO_PATTERNS = re.compile(
    r"(방법|하는법|하는곳|뭐|왜|어떻게|차이|비교|후기|리뷰|추천|순위|의미|뜻|종류|"
    r"원인|증상|효과|부작용|가격비교|만들기|레시피|칼로리|영양|다이어트방법|"
    r"교체주기|교환주기|교환비용|수명|사용법|복용법|세탁법|보관법|"
    r"맛집|카페|데이트|가볼만한곳|볼거리|축제|여행|글램핑|렌트|대여|"
    r"시세|시세조회|전망|주가|식단표|갈라짐|"
    r"찌개$|볶음$|탕$|국$|구이$|조림$|무침$|나물$|찜$|보쌈$)",
)

# 비쇼핑성 키워드 (지역 서비스, 음식 레시피 등)
NON_SHOPPING = re.compile(
    r"^(서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|"
    r"전북|전남|경북|경남|제주|홍대|강남|이태원|명동|잠실|판교)",
)

# 영문 고유명사 단독 패턴 (브랜드일 가능성 높음)
ENGLISH_ONLY = re.compile(r"^[a-zA-Z]+$")

# 상표 기호 패턴
TRADEMARK = re.compile(r"[®™©]")


def load_brand_data() -> tuple[set[str], list[str]]:
    path = DATA_DIR / "brand_keywords.json"
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    brands = {b.lower() for b in data.get("brands", [])}
    patterns = data.get("patterns", [])
    return brands, patterns


_brands: set[str] | None = None
_patterns: list[str] | None = None


def _ensure_loaded() -> tuple[set[str], list[str]]:
    global _brands, _patterns
    if _brands is None:
        _brands, _patterns = load_brand_data()
    return _brands, _patterns


def is_brand_keyword(keyword: str) -> bool:
    """브랜드 키워드인지 판별."""
    brands, patterns = _ensure_loaded()
    kw_lower = keyword.lower().strip()

    # 정적 브랜드 목록 체크
    if kw_lower in brands:
        return True

    # 키워드에 브랜드명 포함 여부
    for brand in brands:
        if brand in kw_lower:
            return True

    # 패턴 매칭 (공식, 정품 등)
    for pat in patterns:
        if pat in kw_lower:
            return True

    # 상표 기호 포함
    if TRADEMARK.search(keyword):
        return True

    return False


def is_informational_keyword(keyword: str) -> bool:
    """정보성/비쇼핑성 키워드인지 판별."""
    if INFO_PATTERNS.search(keyword):
        return True
    if NON_SHOPPING.search(keyword):
        return True
    return False


def filter_keywords(keywords: list[str]) -> list[str]:
    """브랜드 키워드와 정보성 키워드를 제외한 목록 반환."""
    return [
        kw
        for kw in keywords
        if not is_brand_keyword(kw) and not is_informational_keyword(kw)
    ]
