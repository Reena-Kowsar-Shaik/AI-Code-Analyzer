from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models import Analysis, Repository, RepositoryScan


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_dashboard():

    user_id = int(get_jwt_identity())

    # Fetch user's code analyses
    analyses = Analysis.query.filter_by(
        user_id=user_id
    ).order_by(
        Analysis.created_at.desc()
    ).all()

    # Fetch user's repositories
    repositories = Repository.query.filter_by(
        user_id=user_id
    ).all()

    # Fetch user's repository scans
    repository_scans = RepositoryScan.query.filter_by(
        user_id=user_id
    ).order_by(
        RepositoryScan.created_at.desc()
    ).all()

    total_analyses = len(analyses)
    total_repositories = len(repositories)
    total_repository_scans = len(repository_scans)

    # Quality statistics
    total_score = 0
    score_count = 0

    ratings = {
        "Excellent": 0,
        "Good": 0,
        "Moderate": 0,
        "Poor": 0
    }

    # Security statistics
    security_summary = {
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0
    }

    # Duplicate statistics
    total_duplicate_groups = 0
    total_duplicate_functions = 0
    total_dependency_vulnerabilities = 0

    recent_analyses = []
    recent_repository_scans = []

    # Process individual code analyses
    for record in analyses:

        quality = record.quality_result or {}
        security = record.security_result or {}

        debt = quality.get("technical_debt", {})

        if isinstance(debt, dict):

            score = debt.get("technical_debt_score")

            if isinstance(score, (int, float)):
                total_score += score
                score_count += 1

            rating = debt.get("quality_rating")

            if rating in ratings:
                ratings[rating] += 1

        # Count security issues from individual analyses
        issues = security.get("security_issues", [])

        if isinstance(issues, list):
            for issue in issues:

                if not isinstance(issue, dict):
                    continue

                severity = issue.get("severity", "").upper()

                if severity in security_summary:
                    security_summary[severity] += 1

        # Count duplicate functions from individual analyses
        duplicate_data = quality.get("duplicate_detection", {})

        if isinstance(duplicate_data, dict):
            total_duplicate_groups += duplicate_data.get(
                "total_duplicate_groups", 0
            )
            total_duplicate_functions += duplicate_data.get(
                "duplicate_functions_count", 0
            )

    # Process repository scan reports
    for scan in repository_scans:

        result = scan.scan_result or {}

        if not isinstance(result, dict):
            continue

        duplicate_data = result.get("duplicate_detection", {})

        if isinstance(duplicate_data, dict):
            total_duplicate_groups += duplicate_data.get(
                "total_duplicate_groups", 0
            )
            total_duplicate_functions += duplicate_data.get(
                "duplicate_functions_count", 0
            )

        dep_data = result.get("dependency_scan", {})
        if isinstance(dep_data, dict):
            total_dependency_vulnerabilities += dep_data.get("total_vulnerabilities", 0)

        # Count security issues from repository file results
        file_results = result.get("file_results", [])

        if isinstance(file_results, list):
            for file_result in file_results:

                if not isinstance(file_result, dict):
                    continue

                security = file_result.get("security_analysis", {})
                issues = security.get("security_issues", [])

                if isinstance(issues, list):
                    for issue in issues:

                        if not isinstance(issue, dict):
                            continue

                        severity = issue.get(
                            "severity", ""
                        ).upper()

                        if severity in security_summary:
                            security_summary[severity] += 1

        # Add recent repository scan activity
        summary = result.get("repository_summary", {})

        if not isinstance(summary, dict):
            summary = {}

        recent_repository_scans.append({
            "scan_id": scan.id,
            "repository_id": scan.repository_id,
            "repository_url": scan.repository_url,
            "files_scanned": result.get(
                "successfully_scanned",
                summary.get("total_files", 0)
            ),
            "security_issues": summary.get(
                "total_security_issues", 0
            ),
            "duplicate_functions": duplicate_data.get(
                "duplicate_functions_count", 0
            ) if isinstance(duplicate_data, dict) else 0,
            "created_at": scan.created_at.isoformat()
        })

    # Calculate average technical debt score
    average_score = (
        round(total_score / score_count, 2)
        if score_count > 0 else 0
    )

    # Prepare latest five code analyses
    for record in analyses[:5]:

        quality = record.quality_result or {}
        debt = quality.get("technical_debt", {})

        recent_analyses.append({
            "analysis_id": record.id,
            "technical_debt_score": debt.get(
                "technical_debt_score", 0
            ),
            "quality_rating": debt.get(
                "quality_rating", "Not available"
            ),
            "created_at": record.created_at.isoformat()
        })

    return jsonify({

        "message": "Dashboard data retrieved successfully",

        "overview": {
            "total_analyses": total_analyses,
            "total_repositories": total_repositories,
            "total_repository_scans": total_repository_scans,
            "average_technical_debt_score": average_score,
            "total_duplicate_groups": total_duplicate_groups,
            "total_duplicate_functions": total_duplicate_functions,
            "total_dependency_vulnerabilities": total_dependency_vulnerabilities
        },

        "quality_distribution": ratings,

        "security_summary": security_summary,

        "recent_analyses": recent_analyses,

        "recent_repository_scans": recent_repository_scans[:5]

    }), 200