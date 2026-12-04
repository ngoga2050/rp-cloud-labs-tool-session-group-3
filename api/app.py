from flask import Flask, jsonify, send_from_directory
from routes.session_routes import sessions_bp
import os

# Create Flask application
app = Flask(__name__, static_folder=None)

# Register session routes
app.register_blueprint(sessions_bp)

# Frontend directory
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")


# Display graphical website
@app.route("/", methods=["GET"])
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


# Serve frontend CSS, JavaScript and other static files
@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# Health check
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "success",
        "service": "Tool-Session Service",
        "message": "RP-Cloud Labs API is running"
    }), 200


# Start application
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
