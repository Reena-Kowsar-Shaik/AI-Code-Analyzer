
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager

from config import Config


# Initialize extensions first
db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # Initialize extensions with Flask app
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # Import models only after db is initialized
    from app.models import User, Repository, Analysis, RepositoryScan

    # Import all route blueprints inside create_app
    from app.routes.auth import auth_bp
    from app.routes.repository import repo_bp
    from app.routes.analysis import analysis_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.pages import pages_bp
    from app.routes.admin import admin_bp
    from app.routes.dependencies import dependencies_bp

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(repo_bp, url_prefix="/api/repositories")
    app.register_blueprint(analysis_bp, url_prefix="/api")
    app.register_blueprint(dashboard_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(dependencies_bp, url_prefix="/api/dependencies")
    app.register_blueprint(pages_bp)

    # Database connection test
    @app.route("/test-db")
    def test_db():

        try:
            db.session.execute(db.text("SELECT 1"))

            return jsonify({
                "message": "MySQL Database Connected Successfully!"
            }), 200

        except Exception as error:

            return jsonify({
                "message": "Database connection failed",
                "error": str(error)
            }), 500

    return app
