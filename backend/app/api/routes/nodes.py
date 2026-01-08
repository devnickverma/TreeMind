from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from app.db.session import get_db
from app.services.llm_service import LLMService
from app.services.context_service import ContextBuilder
from app.services.tree_service import DecompositionService, NodeCreationService
from app.services.node_completion_service import NodeCompletionService
from app.models.node import Node
from app.models.project import Project

router = APIRouter(prefix="/nodes")

class DecomposedNode(BaseModel):
    title: str
    description: str
    type: str
    estimated_subtasks: int
    dependencies: List

class ApplyDecompositionRequest(BaseModel):
    nodes: List[DecomposedNode]

def get_llm_service():
    return LLMService()

@router.post("/{node_id}/decompose")
def decompose_node(node_id: int, db: Session = Depends(get_db), llm_service: LLMService = Depends(get_llm_service)):
    try:
        node = db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
        
        context_builder = ContextBuilder(db)
        decomposition_service = DecompositionService(db, llm_service, context_builder)
        
        result = decomposition_service.decompose_node(node_id)
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{node_id}/apply-decomposition")
def apply_decomposition(node_id: int, request: ApplyDecompositionRequest, db: Session = Depends(get_db)):
    try:
        node = db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
        
        nodes_data = [n.dict() for n in request.nodes]
        
        node_creation_service = NodeCreationService(db)
        
        created_nodes = node_creation_service.create_children(node_id, nodes_data)
        
        result = [
            {
                "id": n.id,
                "path": n.path,
                "title": n.title
            }
            for n in created_nodes
        ]
        
        return {"created_nodes": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{node_id}/complete")
def complete_node(
    node_id: int, 
    db: Session = Depends(get_db), 
    llm_service: LLMService = Depends(get_llm_service)
):
    try:
        context_builder = ContextBuilder(db)
        service = NodeCompletionService(db, llm_service, context_builder)
        result = service.complete_node(node_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
