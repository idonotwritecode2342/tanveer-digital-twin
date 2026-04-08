#!/bin/bash
# Start script for Health Digital Twin app

# Set environment variables
export HEALTH_API_TOKEN=${HEALTH_API_TOKEN:-""}
export PORT=${PORT:-5000}

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    exit 1
fi

# Check if dependencies are installed
if ! python3 -c "import flask" &> /dev/null; then
    echo "Installing Python dependencies..."
    pip3 install -r requirements.txt
fi

# Start the Flask app
echo "Starting Health Digital Twin app on port $PORT..."
python3 app.py