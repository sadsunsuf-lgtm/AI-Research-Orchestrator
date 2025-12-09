from sqlalchemy import Column, String, Boolean, Text, JSON
from sqlalchemy.orm import relationship
from .base import BaseModel
import json

class User(BaseModel):
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    preferences = Column(JSON, default=lambda: json.dumps({}))
    
    # Relationships
    research_projects = relationship("ResearchProject", back_populates="user")
    api_keys = relationship("APIKey", back_populates="user")
    
    def __repr__(self):
        return f"<User {self.email}>"
    