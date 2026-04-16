FROM python:3.11-slim

WORKDIR /app

# Install dependencies and PostgreSQL development headers if needed
RUN apt-get update -o Acquire::http::Dl-Limit=1000000 && apt-get install -y libpq-dev gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --default-timeout=100 --no-cache-dir -r requirements.txt

COPY . .

# Expose FastAPI port
EXPOSE 8000

# Default command will be overridden by docker-compose for workers
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
