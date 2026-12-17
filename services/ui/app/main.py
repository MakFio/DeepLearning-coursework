import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
API_BASE_URL = os.environ.get("API_BASE_URL", "http://api:8000")
MODELS = os.environ.get("LLM_MODELS", "qwen3:1.7b").split(",")
DEFAULT_MODEL = os.environ.get("LLM_MODEL", "qwen3:1.7b")

app = FastAPI(title="Coursework UI", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Главная страница с формой вопроса."""
    return templates.TemplateResponse(request, "index.html", {"question": "", "models": MODELS, "model": DEFAULT_MODEL})


@app.post("/ask", response_class=HTMLResponse)
def ask(request: Request, question: str = Form(...), model: str = Form(...)):
    """Отправляет вопрос и выбранную модель в сервис инференса и показывает ответ."""
    try:
        with httpx.Client(timeout=300.0) as client:
            response = client.post(f"{API_BASE_URL}/ask", json={"question": question, "model": model})
            response.raise_for_status()
            result = response.json()
        error = None
    except httpx.HTTPError as exc:
        result = None
        error = f"Сервис инференса недоступен: {exc}"
    return templates.TemplateResponse(request, "index.html", {"question": question, "models": MODELS, "model": model, "result": result, "error": error})
