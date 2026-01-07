from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, Float, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB
from app.db.base import Base

class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey('nodes.id', ondelete='CASCADE'))
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    model = Column(String(50))
    temperature = Column(Float)
    created_at = Column(TIMESTAMP, default=func.now())
    metadata = Column(JSONB, default=dict)
