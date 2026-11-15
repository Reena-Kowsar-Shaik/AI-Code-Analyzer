
import os
import re
import shutil
import subprocess
import tempfile

from urllib.parse import urlparse

from app.services.code_analyzer import analyze_python_code
from app.services.security_scanner import scan_security
from app.services.technical_debt import calculate_technical_debt
from app.services.repository_report import generate_repository_summary
from app.services.repository_duplicate_detector import (
    detect_repository_duplicates
)
from app.services.dependency_scanner import scan_dependencies


MAX_FILES = 50
MAX_FILE_SIZE = 1024 * 1024

SKIP_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "site-packages",
    "migrations",
    ".idea",
    ".vscode"
}


def validate_github_url(repo_url):
    """Validate a public GitHub repository URL."""

    if not isinstance(repo_url, str):
        return False

    repo_url = repo_url.strip()

    try:
        parsed = urlparse(repo_url)

        if parsed.scheme != "https":
            return False

        if parsed.hostname != "github.com":
            return False

        if parsed.username or parsed.password or parsed.port:
            return False

        if parsed.query or parsed.fragment:
            return False

        path = parsed.path.strip("/")
        parts = path.split("/")

        if len(parts) != 2:
            return False

        owner, repository = parts

        if not re.fullmatch(r"[A-Za-z0-9-]+", owner):
            return False

        if not re.fullmatch(r"[A-Za-z0-9._-]+", repository):
            return False

        if repository.endswith(".git"):
            repository = repository[:-4]

        return bool(repository)

    except Exception:
        return False


def clone_repository(repo_url, destination):
    """Clone a public GitHub repository using shallow cloning."""

    command = [
        "git",
        "-c", "protocol.ext.allow=never",
        "-c", "protocol.file.allow=never",
        "clone",
        "--depth", "1",
        "--single-branch",
        "--no-tags",
        "--",
        repo_url,
        destination
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr.strip() or "Git clone failed."
        )


def get_python_files(repository_path):
    """Find Python files while skipping unnecessary directories."""

    python_files = []

    for root, directories, files in os.walk(repository_path):

        directories[:] = [
            directory
            for directory in directories
            if directory not in SKIP_DIRECTORIES
        ]

        for file_name in files:

            if not file_name.endswith(".py"):
                continue

            file_path = os.path.join(root, file_name)

            try:
                file_size = os.path.getsize(file_path)

                if file_size > MAX_FILE_SIZE:
                    continue

                python_files.append(file_path)

                if len(python_files) >= MAX_FILES:
                    return python_files

            except OSError:
                continue

    return python_files


def scan_single_file(file_path, repository_path):
    """Analyze one Python file."""

    relative_path = os.path.relpath(
        file_path,
        repository_path
    )

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="replace"
        ) as file:
            code = file.read()

        # 1. Code Quality Analysis
        quality_result = analyze_python_code(code)

        if quality_result.get("status") == "error":
            return {
                "file_name": relative_path,
                "status": "error",
                "message": quality_result.get("message")
            }

        # 2. Security Analysis
        security_result = scan_security(code)

        if security_result.get("status") == "error":
            return {
                "file_name": relative_path,
                "status": "error",
                "message": security_result.get("message")
            }

        # 3. Technical Debt Analysis
        debt_result = calculate_technical_debt(
            quality_result,
            security_result
        )

        # 4. Return results with source code temporarily
        return {
            "file_name": relative_path,
            "status": "success",
            "source_code": code,
            "quality_analysis": quality_result,
            "security_analysis": security_result,
            "technical_debt": debt_result
        }

    except Exception as error:
        return {
            "file_name": relative_path,
            "status": "error",
            "message": str(error)
        }


def scan_github_repository(repo_url):
    """Clone and scan a public GitHub repository."""

    if not validate_github_url(repo_url):
        return {
            "status": "error",
            "message": "Invalid GitHub repository URL."
        }

    temporary_directory = tempfile.mkdtemp(
        prefix="github_code_scan_"
    )

    repository_path = os.path.join(
        temporary_directory,
        "repository"
    )

    try:
        # Step 1: Clone repository
        clone_repository(
            repo_url,
            repository_path
        )

        # Step 2: Find Python files
        python_files = get_python_files(
            repository_path
        )

        if not python_files:
            return {
                "status": "error",
                "message": "No eligible Python files found."
            }

        # Step 3: Analyze every Python file
        file_results = []

        for file_path in python_files:

            result = scan_single_file(
                file_path,
                repository_path
            )

            file_results.append(result)

        # Step 4: Keep successfully analyzed files
        successful_results = [
            item
            for item in file_results
            if item.get("status") == "success"
        ]

        if not successful_results:
            return {
                "status": "error",
                "message": "Unable to analyze the repository files.",
                "file_results": file_results
            }

        # Step 5: Detect duplicate functions across files
        duplicate_result = detect_repository_duplicates(
            successful_results
        )

        # Step 6: Generate repository summary
        repository_summary = generate_repository_summary(
            successful_results
        )

        # Add duplication information to summary
        repository_summary["duplicate_functions_count"] = (
            duplicate_result["duplicate_functions_count"]
        )

        repository_summary["total_duplicate_groups"] = (
            duplicate_result["total_duplicate_groups"]
        )

        # Step 6.5: Scan dependencies if requirements.txt exists
        dependency_scan_result = None
        for root, _, files in os.walk(repository_path):
            if "requirements.txt" in files:
                req_file_path = os.path.join(root, "requirements.txt")
                try:
                    with open(req_file_path, "r", encoding="utf-8", errors="ignore") as f:
                        dependency_scan_result = scan_dependencies(f.read())
                    break
                except Exception as err:
                    dependency_scan_result = {"status": "error", "message": str(err)}

        if not dependency_scan_result:
            dependency_scan_result = {
                "status": "info",
                "message": "No requirements.txt found in repository.",
                "total_packages": 0,
                "vulnerable_packages": 0,
                "total_vulnerabilities": 0,
                "packages": []
            }

        repository_summary["dependency_vulnerabilities"] = dependency_scan_result.get("total_vulnerabilities", 0)
        repository_summary["vulnerable_packages"] = dependency_scan_result.get("vulnerable_packages", 0)

        # Step 7: Remove temporary source code before saving
        clean_file_results = []

        for item in file_results:

            clean_item = item.copy()

            clean_item.pop("source_code", None)

            clean_file_results.append(clean_item)

        # Step 8: Return complete report
        return {
            "status": "success",
            "repository_url": repo_url,
            "total_files_found": len(python_files),
            "successfully_scanned": len(successful_results),
            "failed_files": len(file_results) - len(successful_results),
            "repository_summary": repository_summary,
            "duplicate_detection": duplicate_result,
            "dependency_scan": dependency_scan_result,
            "file_results": clean_file_results
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "message": "Repository cloning timed out."
        }

    except FileNotFoundError:
        return {
            "status": "error",
            "message": "Git is not installed or is not available in PATH."
        }

    except Exception as error:
        return {
            "status": "error",
            "message": str(error)
        }

    finally:
        # Step 9: Remove temporary cloned repository
        if os.path.exists(temporary_directory):
            shutil.rmtree(
                temporary_directory,
                ignore_errors=True
            )
