from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, APIRouter
from app.api.routes import health, nodes, projects

app = FastAPI()

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(nodes.router)
api_router.include_router(projects.router)

app.include_router(api_router)
