# Use Python 3.10 slim image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY ../backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY ../backend ./backend

# Create necessary directories
RUN mkdir -p /app/database /app/models /app/logs /app/temp

# Set environment variables
ENV PYTHONPATH=/app
ENV DATABASE_PATH=/app/database/sentinel_x_omega.db
ENV MODELS_DIR=/app/models
ENV LOG_FILE=/app/logs/sentinel_x_omega.log
ENV TEMP_DIR=/app/temp

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Copy startup script
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

# Run the application with startup script
CMD ["/app/docker-entrypoint.sh"]
