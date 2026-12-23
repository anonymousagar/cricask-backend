import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.routers import query

PUBLIC_DEMO = os.getenv("CRICASK_PUBLIC_DEMO", "").lower() == "true"

app = FastAPI(
    docs_url=None if PUBLIC_DEMO else "/docs",
    redoc_url=None if PUBLIC_DEMO else "/redoc",
    openapi_url=None if PUBLIC_DEMO else "/openapi.json",
    title="CricAsk API",
    description="Text-to-SQL AI Engine for Cricket Statistics",
    version="1.0.0"
)

app.include_router(query.router)
assets = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=assets), name="static")


@app.get("/", include_in_schema=False)
def read_root(request: Request):
    if "text/html" in request.headers.get("accept", ""):
        return FileResponse(assets / "index.html", headers={"Vary": "Accept"})
    return health()


@app.get("/health", tags=["Health Check"])
def health():
    return {"status": "ok", "message": "CricAsk Backend Service is Running"}
