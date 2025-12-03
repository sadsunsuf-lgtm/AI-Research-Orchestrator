from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Create FastAPI app
app = FastAPI(
    title="AI Research Orchestrator API",
    description="Multi-Agent AI Research System",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "🚀 AI Research Orchestrator API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "AI Research Orchestrator",
        "timestamp": datetime.now().isoformat()
    }

# Simple user model for testing
class UserLogin(BaseModel):
    email: str
    password: str

# Test authentication endpoint
@app.post("/auth/login")
async def login(user: UserLogin):
    # Simple test authentication
    if user.email == "admin@airesearch.com" and user.password == "admin123":
        return {
            "status": "success",
            "message": "Login successful",
            "user": {
                "email": user.email,
                "role": "admin"
            }
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

# Research endpoints
@app.get("/research")
async def get_research_projects():
    return {
        "projects": [
            {"id": 1, "title": "AI in Healthcare", "status": "completed"},
            {"id": 2, "title": "Climate Change Analysis", "status": "in_progress"},
            {"id": 3, "title": "Financial Market Prediction", "status": "pending"}
        ]
    }

@app.post("/research/start")
async def start_research(title: str, description: Optional[str] = None):
    return {
        "status": "success",
        "message": f"Research '{title}' started",
        "research_id": 123,
        "estimated_time": "2 minutes"
    }

# Agent endpoints
@app.get("/agents")
async def get_agents():
    return {
        "agents": [
            {"name": "Research Agent", "status": "active", "role": "Web research"},
            {"name": "Analysis Agent", "status": "active", "role": "Data analysis"},
            {"name": "Writer Agent", "status": "active", "role": "Report generation"},
            {"name": "Validation Agent", "status": "idle", "role": "Quality check"},
            {"name": "Visualization Agent", "status": "active", "role": "Data visualization"}
        ]
    }

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AI Research Orchestrator API",
    description="Multi-Agent AI Research System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("🚀 AI Research Orchestrator API starting up...")
    logger.info("📡 API Documentation: http://localhost:8000/docs")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "🚀 AI Research Orchestrator API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "login": "/auth/login",
            "research": "/research",
            "agents": "/agents"
        }
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "AI Research Orchestrator",
        "timestamp": datetime.now().isoformat(),
        "database": "connected",
        "version": "1.0.0"
    }

# Simple user model for testing
class UserLogin(BaseModel):
    email: str
    password: str

# Test authentication endpoint
@app.post("/auth/login")
async def login(user: UserLogin):
    logger.info(f"Login attempt for: {user.email}")
    
    # Simple test authentication
    if user.email == "admin@airesearch.com" and user.password == "admin123":
        return {
            "status": "success",
            "message": "Login successful",
            "user": {
                "email": user.email,
                "role": "admin",
                "access_token": "test_token_123"
            }
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

# Research endpoints
@app.get("/research")
async def get_research_projects():
    return {
        "projects": [
            {"id": 1, "title": "AI in Healthcare", "status": "completed", "created": "2024-01-15"},
            {"id": 2, "title": "Climate Change Analysis", "status": "in_progress", "created": "2024-01-16"},
            {"id": 3, "title": "Financial Market Prediction", "status": "pending", "created": "2024-01-17"}
        ],
        "count": 3,
        "total_pages": 1
    }

@app.post("/research/start")
async def start_research(title: str, description: Optional[str] = None):
    logger.info(f"Starting research: {title}")
    
    return {
        "status": "success",
        "message": f"Research '{title}' started",
        "research_id": 123,
        "estimated_time": "2 minutes",
        "agents_deployed": ["Research Agent", "Analysis Agent", "Writer Agent"],
        "started_at": datetime.now().isoformat()
    }

# Agent endpoints
@app.get("/agents")
async def get_agents():
    return {
        "agents": [
            {"id": 1, "name": "Research Agent", "status": "active", "role": "Web research", "load": 65},
            {"id": 2, "name": "Analysis Agent", "status": "active", "role": "Data analysis", "load": 42},
            {"id": 3, "name": "Writer Agent", "status": "active", "role": "Report generation", "load": 38},
            {"id": 4, "name": "Validation Agent", "status": "idle", "role": "Quality check", "load": 5},
            {"id": 5, "name": "Visualization Agent", "status": "active", "role": "Data visualization", "load": 28}
        ],
        "total_agents": 5,
        "active_agents": 4,
        "system_load": "medium"
    }

@app.get("/agents/{agent_id}")
async def get_agent(agent_id: int):
    agents = {
        1: {"id": 1, "name": "Research Agent", "status": "active", "role": "Web research"},
        2: {"id": 2, "name": "Analysis Agent", "status": "active", "role": "Data analysis"},
        3: {"id": 3, "name": "Writer Agent", "status": "active", "role": "Report generation"},
        4: {"id": 4, "name": "Validation Agent", "status": "idle", "role": "Quality check"},
        5: {"id": 5, "name": "Visualization Agent", "status": "active", "role": "Data visualization"}
    }
    
    if agent_id in agents:
        return agents[agent_id]
    else:
        raise HTTPException(status_code=404, detail="Agent not found")

# System info endpoint
@app.get("/system/info")
async def system_info():
    return {
        "system": "AI Research Orchestrator",
        "version": "1.0.0",
        "environment": "development",
        "database": "SQLite",
        "agents_available": 5,
        "status": "operational",
        "uptime": "0 days 0 hours 5 minutes"
    }

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import logging
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="AI Research Orchestrator API",
    description="Multi-Agent AI Research System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

try:
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    logger.info("✅ CORS middleware added")
except Exception as e:
    logger.error(f"❌ Error adding CORS middleware: {e}")
    traceback.print_exc()

# Health check endpoint
@app.get("/")
async def root():
    return {
        "message": "🚀 AI Research Orchestrator API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "login": "/auth/login",
            "research": "/research",
            "agents": "/agents"
        }
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "AI Research Orchestrator",
        "timestamp": datetime.now().isoformat(),
        "database": "connected",
        "version": "1.0.0"
    }

