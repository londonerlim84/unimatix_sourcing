from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.routers import market_research

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="유니매틱스 소싱 - 시장조사")

app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")

app.include_router(market_research.router)


@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse

    return RedirectResponse("/research")
