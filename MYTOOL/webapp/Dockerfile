# Dockerfile for HomeHarvest Web Application
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on

# Install system dependencies including PostgreSQL development headers
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    postgresql-client \
    curl \
    python3-dev \
    pkg-config \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements file
COPY requirements_railway_fixed.txt .

# Install Python dependencies globally (more reliable for Docker)
RUN pip install --upgrade pip setuptools wheel

# Install psycopg2-binary separately with proper error handling
RUN pip install --no-cache-dir --no-build-isolation psycopg2-binary==2.9.7 || \
    pip install --no-cache-dir --no-build-isolation psycopg2-binary==2.9.5 || \
    pip install --no-cache-dir --no-build-isolation psycopg2-binary || \
    pip install --no-cache-dir --no-build-isolation psycopg2==2.9.7

# Install remaining requirements
RUN pip install --no-cache-dir -r requirements_railway_fixed.txt

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy application code
COPY . .

# Set proper ownership
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose port (Railway will override with $PORT)
EXPOSE 8080

# Health check disabled for Railway deployment
# HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
#     CMD curl -f http://localhost:${PORT:-8080}/health || exit 1

# Keep working directory as /app (where files are located)
WORKDIR /app

# Command to run the application
CMD ["python", "app.py"]
