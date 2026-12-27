from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.domains.sentinel.router import router as sentinel_router


app = FastAPI(
    title="Forge API",
    description="API for Forge",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sentinel_router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Welcome to Forge API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
