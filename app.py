"""
Flask web app for 3D health data visualization digital twin.
Backend API that fetches live health data and serves static files.
"""
import os
import requests
from flask import Flask, render_template, jsonify, send_from_directory
from datetime import datetime

app = Flask(__name__)

# Health API configuration
HEALTH_API_BASE = "https://health-api-production-f082.up.railway.app"
HEALTH_API_TOKEN = os.environ.get("HEALTH_API_TOKEN", "")


def fetch_health_data():
    """Fetch today's health data from the health API."""
    if not HEALTH_API_TOKEN:
        return {
            "heartRate": 72,
            "steps": 5000,
            "sleepHours": 7.5,
            "waterMl": 1500,
            "activeCalories": 300,
            "weightKg": 75.0,
            "error": "No API token configured"
        }

    try:
        url = f"{HEALTH_API_BASE}/api/health/{HEALTH_API_TOKEN}/today"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Extract relevant fields
        return {
            "heartRate": data.get("heartRate", 72),
            "steps": data.get("steps", 5000),
            "sleepHours": data.get("sleepHours", 7.5),
            "waterMl": data.get("waterMl", 1500),
            "activeCalories": data.get("activeCalories", 300),
            "weightKg": data.get("weightKg", 75.0),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "heartRate": 72,
            "steps": 5000,
            "sleepHours": 7.5,
            "waterMl": 1500,
            "activeCalories": 300,
            "weightKg": 75.0,
            "error": str(e)
        }


@app.route('/')
def index():
    """Serve the main page with Three.js visualization."""
    return render_template('index.html')


@app.route('/api/health')
def get_health():
    """API endpoint to get current health data."""
    data = fetch_health_data()
    return jsonify(data)


@app.route('/api/health/today')
def get_health_today():
    """API endpoint for today's health data (alias)."""
    data = fetch_health_data()
    return jsonify(data)


@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files."""
    return send_from_directory('static', filename)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)