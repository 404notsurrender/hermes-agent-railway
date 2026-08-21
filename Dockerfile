# Hermes Agent on Railway
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create directory for persistent Hermes config/data
RUN mkdir -p /data/hermes

# Environment variables for Hermes config location
ENV HERMES_CONFIG_DIR=/data/hermes
ENV HERMES_DATA_DIR=/data/hermes

# Expose port (Railway uses PORT env var)
EXPOSE 8000

# Run the application
CMD ["python", "hermes_wrapper.py"]