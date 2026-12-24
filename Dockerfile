FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home app && mkdir -p outputs && chown -R app /app
USER app

# The web page is on 8501 and the API on 8000. docker-compose.yml starts each in its own container.
EXPOSE 8501 8000
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
