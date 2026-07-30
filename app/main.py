from fastapi import FastAPI
from app.routers import query

app = FastAPI(
    title="CricAsk API",
    description="Text-to-SQL AI Engine for Cricket Statistics",
    version="1.0.0"
)

# Register routes
app.include_router(query.router)

@app.get("/", tags=["Health Check"])
def read_root():
    return {"status": "ok", "message": "CricAsk Backend Service is Running"}