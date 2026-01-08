import json
from sqlalchemy.orm import Session
from app.models.node import Node
from app.services.context_service import ContextBuilder
from app.services.llm_service import LLMService

DECOMPOSITION_INSTRUCTION = """
DECOMPOSITION INSTRUCTION:
Decompose the current task into {max_children} or fewer logical components.

OUTPUT FORMAT (STRICT JSON):
{{
  "nodes": [
    {{
      "title": "Title (max 50 chars)",
      "description": "Actionable description (max 200 chars)",
      "type": "phase|task|subtask|micro-task",
      "estimated_subtasks": 3,
      "dependencies": []
    }}
  ]
}}

RULES:
- Return ONLY valid JSON
- Return ONLY valid JSON
- DO NOT use markdown code blocks
- DO NOT start with ```json
- Titles must be specific
- Dependencies must be empty list
- Ensure "type" is appropriate for the hierarchy level
"""

VALID_NODE_TYPES = {"phase", "task", "subtask", "micro-task"}

class DecompositionService:
    def __init__(self, db: Session, llm_service: LLMService, context_builder: ContextBuilder):
        self.db = db
        self.llm = llm_service
        self.context_builder = context_builder
    
    def decompose_node(self, node_id: int, max_children: int = 7) -> dict:
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise ValueError(f"Node {node_id} not found")
            
        context = self.context_builder.build_node_context(node_id)
        
        prompt = context + "\n" + DECOMPOSITION_INSTRUCTION.format(max_children=max_children)

        response = self.llm.generate(prompt, temperature=0.3, stream=False)
        
        if not isinstance(response, dict) or "response" not in response:
            raise ValueError("Invalid LLM response format")
            
        response_text = response["response"]
        
        # Cleanup markdown if present (Ollama often adds it despite instructions)
        if "```" in response_text:
            response_text = response_text.replace("```json", "").replace("```", "").strip()
        
        try:
            data = json.loads(response_text)
        except json.JSONDecodeError:
            raise ValueError(f"Failed to parse AI response as JSON. Content: {response_text[:500]}")
            
        if "nodes" not in data or not isinstance(data["nodes"], list):
            raise ValueError("Invalid JSON structure: missing 'nodes' list")
            
        if len(data["nodes"]) > max_children:
            raise ValueError(f"Generated {len(data['nodes'])} nodes, exceeding limit of {max_children}")
            
        for child in data["nodes"]:
            # Auto-fix missing fields for weaker models
            if "estimated_subtasks" not in child:
                child["estimated_subtasks"] = 3
            if "dependencies" not in child or child["dependencies"]:
                child["dependencies"] = []
                
            required_fields = ["title", "description", "type", "estimated_subtasks", "dependencies"]
            if not all(k in child for k in required_fields):
                raise ValueError(f"Missing required fields in result node. Found: {list(child.keys())}")
                
            if len(child["title"]) > 50:
                raise ValueError(f"Title exceeds 50 characters: {child['title']}")
                
            if len(child["description"]) > 200:
                raise ValueError(f"Description exceeds 200 characters")
                
            if child["type"] not in VALID_NODE_TYPES:
                raise ValueError(f"Invalid node type: {child['type']}")
                
            if child["dependencies"] != []:
                raise ValueError("Dependencies must be an empty list")
                
        return data


class NodeCreationService:
    def __init__(self, db: Session):
        self.db = db
        self.max_depth = 5
    
    def create_children(self, parent_id: int, nodes_data: list) -> list:
        if not nodes_data:
            raise ValueError("nodes_data cannot be empty")
        
        parent = self.db.query(Node).filter(Node.id == parent_id).first()
        if not parent:
            raise ValueError(f"Parent node {parent_id} not found")
        
        if parent.level >= self.max_depth:
            raise ValueError(f"Maximum tree depth ({self.max_depth}) exceeded")
        
        from sqlalchemy import func
        max_position_result = self.db.query(func.max(Node.position)).filter(Node.parent_id == parent_id).scalar()
        max_position = max_position_result if max_position_result is not None else 0
        
        created_nodes = []
        
        try:
            for idx, node_data in enumerate(nodes_data):
                if "type" not in node_data:
                    raise ValueError("Missing 'type' field in node_data")
                
                if node_data["type"] not in VALID_NODE_TYPES:
                    raise ValueError(f"Invalid node type: {node_data['type']}")
                
                position = max_position + idx + 1
                path = f"{parent.path}.{position}"
                
                existing = self.db.query(Node).filter(Node.path == path).first()
                if existing:
                    raise ValueError(f"Path collision detected: {path}")
                
                new_node = Node(
                    project_id=parent.project_id,
                    parent_id=parent_id,
                    path=path,
                    level=parent.level + 1,
                    position=position,
                    title=node_data["title"],
                    description=node_data["description"],
                    node_type=node_data["type"],
                    status="pending",
                    completion_percentage=0,
                    version=1
                )
                
                self.db.add(new_node)
                created_nodes.append(new_node)
            
            self.db.commit()
            
            for node in created_nodes:
                self.db.refresh(node)
            
            return created_nodes
            
        except Exception as e:
            self.db.rollback()
            raise


class StatusPropagationService:
    def __init__(self, db: Session):
        self.db = db
    
    def recalculate_node_status(self, node_id: int) -> None:
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise ValueError(f"Node {node_id} not found")
        
        depends_on = node.depends_on if node.depends_on else []
        
        if depends_on:
            dependency_nodes = self.db.query(Node).filter(Node.id.in_(depends_on)).all()
            
            all_completed = all(dep.status == "completed" for dep in dependency_nodes)
            
            if not all_completed:
                if node.status != "blocked":
                    node.status = "blocked"
                return
            else:
                if node.status == "blocked":
                    node.status = "pending"
        
        children = self.db.query(Node).filter(Node.parent_id == node_id).all()
        
        if children:
            all_completed = all(child.status == "completed" for child in children)
            any_in_progress = any(child.status == "in_progress" for child in children)
            
            if all_completed:
                if node.status != "completed":
                    node.status = "completed"
            elif any_in_progress:
                if node.status != "in_progress":
                    node.status = "in_progress"
            else:
                if node.status not in ["pending", "blocked"]:
                    node.status = "pending"
    
    def mark_completed(self, node_id: int) -> None:
        from datetime import datetime
        
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise ValueError(f"Node {node_id} not found")
        
        if node.status == "blocked":
            raise ValueError(f"Cannot complete blocked node {node_id}")
        
        try:
            node.status = "completed"
            node.completed_at = datetime.utcnow()
            
            if node.parent_id:
                self.recalculate_node_status(node.parent_id)
            
            blocks = node.blocks if node.blocks else []
            for blocked_node_id in blocks:
                self.recalculate_node_status(blocked_node_id)
            
            self.db.commit()
                
        except Exception as e:
            self.db.rollback()
            raise


