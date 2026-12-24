from fastapi import FastAPI

app = FastAPI(title="Twiggy Genie")


@app.get("/healthz")
def health():
    return {"status": "ok"}
