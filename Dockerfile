# Use a slim Python base image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONIOENCODING=utf-8

# Set working directory
WORKDIR /app

# Install system dependencies if any are needed
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency requirements
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code
COPY . .

# Install the application in editable/package mode
RUN pip install -e .

# Create the logs directory and ensure it has write permissions
RUN mkdir -p logs && chmod 777 logs

# Set the default entrypoint to run the CLI
ENTRYPOINT ["trading-bot"]

# Default command if no arguments are passed (starts interactive mode)
CMD []
