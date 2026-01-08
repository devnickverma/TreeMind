from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.db.session import get_db
from app.models.node import Node
from app.models.message import Message
from app.models.project import Project
from app.services.llm_service import LLMService
from app.services.context_service import ContextBuilder

router = APIRouter(prefix="/chat")

# Pydantic Models
class ChatMessageRequest(BaseModel):
    message: str

class ChatMessageResponse(BaseModel):
    response: str

# Dependency
def get_llm_service():
    return LLMService()

@router.post("/project/{project_id}", response_model=ChatMessageResponse)
def chat_project(
    project_id: int, 
    request: ChatMessageRequest, 
    db: Session = Depends(get_db),
    llm_service: LLMService = Depends(get_llm_service)
):
    # 1. Validate Project
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # 2. Find Root Node (Project Chat maps to Root Node Chat)
    root_node = db.query(Node).filter(
        Node.project_id == project_id,
        Node.node_type == "root"
    ).first()
    
    if not root_node:
        # Fallback: finding level 1 node if 'root' type missing (sanity check)
        root_node = db.query(Node).filter(
            Node.project_id == project_id, 
            Node.level == 1
        ).first()

    if not root_node:
        raise HTTPException(status_code=404, detail="Project root node not found")
    
    # 3. Build Context
    context_builder = ContextBuilder(db)
    try:
        context = context_builder.build_node_context(root_node.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Append user message to prompt
    prompt = f"{context}\n\nUSER: {request.message}\nASSISTANT:"
    
    # 4. Generate AI Response
    try:
        # Generate raw response
        llm_response = llm_service.generate(prompt, temperature=0.7, stream=False)
        
        # Handle dict or string response from LLMService
        response_text = ""
        if isinstance(llm_response, dict):
            response_text = llm_response.get("response", "")
        else:
            response_text = str(llm_response)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM generation failed: {str(e)}")
    
    # 5. Persist Messages
    try:
        # User Message
        user_msg = Message(
            node_id=root_node.id,
            role="user",
            content=request.message,
            model="user",
            llm_metadata={"project_id": project_id, "chat_type": "project"}
        )
        db.add(user_msg)
        
        # Assistant Message
        assistant_msg = Message(
            node_id=root_node.id,
            role="assistant",
            content=response_text,
            model=llm_service.model,
            llm_metadata={"project_id": project_id, "chat_type": "project"}
        )
        db.add(assistant_msg)
        
        db.commit()
    except Exception as e:
        db.rollback()
        # We log but return response anyway? No, persistence is mandatory.
        raise HTTPException(status_code=500, detail=f"Message persistence failed: {str(e)}")
    
    return {"response": response_text}

@router.post("/node/{node_id}", response_model=ChatMessageResponse)
def chat_node(
    node_id: int, 
    request: ChatMessageRequest, 
    db: Session = Depends(get_db),
    llm_service: LLMService = Depends(get_llm_service)
):
    # 1. Validate Node
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    # 2. Build Context
    context_builder = ContextBuilder(db)
    try:
        context = context_builder.build_node_context(node.id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Append user message to prompt
    prompt = f"{context}\n\nUSER: {request.message}\nASSISTANT:"
    
    # 3. Generate AI Response
    try:
        llm_response = llm_service.generate(prompt, temperature=0.7, stream=False)
        
        response_text = ""
        if isinstance(llm_response, dict):
            response_text = llm_response.get("response", "")
        else:
            response_text = str(llm_response)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM generation failed: {str(e)}")
    
    # 4. Persist Messages
    try:
        # User Message
        user_msg = Message(
            node_id=node.id,
            role="user",
            content=request.message,
            model="user",
            llm_metadata={"project_id": node.project_id, "chat_type": "node"}
        )
        db.add(user_msg)
        
        # Assistant Message
        assistant_msg = Message(
            node_id=node.id,
            role="assistant",
            content=response_text,
            model=llm_service.model,
            llm_metadata={"project_id": node.project_id, "chat_type": "node"}
        )
        db.add(assistant_msg)
        
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Message persistence failed: {str(e)}")
    
    return {"response": response_text}
