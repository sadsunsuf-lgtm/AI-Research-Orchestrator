# Use Python 3.9 slim image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p outputs chroma_db logs data

# Expose ports
EXPOSE 8501  # Streamlit
EXPOSE 8000  # FastAPI

# Health check using curl (more reliable)
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Create startup script
RUN echo '#!/bin/bash\n\
echo "Starting AI Research Orchestrator..."\n\
echo "Starting FastAPI on port 8000..."\n\
uvicorn api.main:app --host 0.0.0.0 --port 8000 &\n\
echo "Starting Streamlit on port 8501..."\n\
streamlit run app.py --server.port 8501 --server.address 0.0.0.0 --server.enableCORS false &\n\
echo "Services started. Waiting..."\n\
wait\n\
' > /app/start.sh && chmod +x /app/start.sh

# Run startup script
CMD ["/app/start.sh"]