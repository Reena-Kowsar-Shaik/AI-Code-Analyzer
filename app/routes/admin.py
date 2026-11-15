
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import User, Analysis, Repository, RepositoryScan

admin_bp = Blueprint("admin", __name__)


def check_admin():
    user_id = int(get_jwt_identity())
    admin = db.session.get(User, user_id)

    if not admin:
        return None, (jsonify({"message": "User not found"}), 404)

    if admin.role != "admin":
        return None, (jsonify({"message": "Admin access required"}), 403)

    return admin, None


# 1. Admin dashboard statistics
@admin_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def admin_dashboard():

    admin, error = check_admin()

    if error:
        return error

    return jsonify({
        "total_users": User.query.count(),
        "total_admins": User.query.filter_by(role="admin").count(),
        "total_analyses": Analysis.query.count(),
        "total_repositories": Repository.query.count(),
        "total_repository_scans": RepositoryScan.query.count()
    }), 200


# 2. Get all users
@admin_bp.route("/users", methods=["GET"])
@jwt_required()
def get_all_users():

    admin, error = check_admin()

    if error:
        return error

    users = User.query.order_by(User.created_at.desc()).all()

    result = []

    for user in users:
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "created_at": (
                user.created_at.isoformat()
                if user.created_at else None
            )
        })

    return jsonify({
        "total_users": len(result),
        "users": result
    }), 200


# 3. Update user role
@admin_bp.route("/users/<int:user_id>/role", methods=["PATCH"])
@jwt_required()
def update_user_role(user_id):

    admin, error = check_admin()

    if error:
        return error

    data = request.get_json() or {}
    new_role = data.get("role")

    if new_role not in ["user", "admin"]:
        return jsonify({
            "message": "Role must be user or admin"
        }), 400

    target_user = db.session.get(User, user_id)

    if not target_user:
        return jsonify({"message": "User not found"}), 404

    if target_user.id == admin.id and new_role != "admin":
        return jsonify({
            "message": "You cannot remove your own admin role"
        }), 400

    if target_user.role == "admin" and new_role == "user":
        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            return jsonify({
                "message": "At least one admin must remain"
            }), 400

    target_user.role = new_role

    try:
        db.session.commit()

        return jsonify({
            "message": "User role updated successfully",
            "user_id": target_user.id,
            "role": target_user.role
        }), 200

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "message": "Could not update user role",
            "error": str(error)
        }), 500


# 4. Delete user
@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@jwt_required()
def delete_user(user_id):

    admin, error = check_admin()

    if error:
        return error

    target_user = db.session.get(User, user_id)

    if not target_user:
        return jsonify({"message": "User not found"}), 404

    if target_user.id == admin.id:
        return jsonify({
            "message": "You cannot delete your own account"
        }), 400

    if target_user.role == "admin":
        admin_count = User.query.filter_by(role="admin").count()

        if admin_count <= 1:
            return jsonify({
                "message": "At least one admin must remain"
            }), 400

    try:
        RepositoryScan.query.filter_by(
            user_id=target_user.id
        ).delete(synchronize_session=False)

        Analysis.query.filter_by(
            user_id=target_user.id
        ).delete(synchronize_session=False)

        Repository.query.filter_by(
            user_id=target_user.id
        ).delete(synchronize_session=False)

        db.session.delete(target_user)
        db.session.commit()

        return jsonify({
            "message": "User deleted successfully"
        }), 200

    except Exception as error:
        db.session.rollback()

        return jsonify({
            "message": "Could not delete user",
            "error": str(error)
        }), 500
