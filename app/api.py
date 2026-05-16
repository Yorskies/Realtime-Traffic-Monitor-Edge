from flask import Blueprint, jsonify
from .state import STATE
from config import CONFIG

api_bp = Blueprint("api", __name__)


@api_bp.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "cameras": [c.id for c in CONFIG.cameras],
    }), 200


@api_bp.route("/cameras", methods=["GET"])
def list_cameras():
    data = STATE.get_all()
    return jsonify(data), 200


@api_bp.route("/cameras/<camera_id>", methods=["GET"])
def camera_detail(camera_id):
    data = STATE.get(camera_id)
    if data is None:
        return jsonify({"error": "camera not found or no data yet"}), 404
    return jsonify(data), 200
