# 🧬 AI Research Orchestrator Pro

[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)

**Enterprise-grade Multi-Agent AI Research System** - Autonomous research, analysis, and report generation using 5 specialized AI agents.

## 🎯 Features

### 🤖 **5 Specialized AI Agents**
1. **🔍 Research Agent** - Web search and data collection
2. **📊 Analysis Agent** - Data analysis and insight extraction  
3. **✅ Validation Agent** - Quality assurance and accuracy checking
4. **📝 Writer Agent** - Report generation and documentation
5. **📈 Visualization Agent** - Chart and graph creation

### 🏗️ **Architecture**
- **Frontend**: Streamlit (6-tab professional interface)
- **Backend**: FastAPI (RESTful API with authentication)
- **Database**: PostgreSQL/SQLite with SQLAlchemy ORM
- **Vector DB**: ChromaDB for semantic search
- **Containerization**: Docker & Docker Compose
- **Cache**: Redis for performance optimization

## 🚀 Quick Start

### **Option 1: Docker (Recommended)**
```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/ai-research-orchestrator.git
cd ai-research-orchestrator

# Start all services
docker-compose up -d

# Access applications:
# 1. Streamlit UI: http://localhost:8501
# 2. FastAPI Docs: http://localhost:8000/docs
# 3. PostgreSQL: localhost:5433
# 4. Redis: localhost:6379