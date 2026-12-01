from flask import Flask, jsonify
from routes.session_routes import sessions_bp

# Create Flask application
app = Flask(__name__)

# Register session routes
app.register_blueprint(sessions_bp)


# Home route
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "RP-Cloud Labs Tool-Session API is running"
    }), 200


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
