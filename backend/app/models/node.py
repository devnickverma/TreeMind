from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from app.db.base import Base

class Node(Base):
    __tablename__ = 'nodes'
    
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey('projects.id', ondelete='CASCADE'))
    parent_id = Column(Integer, ForeignKey('nodes.id', ondelete='CASCADE'))
    
    path = Column(String(100), unique=True, nullable=False)
    level = Column(Integer, nullable=False)
    position = Column(Integer, nullable=False)
    
    title = Column(String(300), nullable=False)
    description = Column(Text)
    node_type = Column(String(50), nullable=False)
    status = Column(String(20), default='pending')
    completion_percentage = Column(Integer, default=0)
    
    ai_outputs = Column(JSONB, default=dict)
    summary = Column(Text)
    summary_tokens = Column(Integer)
    
    depends_on = Column(JSONB, default=list)
    blocks = Column(JSONB, default=list)
    
    version = Column(Integer, default=1)
    created_at = Column(TIMESTAMP, default=func.now())
    completed_at = Column(TIMESTAMP)
    last_modified = Column(TIMESTAMP, default=func.now())
