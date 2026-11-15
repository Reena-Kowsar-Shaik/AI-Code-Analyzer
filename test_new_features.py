import os
import sys

from app import create_app
from app.services.ai_reviewer import review_python_code
from app.services.dependency_scanner import scan_dependencies


def test_ai_reviewer():
    print("=== Testing AI Reviewer ===")
    sample_code = """
import os
import sys

def calculate_totals(data=[]):
    total = 0
    for i in range(len(data)):
        total += data[i]
    return total
"""
    result = review_python_code(sample_code)
    assert result["status"] == "success", f"AI Review failed: {result}"
    assert "complexity_analysis" in result, "Missing complexity analysis"
    assert "suggestions" in result, "Missing suggestions"
    assert "refactored_code" in result, "Missing refactored code"
    assert len(result["suggestions"]) > 0, "Expected suggestions for mutable default & un-pythonic loop"
    
    print("✓ Engine:", result.get("engine"))
    print("✓ Summary:", result.get("summary"))
    print("✓ Suggestions Count:", len(result.get("suggestions")))
    print("✓ Refactored Code Preview:\n", result.get("refactored_code")[:150], "...\n")


def test_dependency_scanner():
    print("=== Testing Dependency Scanner ===")
    sample_reqs = """
# Production requirements
flask==1.1.2
requests==2.20.0
django==2.2.0
urllib3==1.25.8
pytest==7.4.0
"""
    result = scan_dependencies(sample_reqs)
    assert result["status"] == "success", f"Dependency scanner failed: {result}"
    assert result["total_packages"] == 5, f"Expected 5 packages, got {result['total_packages']}"
    assert result["vulnerable_packages"] >= 3, "Expected vulnerable packages detected"
    assert result["total_vulnerabilities"] >= 4, "Expected multiple vulnerabilities detected"
    
    print("✓ Scanned Packages:", result["total_packages"])
    print("✓ Vulnerable Packages:", result["vulnerable_packages"])
    print("✓ Total Vulnerabilities:", result["total_vulnerabilities"])
    print("✓ Severity Breakdown:", result["severity_breakdown"])
    print("✓ Package findings:")
    for pkg in result["packages"]:
        print(f"  - {pkg['package_name']} (v{pkg['installed_version']}): {pkg['status']} -> {pkg['recommended_fix']}")


def test_flask_app_routes():
    print("=== Testing Flask Routes Integration ===")
    app = create_app()
    with app.test_client() as client:
        # Test dependencies endpoint with anonymous request (should be 401 unauthorized because of JWT)
        resp = client.post("/api/dependencies/scan", json={"requirements": "flask==1.1.2"})
        assert resp.status_code == 401, f"Expected 401 for unauthorized, got {resp.status_code}"
        print("✓ /api/dependencies/scan correctly enforces JWT auth")

        # Test ai review endpoint with anonymous request (should be 401)
        resp2 = client.post("/api/ai/review", json={"code": "x = 1"})
        assert resp2.status_code == 401, f"Expected 401 for unauthorized, got {resp2.status_code}"
        print("✓ /api/ai/review correctly enforces JWT auth")

        # Test pages endpoints (HTML)
        pages = ["/dependencies", "/analyzer", "/dashboard", "/repositories", "/history"]
        for p in pages:
            page_resp = client.get(p)
            assert page_resp.status_code == 200, f"Page {p} returned {page_resp.status_code}"
            print(f"✓ Page {p} renders 200 OK")


if __name__ == "__main__":
    test_ai_reviewer()
    print()
    test_dependency_scanner()
    print()
    test_flask_app_routes()
    print("\nALL FEATURE TESTS PASSED SUCCESSFULLY! 🎉")

