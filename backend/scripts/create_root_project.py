import sys
import os

# Setup paths
script_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(script_dir)
project_dir = os.path.dirname(backend_dir)

# Add backend to sys.path
sys.path.append(backend_dir)

# Load env from project root
from dotenv import load_dotenv
env_path = os.path.join(project_dir, '.env')
print(f"Loading .env from: {env_path}")
load_dotenv(env_path)

# Verify env loaded
db_url = os.getenv("DATABASE_URL")
if not db_url:
    print("ERROR: DATABASE_URL is missing. Exiting.")
    sys.exit(1)

from app.db.session import SessionLocal, engine
from app.db.base import Base
# Import all models so Base knows about them
from app.models.project import Project
from app.models.node import Node
from app.models.message import Message

# Create tables if not exist
print("Creating tables...")
Base.metadata.create_all(bind=engine)

db = SessionLocal()

project = Project(
    name="Phase 2.8 Test Project",
    root_task="Build a task management AI backend"
)

db.add(project)
db.commit()
db.refresh(project)

root_node = Node(
    project_id=project.id,
    parent_id=None,
    path="1",
    level=1,
    position=1,
    title="Root Task",
    description=project.root_task,
    node_type="root",
    status="pending",
    completion_percentage=0,
    version=1
)

db.add(root_node)
db.commit()
db.refresh(root_node)

print(f"Root Node ID: {root_node.id}")

db.close()
