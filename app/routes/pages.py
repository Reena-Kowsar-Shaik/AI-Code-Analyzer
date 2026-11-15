
from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def home():
    return render_template("login.html")


@pages_bp.route("/login")
def login():
    return render_template("login.html")


@pages_bp.route("/register")
def register():
    return render_template("register.html")


@pages_bp.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@pages_bp.route("/analyzer")
def analyzer():
    return render_template("analyzer.html")


@pages_bp.route("/repositories")
def repositories():
    return render_template("repositories.html")


@pages_bp.route("/history")
def history():
    return render_template("history.html")


@pages_bp.route("/analysis/<int:analysis_id>")
def analysis_details(analysis_id):
    return render_template(
        "analysis_details.html",
        analysis_id=analysis_id
    )


@pages_bp.route("/repository-history")
def repository_history():
    return render_template("repository_history.html")

@pages_bp.route("/dependencies")
def dependencies():
    return render_template("dependencies.html")


@pages_bp.route("/admin")
def admin():
    return render_template("admin.html")