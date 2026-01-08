from datetime import datetime
from sqlalchemy.orm import Session
from app.models.node import Node
from app.services.llm_service import LLMService
from app.services.context_service import ContextBuilder
from app.services.tree_service import StatusPropagationService

class NodeCompletionService:
    def __init__(self, db: Session, llm_service: LLMService, context_builder: ContextBuilder):
        self.db = db
        self.llm = llm_service
        self.context_builder = context_builder
        self.status_service = StatusPropagationService(db)

    def complete_node(self, node_id: int) -> dict:
        # 1. Validate node
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise ValueError(f"Node {node_id} not found")
        
        if node.status == "blocked":
            raise ValueError(f"Cannot complete blocked node {node_id}")
            
        # 2. Build Summarization Context
        # We use the context builder but might want a specific prompt for summarization
        # or just reuse the general node context which includes description + chat history.
        try:
            context = self.context_builder.build_node_context(node.id)
        except Exception as e:
            # Fallback if context building fails (though it shouldn't)
            context = f"Task: {node.title}\nDescription: {node.description}"

        prompt = f"""
{context}

INSTRUCTION: 
Provide a concise summary (max 2 sentences) of the work completed for this task based on the context and conversation history. 
Focus on the outcome.

SUMMARY:
"""
        
        # 3. Generate Summary
        try:
            response = self.llm.generate(prompt, temperature=0.3, stream=False)
            if isinstance(response, dict):
                summary_text = response.get("response", "")
            else:
                summary_text = str(response)
                
            # Basic cleanup
            summary_text = summary_text.strip().strip('"')
            
            # Count tokens (rough estimate)
            summary_tokens = len(summary_text.split())
            
        except Exception as e:
            # Fallback if LLM fails, we don't want to block completion? 
            # OR we raise error. PRD says "Call LLMService... Persist summary". 
            # Implicitly implies strict dependency.
            raise ValueError(f"Failed to generate summary: {str(e)}")

        # 4. Update Node
        try:
            node.status = "completed"
            node.summary = summary_text
            node.summary_tokens = summary_tokens
            node.completed_at = datetime.utcnow()
            
            # 5. Propagate Status
            # Parent
            if node.parent_id:
                self.status_service.recalculate_node_status(node.parent_id)
            
            # Blocked Nodes (Forward dependencies)
            affected_nodes = []
            if node.blocks:
                # node.blocks is a JSON list of IDs
                for blocked_id in node.blocks:
                    self.status_service.recalculate_node_status(blocked_id)
                    affected_nodes.append(blocked_id)
            
            # 6. Commit
            self.db.commit()
            self.db.refresh(node)
            
            return {
                "node_id": node.id,
                "summary": node.summary,
                "affected_nodes": affected_nodes
            }
            
        except Exception as e:
            self.db.rollback()
            raise ValueError(f"Database update failed: {str(e)}")
