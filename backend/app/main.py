from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, APIRouter
from app.api.routes import health, nodes, projects, chat

app = FastAPI()

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(nodes.router)
api_router.include_router(projects.router)
api_router.include_router(chat.router)

app.include_router(api_router)
