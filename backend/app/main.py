from fastapi import FastAPI
from app.api.routes import health

app = FastAPI()

api_router = FastAPI()
api_router.include_router(health.router)

app.mount("/api", api_router)
