from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .api import router
from .chat import router as chat_router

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
    return {"status": "ok"}
