from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .api import router

app = FastAPI(title="Twiggy Genie")
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse({"detail":"INVALID_INPUT","fields":[e["loc"] for e in exc.errors()]},422)


@app.get("/healthz")
def health():
    return {"status": "ok"}
