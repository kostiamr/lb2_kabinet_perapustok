from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
from . import models, database
from .routes import router as app_router
from .auth import router as auth_router

app = FastAPI(
    title="Кабінет перепусток (ЛР1+ЛР2)",
    description=(
        "Варіант 28 — ІС «Кабінет перепусток». "
        "FastAPI + SQLAlchemy + Jinja2. "
        "Автор: Марцинюк Костянтин / Martsyniuk Kostiantyn."
    ),
    version="2.0.0",
    openapi_tags=[{"name": "UI", "description": "HTML-інтерфейс"},
                  {"name": "API", "description": "REST/JSON"}],
)

models.Base.metadata.create_all(bind=database.engine)
database.init_postgres_features()

app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/passes")

# Діагностика підключення
@app.get("/dbinfo", include_in_schema=False)
def dbinfo():
    return JSONResponse({"engine_url": str(database.engine.url)})

app.include_router(auth_router)
app.include_router(app_router)
