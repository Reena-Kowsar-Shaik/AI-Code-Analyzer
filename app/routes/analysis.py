
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import Analysis

from app.services.code_analyzer import analyze_python_code
from app.services.security_scanner import scan_security
from app.services.technical_debt import calculate_technical_debt
from app.services.duplicate_detector import detect_duplicate_functions
from app.services.ai_reviewer import review_python_code


analysis_bp = Blueprint("analysis", __name__)


# -----------------------------------------
# 1. Analyze Python Code
# -----------------------------------------

@analysis_bp.route("/analyze", methods=["POST"])
@jwt_required()
def analyze_code():

    data = request.get_json() or {}
    code = data.get("code", "")

    if not isinstance(code, str) or not code.strip():
        return jsonify({
            "message": "Please provide valid Python code"
        }), 400

    # Code Quality Analysis
    quality_result = analyze_python_code(code)

    if quality_result["status"] == "error":
        return jsonify(quality_result), 400

    # Code Duplication Detection
    duplicate_result = detect_duplicate_functions(code)

    # Store duplication report inside Quality Result
    quality_result["duplicate_detection"] = duplicate_result

    # Security Analysis
    security_result = scan_security(code)

    if security_result["status"] == "error":
        return jsonify(security_result), 500

    # Technical Debt Analysis
    technical_debt_result = calculate_technical_debt(
        quality_result,
        security_result
    )

    # Save Technical Debt inside Quality Result
    quality_result["technical_debt"] = technical_debt_result

    # AI-Powered Code Review & Automated Refactoring
    ai_review_result = None
    if data.get("include_ai", True):
        ai_review_result = review_python_code(code)
        quality_result["ai_review"] = ai_review_result

    # Save Analysis in MySQL
    new_analysis = Analysis(
        user_id=int(get_jwt_identity()),
        code=code,
        quality_result=quality_result,
        security_result=security_result
    )

    try:
        db.session.add(new_analysis)
        db.session.commit()

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "message": "Failed to save analysis",
            "error": str(error)
        }), 500

    # Return Complete Analysis Report
    return jsonify({
        "message": "Code analysis completed and saved successfully",
        "analysis_id": new_analysis.id,
        "quality_analysis": quality_result,
        "security_analysis": security_result,
        "technical_debt": technical_debt_result,
        "duplicate_detection": duplicate_result,
        "ai_review": ai_review_result
    }), 200


# -----------------------------------------
# 2. Get Analysis History
# -----------------------------------------

@analysis_bp.route("/history", methods=["GET"])
@jwt_required()
def analysis_history():

    user_id = int(get_jwt_identity())

    records = Analysis.query.filter_by(
        user_id=user_id
    ).order_by(
        Analysis.created_at.desc()
    ).all()

    history = []

    for record in records:

        history.append({
            "analysis_id": record.id,
            "quality_analysis": record.quality_result,
            "security_analysis": record.security_result,
            "technical_debt": record.quality_result.get(
                "technical_debt", {}
            ),
            "duplicate_detection": record.quality_result.get(
                "duplicate_detection", {}
            ),
            "ai_review": record.quality_result.get(
                "ai_review", {}
            ),
            "created_at": record.created_at.isoformat()
        })

    return jsonify({
        "total_analyses": len(history),
        "history": history
    }), 200


# -----------------------------------------
# 3. Get Single Analysis by ID
# -----------------------------------------

@analysis_bp.route("/history/<int:analysis_id>", methods=["GET"])
@jwt_required()
def get_analysis(analysis_id):

    user_id = int(get_jwt_identity())

    record = Analysis.query.filter_by(
        id=analysis_id,
        user_id=user_id
    ).first()

    if not record:
        return jsonify({
            "message": "Analysis not found"
        }), 404

    return jsonify({
        "analysis_id": record.id,
        "code": record.code,
        "quality_analysis": record.quality_result,
        "security_analysis": record.security_result,
        "technical_debt": record.quality_result.get(
            "technical_debt", {}
        ),
        "duplicate_detection": record.quality_result.get(
            "duplicate_detection", {}
        ),
        "ai_review": record.quality_result.get(
            "ai_review", {}
        ),
        "created_at": record.created_at.isoformat()
    }), 200


# -----------------------------------------
# 4. On-Demand AI Code Review & Refactoring
# -----------------------------------------

@analysis_bp.route("/ai/review", methods=["POST"])
@jwt_required()
def ai_review():
    data = request.get_json() or {}
    code = data.get("code", "")
    analysis_id = data.get("analysis_id")

    user_id = int(get_jwt_identity())

    record = None
    if analysis_id:
        record = Analysis.query.filter_by(id=analysis_id, user_id=user_id).first()
        if not record:
            return jsonify({"message": "Analysis record not found"}), 404
        if not code:
            code = record.code

    if not isinstance(code, str) or not code.strip():
        return jsonify({"message": "Please provide valid Python code to review"}), 400

    result = review_python_code(code)

    if record and result.get("status") == "success":
        # Save or update AI review in DB
        qr = dict(record.quality_result) if record.quality_result else {}
        qr["ai_review"] = result
        record.quality_result = qr
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()

    return jsonify(result), 200
