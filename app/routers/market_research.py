import asyncio
import logging

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

from app.services import keyword_service

logger = logging.getLogger(__name__)

templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)

router = APIRouter(prefix="/research", tags=["market-research"])


@router.get("", response_class=HTMLResponse)
async def research_page(request: Request):
    return templates.TemplateResponse(request, "research.html")


@router.post("/start")
async def start_research():
    """조사 시작 - 백그라운드 태스크로 실행."""
    if keyword_service.progress.status == "running":
        return {"status": "already_running"}

    asyncio.create_task(_run_research_task())
    return {"status": "started"}


async def _run_research_task():
    try:
        await keyword_service.run_research()
    except Exception as e:
        logger.error(f"Research task failed: {e}")
        keyword_service.progress.status = "error"
        keyword_service.progress.message = str(e)


@router.get("/progress")
async def get_progress():
    """진행 상태 폴링 엔드포인트."""
    p = keyword_service.progress
    return {
        "status": p.status,
        "step": p.step,
        "current": p.current,
        "total": p.total,
        "message": p.message,
        "results": [r.model_dump() for r in p.results] if p.status == "done" else [],
    }
