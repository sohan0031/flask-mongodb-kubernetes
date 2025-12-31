# app.py
from flask import Flask, request, jsonify
from pymongo import MongoClient, errors
from datetime import datetime
import os
import time
import threading
import logging

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Read MongoDB URI from environment (expected: mongodb://user:pass@host:27017/?authSource=admin)
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017/")

# Initialize Mongo client (lazy connect pattern)
def get_db_client():
    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        # trigger a server selection to detect bad URIs early
        client.server_info()
        return client
    except errors.ServerSelectionTimeoutError as e:
        logger.error("Unable to connect to MongoDB: %s", e)
        raise

# Create a global client on first use
_client = None
def client_instance():
    global _client
    if _client is None:
        _client = get_db_client()
    return _client

def get_collection():
    client = client_instance()
    db = client.get_database("flask_db")
    return db.get_collection("data")

@app.route("/", methods=["GET"])
def index():
    now = datetime.utcnow().isoformat() + "Z"
    return jsonify({
        "message": "Flask MongoDB demo",
        "time_utc": now,
        "mongodb_uri": bool(os.environ.get("MONGODB_URI"))
    }), 200

@app.route("/data", methods=["GET", "POST"])
def data():
    coll = get_collection()
    if request.method == "POST":
        try:
            payload = request.get_json(force=True)
        except Exception:
            return jsonify({"error": "Invalid JSON payload"}), 400

        # Basic validation: must be a dict
        if not isinstance(payload, dict):
            return jsonify({"error": "JSON body must be an object"}), 400

        payload["_created_at"] = datetime.utcnow()
        result = coll.insert_one(payload)
        return jsonify({"status": "inserted", "inserted_id": str(result.inserted_id)}), 201

    # GET: return documents (limit to 100 for safety)
    docs = list(coll.find({}, {"_id": 0}).sort("_created_at", -1).limit(100))
    return jsonify(docs), 200

@app.route("/burn", methods=["GET"])
def burn_cpu():
    """
    Endpoint to create CPU load. Query params:
      - seconds (int): how long the busy loop should run (default 10)
      - iterations (int): internal loop iterations to increase CPU intensity (default 1000000)
    This spawns a thread so the HTTP request returns quickly and the worker continues to burn CPU.
    """
    try:
        seconds = int(request.args.get("seconds", "10"))
        iterations = int(request.args.get("iterations", "1000000"))
    except ValueError:
        return jsonify({"error": "seconds and iterations must be integers"}), 400

    def busy_loop(secs, iters):
        end = time.time() + secs
        # tight math loop to consume CPU
        while time.time() < end:
            x = 0.0
            for _ in range(iters):
                x += 3.141592653589793 * 2.718281828459045

    t = threading.Thread(target=busy_loop, args=(seconds, iterations), daemon=True)
    t.start()
    return jsonify({"status": "burn_started", "seconds": seconds, "iterations": iterations}), 200

if __name__ == "__main__":
    # Dev server. For production-like local testing use gunicorn as shown in instructions.
    app.run(host="0.0.0.0", port=5000, debug=False)