# Simple user model for testing
class UserLogin(BaseModel):
    email: str
    password: str

# Test authentication endpoint
@app.post("/auth/login")
async def login(user: UserLogin):
    logger.info(f"Login attempt for: {user.email}")
    
    # Simple test authentication
    if user.email == "admin@airesearch.com" and user.password == "admin123":
        return {
            "status": "success",
            "message": "Login successful",
            "user": {
                "email": user.email,
                "role": "admin",
                "access_token": "test_token_123"
            }
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

# Research endpoints
@app.get("/research")
async def get_research_projects():
    return {
        "projects": [
            {"id": 1, "title": "AI in Healthcare", "status": "completed", "created": "2024-01-15"},
            {"id": 2, "title": "Climate Change Analysis", "status": "in_progress", "created": "2024-01-16"},
            {"id": 3, "title": "Financial Market Prediction", "status": "pending", "created": "2024-01-17"}
        ],
        "count": 3,
        "total_pages": 1
    }

@app.post("/research/start")
async def start_research(title: str, description: Optional[str] = None):
    logger.info(f"Starting research: {title}")
    
    return {
        "status": "success",
        "message": f"Research '{title}' started",
        "research_id": 123,
        "estimated_time": "2 minutes",
        "agents_deployed": ["Research Agent", "Analysis Agent", "Writer Agent"],
        "started_at": datetime.now().isoformat()
    }

# Agent endpoints
@app.get("/agents")
async def get_agents():
    return {
        "agents": [
            {"id": 1, "name": "Research Agent", "status": "active", "role": "Web research", "load": 65},
            {"id": 2, "name": "Analysis Agent", "status": "active", "role": "Data analysis", "load": 42},
            {"id": 3, "name": "Writer Agent", "status": "active", "role": "Report generation", "load": 38},
            {"id": 4, "name": "Validation Agent", "status": "idle", "role": "Quality check", "load": 5},
            {"id": 5, "name": "Visualization Agent", "status": "active", "role": "Data visualization", "load": 28}
        ],
        "total_agents": 5,
        "active_agents": 4,
        "system_load": "medium"
    }

@app.get("/agents/{agent_id}")
async def get_agent(agent_id: int):
    agents = {
        1: {"id": 1, "name": "Research Agent", "status": "active", "role": "Web research"},
        2: {"id": 2, "name": "Analysis Agent", "status": "active", "role": "Data analysis"},
        3: {"id": 3, "name": "Writer Agent", "status": "active", "role": "Report generation"},
        4: {"id": 4, "name": "Validation Agent", "status": "idle", "role": "Quality check"},
        5: {"id": 5, "name": "Visualization Agent", "status": "active", "role": "Data visualization"}
    }
    
    if agent_id in agents:
        return agents[agent_id]
    else:
        raise HTTPException(status_code=404, detail="Agent not found")

# System info endpoint
@app.get("/system/info")
async def system_info():
    return {
        "system": "AI Research Orchestrator",
        "version": "1.0.0",
        "environment": "development",
        "database": "SQLite",
        "agents_available": 5,
        "status": "operational",
        "uptime": "0 days 0 hours 5 minutes"
    }

# Add a simple test endpoint
@app.get("/test")
async def test_endpoint():
    return {"message": "Test endpoint working", "status": "ok"}

logger.info("✅ API routes configured")