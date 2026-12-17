import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
API_BASE_URL = os.environ.get("API_BASE_URL", "http://api:8000")

app = FastAPI(title="Coursework UI", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Главная страница с формой вопроса."""
    return templates.TemplateResponse(request, "index.html", {"question": ""})


@app.post("/ask", response_class=HTMLResponse)
def ask(request: Request, question: str = Form(...)):
    """Отправляет вопрос в сервис инференса и показывает ответ со служебной информацией."""
    try:
        with httpx.Client(timeout=300.0) as client:
            response = client.post(f"{API_BASE_URL}/ask", json={"question": question})
            response.raise_for_status()
            result = response.json()
        error = None
    except httpx.HTTPError as exc:
        result = None
        error = f"Сервис инференса недоступен: {exc}"
    return templates.TemplateResponse(request, "index.html", {"question": question, "result": result, "error": error})
