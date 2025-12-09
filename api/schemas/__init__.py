from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class ResearchStatus(str, Enum):
    PENDING = "pending"
    RESEARCHING = "researching"
    ANALYZING = "analyzing"
    WRITING = "writing"
    COMPLETED = "completed"
    FAILED = "failed"

# User schemas
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    is_active: Optional[bool] = None
    preferences: Optional[Dict[str, Any]] = None

class UserInDB(UserBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class UserResponse(UserInDB):
    pass

# Authentication schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    email: Optional[str] = None

# Research schemas
class ResearchBase(BaseModel):
    title: str
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None

class ResearchCreate(ResearchBase):
    user_id: Optional[int] = None

class ResearchUpdate(BaseModel):
    status: Optional[ResearchStatus] = None
    progress: Optional[float] = Field(None, ge=0.0, le=1.0)
    results: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None

class ResearchInDB(ResearchBase):
    id: int
    user_id: int
    status: ResearchStatus
    progress: float
    results: Dict[str, Any]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    duration_seconds: Optional[float] = None
    
    class Config:
        from_attributes = True

class ResearchResponse(ResearchInDB):
    pass

# Agent schemas
class AgentAction(BaseModel):
    agent_name: str
    action: str
    input_data: Dict[str, Any]
    project_id: Optional[int] = None

class AgentLogCreate(BaseModel):
    project_id: Optional[int] = None
    agent_name: str
    agent_type: str
    action: str
    input_data: Dict[str, Any] = {}
    output_data: Dict[str, Any] = {}
    duration: Optional[float] = None
    status: str = "completed"
    error_message: Optional[str] = None

class AgentLogResponse(AgentLogCreate):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# System schemas
class HealthCheck(BaseModel):
    status: str
    database: bool
    redis: bool
    version: str
    uptime: float

class SystemMetrics(BaseModel):
    active_research: int
    total_users: int
    vector_db_entries: int
    api_requests_24h: int
    avg_response_time: float

# Vector DB schemas
class VectorSearchQuery(BaseModel):
    query: str
    collection: str = "research_data"
    n_results: int = 5
    min_similarity: float = 0.5

class VectorDocument(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any]
    similarity: Optional[float] = None

class VectorSearchResponse(BaseModel):
    query: str
    results: List[VectorDocument]
    total_results: int
    search_time: float