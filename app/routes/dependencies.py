from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.services.dependency_scanner import scan_dependencies


dependencies_bp = Blueprint("dependencies", __name__)


@dependencies_bp.route("/scan", methods=["POST"])
@jwt_required()
def scan_dependency_file():
    """
    Scan requirements.txt content or uploaded file for security vulnerabilities.
    """
    content = ""

    # Check for file upload first
    if "file" in request.files:
        uploaded_file = request.files["file"]
        if uploaded_file.filename != "":
            try:
                content = uploaded_file.read().decode("utf-8", errors="ignore")
            except Exception as err:
                return jsonify({
                    "status": "error",
                    "message": f"Failed to read uploaded file: {str(err)}"
                }), 400

    # Otherwise check JSON body
    if not content:
        data = request.get_json(silent=True) or {}
        content = data.get("requirements", "")

    if not isinstance(content, str) or not content.strip():
        return jsonify({
            "status": "error",
            "message": "Please provide requirements.txt content or upload a file."
        }), 400

    result = scan_dependencies(content)

    if result.get("status") == "error":
        return jsonify(result), 400

    return jsonify(result), 200

