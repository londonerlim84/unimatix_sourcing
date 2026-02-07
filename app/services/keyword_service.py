import json
import logging
from pathlib import Path

from app.api.searchad_client import SearchAdClient
from app.api.shopping_client import ShoppingClient
from app.config import settings
from app.models import CategoryInfo, KeywordResult, ResearchProgress
from app.services.brand_filter import is_brand_keyword, is_informational_keyword

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
logger = logging.getLogger(__name__)

# 전역 진행 상태
progress = ResearchProgress()


def load_categories() -> list[CategoryInfo]:
    path = DATA_DIR / "categories.json"
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [CategoryInfo(**c) for c in data]


async def run_research() -> list[KeywordResult]:
    """전체 키워드 발굴 파이프라인 실행."""
    global progress
    progress = ResearchProgress(status="running")

    searchad = SearchAdClient()
    shopping = ShoppingClient()

    try:
        # Step 1: 카테고리 + 시드 키워드 로드
        categories = load_categories()
        seed_keywords: list[tuple[str, str]] = []  # (keyword, category_name)
        for cat in categories:
            for seed in cat.seeds:
                seed_keywords.append((seed, cat.name))

        logger.info(f"시드 키워드 {len(seed_keywords)}개 로드 완료")

        # Step 2: 연관 키워드 확장 (검색광고 API)
        progress.step = "연관 키워드 확장"
        unique_seeds = list({kw for kw, _ in seed_keywords})
        seed_to_category = {}
        for kw, cat in seed_keywords:
            seed_to_category.setdefault(kw, cat)

        progress.total = len(unique_seeds)
        progress.message = f"{len(unique_seeds)}개 시드 키워드로 연관 키워드 확장 중..."

        all_keyword_data: dict[str, dict] = {}

        batch_size = 5
        for i in range(0, len(unique_seeds), batch_size):
            batch = unique_seeds[i : i + batch_size]
            progress.current = min(i + batch_size, len(unique_seeds))
            try:
                results = await searchad.get_related_keywords_batch(batch)
                for item in results:
                    kw = item.get("relKeyword", "")
                    if not kw:
                        continue
                    pc = _parse_count(item.get("monthlyPcQcCnt", 0))
                    mobile = _parse_count(item.get("monthlyMobileQcCnt", 0))
                    total = pc + mobile
                    comp_idx = item.get("compIdx", "")

                    # 카테고리 매핑
                    cat_name = ""
                    for seed in batch:
                        if seed in kw or kw in seed:
                            cat_name = seed_to_category.get(seed, "")
                            break
                    if not cat_name:
                        cat_name = seed_to_category.get(batch[0], "")

                    if kw not in all_keyword_data or total > all_keyword_data[kw].get("total_search", 0):
                        all_keyword_data[kw] = {
                            "keyword": kw,
                            "category": cat_name,
                            "monthly_search_pc": pc,
                            "monthly_search_mobile": mobile,
                            "total_search": total,
                            "competition": comp_idx,
                        }
            except Exception as e:
                logger.warning(f"키워드 배치 조회 실패: {e}")

        logger.info(f"연관 키워드 {len(all_keyword_data)}개 수집 완료")

        # Step 3: 필터 적용
        progress.step = "필터링"
        progress.message = f"{len(all_keyword_data)}개 키워드 필터링 중..."

        filtered: list[dict] = []
        for kw, data in all_keyword_data.items():
            if data["total_search"] < settings.min_search_volume:
                continue
            if is_informational_keyword(kw):
                continue
            if is_brand_keyword(kw):
                continue
            filtered.append(data)

        logger.info(f"필터 후 {len(filtered)}개 키워드 남음")

        # Step 4: 상품수 조회 (쇼핑검색 API)
        progress.step = "상품수 조회"
        progress.total = len(filtered)
        progress.current = 0
        progress.message = f"{len(filtered)}개 키워드 상품수 조회 중..."

        for i, data in enumerate(filtered):
            progress.current = i + 1
            try:
                count = await shopping.get_product_count(data["keyword"])
                data["product_count"] = count
            except Exception as e:
                logger.warning(f"상품수 조회 실패 ({data['keyword']}): {e}")
                data["product_count"] = 0

        # 상품수 100개 이상만 (쇼핑성 신호)
        filtered = [d for d in filtered if d["product_count"] >= settings.min_product_count]

        # Step 5: 경쟁강도 계산 및 랭킹
        progress.step = "랭킹 계산"
        progress.message = "경쟁강도 계산 및 TOP 50 선정 중..."

        results: list[KeywordResult] = []
        for data in filtered:
            comp_value = _competition_to_value(data.get("competition", ""))
            product_count = data["product_count"]
            total_search = data["total_search"]
            opportunity = total_search / product_count if product_count > 0 else 0

            results.append(
                KeywordResult(
                    keyword=data["keyword"],
                    category=data.get("category", ""),
                    monthly_search_pc=data["monthly_search_pc"],
                    monthly_search_mobile=data["monthly_search_mobile"],
                    total_search=total_search,
                    product_count=product_count,
                    competition=data.get("competition", ""),
                    competition_value=comp_value,
                    opportunity_score=round(opportunity, 2),
                )
            )

        results.sort(key=lambda r: r.opportunity_score, reverse=True)
        results = results[: settings.top_k]

        progress.status = "done"
        progress.step = "완료"
        progress.message = f"TOP {len(results)}개 키워드 선정 완료!"
        progress.results = results

        return results

    except Exception as e:
        logger.error(f"조사 실패: {e}")
        progress.status = "error"
        progress.message = f"오류 발생: {str(e)}"
        return []
    finally:
        await searchad.close()
        await shopping.close()


def _parse_count(value) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        cleaned = value.replace(",", "").replace("<", "").replace(" ", "")
        try:
            return int(cleaned)
        except ValueError:
            return 0
    return 0


def _competition_to_value(comp: str) -> float:
    mapping = {"높음": 1.0, "중간": 0.5, "낮음": 0.1}
    return mapping.get(comp, 0.5)
