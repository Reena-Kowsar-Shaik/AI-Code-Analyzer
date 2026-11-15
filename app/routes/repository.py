
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import Repository, RepositoryScan
from app.services.github_scanner import scan_github_repository


repo_bp = Blueprint("repository", __name__)


@repo_bp.route("/add", methods=["POST"])
@jwt_required()
def add_repository():

    data = request.get_json() or {}
    repo_url = data.get("repo_url", "").strip()

    if not repo_url:
        return jsonify({"message": "Repository URL is required"}), 400

    user_id = int(get_jwt_identity())

    repo_name = repo_url.rstrip("/").split("/")[-1]

    if repo_name.endswith(".git"):
        repo_name = repo_name[:-4]

    repository = Repository(
        user_id=user_id,
        repo_name=repo_name,
        repo_url=repo_url,
        status="pending"
    )

    try:
        db.session.add(repository)
        db.session.commit()

        return jsonify({
            "message": "Repository added successfully",
            "repository_id": repository.id
        }), 201

    except Exception as error:
        db.session.rollback()
        return jsonify({
            "message": "Failed to add repository",
            "error": str(error)
        }), 500


@repo_bp.route("/scan", methods=["POST"])
@jwt_required()
def scan_repository():

    data = request.get_json() or {}
    repository_id = data.get("repository_id")

    if not repository_id:
        return jsonify({"message": "Repository ID is required"}), 400

    user_id = int(get_jwt_identity())

    repository = Repository.query.filter_by(
        id=repository_id,
        user_id=user_id
    ).first()

    if not repository:
        return jsonify({"message": "Repository not found"}), 404

    result = scan_github_repository(repository.repo_url)

    if result.get("status") != "success":
        repository.status = "failed"
        db.session.commit()
        return jsonify(result), 400

    try:
        scan_record = RepositoryScan(
            user_id=user_id,
            repository_id=repository.id,
            repository_url=repository.repo_url,
            scan_result=result
        )

        repository.status = "scanned"

        db.session.add(scan_record)
        db.session.commit()

        return jsonify({
            "message": "Repository scanned and report saved successfully",
            "scan_id": scan_record.id,
            **result
        }), 200

    except Exception as error:
        db.session.rollback()
        return jsonify({
            "message": "Failed to save repository report",
            "error": str(error)
        }), 500


@repo_bp.route("/list", methods=["GET"])
@jwt_required()
def list_repositories():

    user_id = int(get_jwt_identity())

    repositories = Repository.query.filter_by(
        user_id=user_id
    ).order_by(Repository.created_at.desc()).all()

    result = []

    for repository in repositories:
        result.append({
            "id": repository.id,
            "repo_name": repository.repo_name,
            "repo_url": repository.repo_url,
            "status": repository.status,
            "created_at": repository.created_at.isoformat()
        })

    return jsonify({
        "repositories": result,
        "total": len(result)
    }), 200


@repo_bp.route("/last-report", methods=["GET"])
@jwt_required()
def last_repository_report():

    user_id = int(get_jwt_identity())

    record = RepositoryScan.query.filter_by(
        user_id=user_id
    ).order_by(RepositoryScan.created_at.desc()).first()

    if not record:
        return jsonify({
            "message": "No repository scan report found"
        }), 404

    return jsonify({
        "scan_id": record.id,
        "repository_id": record.repository_id,
        "repository_url": record.repository_url,
        "repository_summary": record.scan_result.get(
            "repository_summary", {}
        ),
        "duplicate_detection": record.scan_result.get(
            "duplicate_detection", {}
        ),
        "dependency_scan": record.scan_result.get(
            "dependency_scan", {}
        ),
        "file_results": record.scan_result.get(
            "file_results", []
        ),
        "created_at": record.created_at.isoformat()
    }), 200


@repo_bp.route("/scan-history", methods=["GET"])
@jwt_required()
def repository_scan_history():

    user_id = int(get_jwt_identity())

    records = RepositoryScan.query.filter_by(
        user_id=user_id
    ).order_by(RepositoryScan.created_at.desc()).all()

    history = []

    for record in records:
        history.append({
            "scan_id": record.id,
            "repository_id": record.repository_id,
            "repository_url": record.repository_url,
            "repository_summary": record.scan_result.get(
                "repository_summary", {}
            ),
            "duplicate_detection": record.scan_result.get(
                "duplicate_detection", {}
            ),
            "dependency_scan": record.scan_result.get(
                "dependency_scan", {}
            ),
            "created_at": record.created_at.isoformat()
        })

    return jsonify({
        "total_scans": len(history),
        "history": history
    }), 200
