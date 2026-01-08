from sqlalchemy.orm import Session
from app.models.node import Node

class DependencyService:
    def __init__(self, db: Session):
        self.db = db
    
    def apply_dependencies(self, node_id: int, depends_on_ids: list) -> None:
        if not depends_on_ids:
            raise ValueError("Dependency list cannot be empty")
        
        target_node = self.db.query(Node).filter(Node.id == node_id).first()
        if not target_node:
            raise ValueError(f"Target node {node_id} not found")
        
        if node_id in depends_on_ids:
            raise ValueError("Node cannot depend on itself")
        
        if len(depends_on_ids) != len(set(depends_on_ids)):
            raise ValueError("Duplicate dependencies detected")
        
        existing_deps = target_node.depends_on if target_node.depends_on else []
        
        for dep_id in depends_on_ids:
            if dep_id in existing_deps:
                raise ValueError(f"Dependency {dep_id} already exists")
        
        path_parts = target_node.path.split(".")
        if len(path_parts) < 2:
            raise ValueError("Cannot add dependencies to root node")
        
        subtree_prefix = path_parts[0]
        
        dependency_nodes = self.db.query(Node).filter(Node.id.in_(depends_on_ids)).all()
        
        if len(dependency_nodes) != len(depends_on_ids):
            raise ValueError("One or more dependency nodes not found")
        
        for dep_node in dependency_nodes:
            if dep_node.status != "completed":
                raise ValueError(f"Dependency node {dep_node.id} is not completed")
            
            dep_path_parts = dep_node.path.split(".")
            if len(dep_path_parts) < 1 or dep_path_parts[0] != subtree_prefix:
                raise ValueError(f"Dependency node {dep_node.id} is not in the same subtree")
            
            dep_depends_on = dep_node.depends_on if dep_node.depends_on else []
            if node_id in dep_depends_on:
                raise ValueError(f"Circular dependency detected with node {dep_node.id}")
        
        try:
            merged_deps = existing_deps + depends_on_ids
            target_node.depends_on = merged_deps
            
            for dep_node in dependency_nodes:
                current_blocks = dep_node.blocks if dep_node.blocks else []
                if node_id not in current_blocks:
                    dep_node.blocks = current_blocks + [node_id]
            
            self.db.commit()
            
        except Exception as e:
            self.db.rollback()
            raise
