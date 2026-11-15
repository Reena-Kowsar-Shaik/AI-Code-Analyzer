
import json
import os
import subprocess
import sys
import tempfile


def scan_security(code):
    temp_path = None

    try:
        # Create a temporary Python file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
            encoding="utf-8"
        ) as temp_file:
            temp_file.write(code)
            temp_path = temp_file.name

        # Run Bandit security scanner
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "bandit",
                "-f",
                "json",
                temp_path
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        # Read JSON report
        if not result.stdout.strip():
            return {
                "status": "error",
                "message": result.stderr
            }

        report = json.loads(result.stdout)

        issues = []

        for item in report.get("results", []):
            issues.append({
                "issue": item.get("issue_text"),
                "severity": item.get("issue_severity"),
                "confidence": item.get("issue_confidence"),
                "line": item.get("line_number"),
                "test_id": item.get("test_id")
            })

        return {
            "status": "success",
            "total_issues": len(issues),
            "security_issues": issues
        }

    except Exception as error:
        return {
            "status": "error",
            "message": str(error)
        }

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
