from fastapi import FastAPI

from app.domains.sentinel.routes import router as sentinel_router


app = FastAPI(
    title="Forge API", 
    description="API for Forge", 
    version="0.1.0"
)


app.include_router(sentinel_router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Welcome to Forge API"}


@app.get("/health")
def health():
    return {"status": "healthy"}
