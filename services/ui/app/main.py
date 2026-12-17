from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Coursework UI", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Главная страница с формой вопроса."""
    return templates.TemplateResponse(request, "index.html")
