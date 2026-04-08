#!/bin/bash
# Production start script using Gunicorn

# Set environment variables
export HEALTH_API_TOKEN=${HEALTH_API_TOKEN:-""}
export PORT=${PORT:-5000}

# Check if HEALTH_API_TOKEN is set
if [ -z "$HEALTH_API_TOKEN" ]; then
    echo "WARNING: HEALTH_API_TOKEN environment variable is not set."
    echo "The app will run with default demo data."
    echo "Set HEALTH_API_TOKEN to enable live health data."
    echo ""
fi

# Start Gunicorn
echo "Starting Health Digital Twin in production mode on port $PORT..."
exec gunicorn \
    --bind 0.0.0.0:$PORT \
    --workers 2 \
    --threads 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    app:app