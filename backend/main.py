from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .api import router
from .chat import router as chat_router
from .db import engine

from contextlib import asynccontextmanager
from starlette.routing import Route
from .protocol import server, AuthenticatedMCP


@asynccontextmanager
async def lifespan(app):
    async with server.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.router.routes.append(Route("/mcp",AuthenticatedMCP()))
app.include_router(router)
app.include_router(chat_router)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse({"detail":"INVALID_INPUT","fields":[e["loc"] for e in exc.errors()]},422)


@app.get("/healthz")
def health():
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
        return {"status": "ok"}
    except Exception:
        return JSONResponse({"status":"database unavailable"},status_code=503)


from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

web = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/assets",StaticFiles(directory=web/"dist",check_dir=False),name="assets")


@app.get("/",include_in_schema=False)
def home():
    return FileResponse(web/"index.html")
