FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y setuptools wheel pip \
    && rm -rf /usr/local/lib/python3.11/site-packages/setuptools* /usr/local/lib/python3.11/site-packages/pip* /usr/local/lib/python3.11/ensurepip

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8001

# Ensure upload directory has correct permissions for appuser
RUN mkdir -p /app/upload && chown -R appuser:appuser /app/upload

# Run application
CMD ["sh", "-c", "chown -R appuser:appuser /app/upload && uvicorn app.main:app --host 0.0.0.0 --port ${COURSE_SERVICE_PORT}"]