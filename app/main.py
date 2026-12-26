from fastapi import FastAPI

app = FastAPI(title="Forge API", description="API for Forge", version="0.1.0")

@app.get("/")
def root():
    return {"message": "Welcome to Forge API"}

@app.get("/health")
def health():
    return {"status": "healthy"}
