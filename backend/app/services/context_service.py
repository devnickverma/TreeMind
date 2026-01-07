from sqlalchemy.orm import Session
from app.models.node import Node
from app.models.message import Message

class ContextBuilder:
    def __init__(self, db: Session):
        self.db = db
        self.max_tokens = 2000
    
    def build_node_context(self, node_id: int) -> str:
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            raise ValueError(f"Node {node_id} not found")
        
        sections = []
        
        sections.append(f"SYSTEM ROLE:\nYou are an AI assistant helping with: {node.title}\n")
        
        sections.append(f"CURRENT TASK:\nPath: {node.path}\nDescription: {node.description or 'N/A'}\nStatus: {node.status}\n")
        
        if node.parent_id:
            parent = self.db.query(Node).filter(Node.id == node.parent_id).first()
            if parent:
                parent_summary = self._truncate(parent.summary or parent.description or "", 300)
                sections.append(f"PARENT CONTEXT:\n{parent.title}: {parent_summary}\n")
        
        if node.depends_on:
            dep_ids = node.depends_on[:3]
            deps = self.db.query(Node).filter(Node.id.in_(dep_ids), Node.status == 'completed').all()
            if deps:
                dep_lines = []
                for dep in deps[:3]:
                    dep_summary = self._truncate(dep.summary or dep.description or "", 200)
                    dep_lines.append(f"- {dep.title}: {dep_summary}")
                sections.append(f"COMPLETED DEPENDENCIES:\n" + "\n".join(dep_lines) + "\n")
        
        messages = self.db.query(Message).filter(Message.node_id == node_id).order_by(Message.created_at.desc()).limit(6).all()
        if messages:
            msg_lines = []
            for msg in reversed(messages):
                role = msg.role.upper()
                msg_lines.append(f"{role}: {msg.content}")
            sections.append(f"RECENT CONVERSATION:\n" + "\n".join(msg_lines) + "\n")
        
        sections.append(f"RULES:\n- Focus ONLY on this task's scope\n- Reference parent context but don't modify it\n- Keep responses under 300 tokens unless code generation\n- If user asks about unrelated nodes, suggest navigating there\n")
        
        full_context = "\n".join(sections)
        
        estimated_tokens = self._estimate_tokens(full_context)
        
        if estimated_tokens > self.max_tokens:
            full_context = self._apply_token_budget(sections, node)
        
        return full_context
    
    def _apply_token_budget(self, sections: list, node: Node) -> str:
        system_role = sections[0]
        current_task = sections[1]
        rules = sections[-1]
        
        core_context = system_role + "\n" + current_task + "\n" + rules
        core_tokens = self._estimate_tokens(core_context)
        remaining_tokens = self.max_tokens - core_tokens
        
        optional_sections = sections[2:-1]
        
        for section in optional_sections:
            section_tokens = self._estimate_tokens(section)
            if section_tokens <= remaining_tokens:
                core_context = system_role + "\n" + current_task + "\n" + section + "\n" + rules
                remaining_tokens -= section_tokens
            else:
                truncated = self._truncate(section, remaining_tokens * 4)
                core_context = system_role + "\n" + current_task + "\n" + truncated + "\n" + rules
                break
        
        return core_context
    
    def _estimate_tokens(self, text: str) -> int:
        return len(text) // 4
    
    def _truncate(self, text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        return text[:max_chars - 3] + "..."
