from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.db.session import get_db
from app.models.project import Project
from app.models.node import Node

router = APIRouter(prefix="/projects")

# Pydantic Models
class ProjectCreate(BaseModel):
    name: str
    root_task: str

class ProjectSummary(BaseModel):
    id: int
    name: str
    total_nodes: int
    completed_nodes: int

class ProjectDetail(BaseModel):
    id: int
    name: str
    root_task: str
    created_at: datetime
    # We don't include tree here to keep it light

class ProjectCreateResponse(BaseModel):
    project_id: int
    root_node_id: int

class NodeTreeItem(BaseModel):
    id: int
    parent_id: Optional[int]
    path: str
    title: str
    description: Optional[str]
    type: str
    status: str
    children: List['NodeTreeItem'] = []

    class Config:
        from_attributes = True

# Helper to build tree
def build_tree_recursive(nodes, parent_id=None):
    tree = []
    # Filter nodes for current parent
    # Note: This is a simple implementation. For very large trees, a hash map approach is better.
    # Given the constraints (max depth 5, limited children), this is acceptable.
    
    # Optimization: Pre-group nodes by parent_id?
    # Let's do the optimization to be safe.
    pass

def build_tree_optimized(nodes):
    if not nodes:
        return None
    
    # Map node_id -> node_dict
    node_map = {}
    for node in nodes:
        node_map[node.id] = {
            "id": node.id,
            "parent_id": node.parent_id,
            "path": node.path,
            "title": node.title,
            "description": node.description,
            "type": node.node_type,
            "status": node.status,
            "children": []
        }
    
    root = None
    
    # Assign children
    for node in nodes:
        current = node_map[node.id]
        if node.parent_id is None:
            root = current
        else:
            if node.parent_id in node_map:
                node_map[node.parent_id]["children"].append(current)
    
    return root

# Routes

@router.post("", response_model=ProjectCreateResponse)
def create_project(project_in: ProjectCreate, db: Session = Depends(get_db)):
    # 1. Create Project
    project = Project(
        name=project_in.name,
        root_task=project_in.root_task
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    
    # 2. Create Root Node
    root_node = Node(
        project_id=project.id,
        parent_id=None,
        path=str(project.id),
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
    
    # Update project node count
    project.total_nodes = 1
    
    try:
        db.commit()
        db.refresh(root_node)
        return {"project_id": project.id, "root_node_id": root_node.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("", response_model=List[ProjectSummary])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "total_nodes": p.total_nodes,
            "completed_nodes": p.completed_nodes
        }
        for p in projects
    ]

@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return {
        "id": project.id,
        "name": project.name,
        "root_task": project.root_task,
        "created_at": project.created_at
    }

@router.get("/{project_id}/tree", response_model=NodeTreeItem)
def get_project_tree(project_id: int, db: Session = Depends(get_db)):
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Fetch all nodes ordered by path (implicitly handles some hierarchy, but recursive build is safer)
    # Ordering by path usually groups subtrees, but strict Python build is requested.
    nodes = db.query(Node).filter(Node.project_id == project_id).order_by(Node.path).all()
    
    if not nodes:
        raise HTTPException(status_code=404, detail="No nodes found for project")
        
    tree_root = build_tree_optimized(nodes)
    
    if not tree_root:
        # Should technically be impossible if project exists correctly created
        raise HTTPException(status_code=500, detail="Failed to build tree")
        
    return tree_root
