from sqlalchemy import Column, String, Text, JSON, Integer, Float, Boolean
from .base import BaseModel
import json

class APIKey(BaseModel):
    __tablename__ = "api_keys"
    
    user_id = Column(Integer, ForeignKey("users.id"))
    key = Column(String(255), unique=True, index=True)
    name = Column(String(100))
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime, nullable=True)
    usage_count = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", back_populates="api_keys")
    
    def __repr__(self):
        return f"<APIKey {self.name}>"

class SystemConfig(BaseModel):
    __tablename__ = "system_configs"
    
    key = Column(String(255), unique=True, index=True)
    value = Column(Text)
    value_type = Column(String(50))  # string, integer, float, boolean, json
    category = Column(String(100))
    description = Column(Text)
    
    def __repr__(self):
        return f"<SystemConfig {self.key}>"

class VectorDBEntry(BaseModel):
    __tablename__ = "vector_db_entries"
    
    collection = Column(String(100), index=True)
    document_id = Column(String(255), index=True)
    embedding = Column(Text)  # Store as JSON string or binary
    metadata = Column(JSON, default=lambda: json.dumps({}))
    content = Column(Text)
    
    def __repr__(self):
        return f"<VectorDBEntry {self.document_id}>"
    