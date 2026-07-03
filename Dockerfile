# ==============================================================================
# Enterprise Voice Intelligence Platform - Backend Dockerfile
# ==============================================================================

# Use official Python 3.12 slim image for minimal runtime size
FROM python:3.12-slim

# Set working directory inside the container
WORKDIR /app

# Prevent Python from writing .pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1

# Prevent Python from buffering stdout/stderr (crucial for real-time Docker logging)
ENV PYTHONUNBUFFERED=1

# Add root folder to Python path to ensure module imports resolve correctly
ENV PYTHONPATH=/app

# Install system compilation packages needed for certain wheels (like FAISS)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first to utilize Docker build cache layer caching
COPY requirements.txt .

# Install pinned python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy backend app files
COPY backend /app/backend

# Expose FastAPI server port
EXPOSE 8000

# Start FastAPI application using Uvicorn
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
