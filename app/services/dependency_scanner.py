import json
import re
import urllib.request
import urllib.error


# Embedded high-confidence database of known Python vulnerabilities for offline/instant evaluation
KNOWN_VULNERABILITY_CATALOG = {
    "requests": [
        {
            "max_vulnerable": "2.31.0",
            "cve": "CVE-2023-32681",
            "severity": "HIGH",
            "summary": "Unintended leak of Proxy-Authorization headers to destination server across HTTPS redirects.",
            "fixed_in": "2.31.0"
        },
        {
            "max_vulnerable": "2.20.0",
            "cve": "CVE-2018-18074",
            "severity": "MEDIUM",
            "summary": "Cleartext credential leak when redirecting from HTTPS to HTTP.",
            "fixed_in": "2.20.0"
        }
    ],
    "flask": [
        {
            "max_vulnerable": "2.2.5",
            "cve": "CVE-2023-30861",
            "severity": "HIGH",
            "summary": "Flask session cookie disclosure when using cache-control headers improperly.",
            "fixed_in": "2.2.5"
        },
        {
            "max_vulnerable": "0.12.3",
            "cve": "CVE-2018-1000656",
            "severity": "HIGH",
            "summary": "Improper input validation causing denial of service via large JSON payloads.",
            "fixed_in": "0.12.3"
        }
    ],
    "django": [
        {
            "max_vulnerable": "4.2.11",
            "cve": "CVE-2024-27351",
            "severity": "HIGH",
            "summary": "Potential regular expression Denial of Service in django.utils.text.Truncator.",
            "fixed_in": "4.2.11"
        },
        {
            "max_vulnerable": "3.2.14",
            "cve": "CVE-2022-34265",
            "severity": "CRITICAL",
            "summary": "SQL Injection vulnerability in Trunc() and Extract() database functions.",
            "fixed_in": "3.2.14"
        }
    ],
    "urllib3": [
        {
            "max_vulnerable": "2.0.7",
            "cve": "CVE-2023-45803",
            "severity": "HIGH",
            "summary": "Request body not stripped when following HTTP 303 See Other redirects.",
            "fixed_in": "2.0.7"
        },
        {
            "max_vulnerable": "1.26.17",
            "cve": "CVE-2023-43804",
            "severity": "HIGH",
            "summary": "Cookie header leak across redirects to different subdomains or hosts.",
            "fixed_in": "1.26.17"
        }
    ],
    "pyyaml": [
        {
            "max_vulnerable": "5.4.0",
            "cve": "CVE-2020-14343",
            "severity": "CRITICAL",
            "summary": "Arbitrary code execution through untrusted YAML deserialization with yaml.load/FullLoader.",
            "fixed_in": "5.4"
        }
    ],
    "jinja2": [
        {
            "max_vulnerable": "3.1.3",
            "cve": "CVE-2024-22195",
            "severity": "MEDIUM",
            "summary": "Cross-site scripting (XSS) via xmlattr filter when keys contain spaces or special characters.",
            "fixed_in": "3.1.3"
        }
    ],
    "werkzeug": [
        {
            "max_vulnerable": "3.0.3",
            "cve": "CVE-2024-34069",
            "severity": "HIGH",
            "summary": "Denial of Service via multipart/form-data with high number of parts.",
            "fixed_in": "3.0.3"
        }
    ],
    "pillow": [
        {
            "max_vulnerable": "10.2.0",
            "cve": "CVE-2023-50447",
            "severity": "CRITICAL",
            "summary": "Arbitrary code execution via environment keys in ImageMath.eval.",
            "fixed_in": "10.2.0"
        }
    ],
    "cryptography": [
        {
            "max_vulnerable": "42.0.4",
            "cve": "CVE-2024-26130",
            "severity": "HIGH",
            "summary": "NULL pointer dereference in pkcs12.serialize_key_and_certificates.",
            "fixed_in": "42.0.4"
        }
    ],
    "sqlparse": [
        {
            "max_vulnerable": "0.4.4",
            "cve": "CVE-2024-4340",
            "severity": "HIGH",
            "summary": "Recursion limit bypass causing Denial of Service when parsing deeply nested SQL.",
            "fixed_in": "0.5.0"
        }
    ],
    "certifi": [
        {
            "max_vulnerable": "2023.7.22",
            "cve": "CVE-2023-37920",
            "severity": "MEDIUM",
            "summary": "Root certificates removal for untrusted e-Tugra certificate authority.",
            "fixed_in": "2023.7.22"
        }
    ]
}


def _parse_version_tuple(ver_str: str) -> tuple:
    """Extract numeric components for version comparison."""
    digits = [int(p) for p in re.findall(r"\d+", ver_str)]
    return tuple(digits) if digits else (0,)


def _is_version_vulnerable(current_version: str, max_vulnerable: str) -> bool:
    """Compare versions to determine vulnerability status."""
    try:
        curr = _parse_version_tuple(current_version)
        max_v = _parse_version_tuple(max_vulnerable)
        # Pad with zeros for equal length comparison
        max_len = max(len(curr), len(max_v))
        curr_pad = curr + (0,) * (max_len - len(curr))
        max_v_pad = max_v + (0,) * (max_len - len(max_v))
        return curr_pad <= max_v_pad
    except Exception:
        return False


def query_osv_database(package_name: str, version: str) -> list:
    """
    Query the official Google OSV (Open Source Vulnerabilities) API.
    Returns list of vulnerabilities or empty list if none / error.
    """
    if not version or version == "latest":
        return []

    url = "https://api.osv.dev/v1/query"
    payload = {
        "package": {
            "name": package_name.lower(),
            "ecosystem": "PyPI"
        },
        "version": version
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
            vulns = data.get("vulns", [])
            results = []
            for item in vulns:
                aliases = item.get("aliases", [])
                cve_id = next((a for a in aliases if a.startswith("CVE-")), item.get("id", "UNKNOWN"))
                
                # Extract fixed version if present
                fixed_in = "Unknown"
                for affected in item.get("affected", []):
                    for r in affected.get("ranges", []):
                        for event in r.get("events", []):
                            if "fixed" in event:
                                fixed_in = event["fixed"]
                                break

                # Determine severity
                severity = "HIGH"
                db_specific = item.get("database_specific", {})
                if db_specific.get("severity"):
                    severity = db_specific["severity"].upper()

                results.append({
                    "cve": cve_id,
                    "severity": severity,
                    "summary": item.get("summary") or item.get("details", "Vulnerability detected in package."),
                    "fixed_in": fixed_in
                })
            return results
    except Exception:
        # Fall back to local catalog on timeout or offline
        return []


def parse_requirements_content(content: str) -> list:
    """
    Parse a requirements.txt file or raw input.
    Extracts package name, version, and operator.
    """
    packages = []
    lines = content.splitlines()

    for raw_line in lines:
        line = raw_line.strip()
        # Skip empty lines and comment lines
        if not line or line.startswith("#"):
            continue

        # Strip inline comments
        if "#" in line:
            line = line.split("#")[0].strip()

        # Match package name and version specifiers (e.g., flask==2.0.1, requests>=2.20)
        match = re.match(r"^([a-zA-Z0-9_\-\.]+)(?:\[.*?\])?\s*([=><~^!]+)\s*([a-zA-Z0-9_\-\.]+)?", line)
        if match:
            pkg_name = match.group(1).strip()
            operator = match.group(2).strip()
            version = match.group(3).strip() if match.group(3) else "unspecified"
            packages.append({
                "raw": raw_line,
                "name": pkg_name,
                "operator": operator,
                "version": version
            })
        else:
            # Simple package name without version
            simple_match = re.match(r"^([a-zA-Z0-9_\-\.]+)", line)
            if simple_match:
                pkg_name = simple_match.group(1).strip()
                packages.append({
                    "raw": raw_line,
                    "name": pkg_name,
                    "operator": "latest",
                    "version": "latest"
                })

    return packages


def scan_dependencies(requirements_content: str) -> dict:
    """
    Scans a requirements.txt file or string for security vulnerabilities.
    Combines online OSV API checks with embedded known CVE database.
    """
    if not isinstance(requirements_content, str) or not requirements_content.strip():
        return {
            "status": "error",
            "message": "Empty or invalid requirements content provided."
        }

    parsed_packages = parse_requirements_content(requirements_content)
    if not parsed_packages:
        return {
            "status": "error",
            "message": "No valid Python packages found in input."
        }

    package_findings = []
    total_vulnerabilities = 0
    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    vulnerable_packages_count = 0

    for pkg in parsed_packages:
        name = pkg["name"].lower()
        version = pkg["version"]
        vulns = []

        # 1. Try OSV API first
        if version != "latest":
            osv_results = query_osv_database(name, version)
            vulns.extend(osv_results)

        # 2. Check embedded catalog for high-confidence CVEs
        if name in KNOWN_VULNERABILITY_CATALOG and version != "latest":
            for known in KNOWN_VULNERABILITY_CATALOG[name]:
                if _is_version_vulnerable(version, known["max_vulnerable"]):
                    # Avoid duplicate CVEs if OSV already found it
                    if not any(v.get("cve") == known["cve"] for v in vulns):
                        vulns.append({
                            "cve": known["cve"],
                            "severity": known["severity"],
                            "summary": known["summary"],
                            "fixed_in": known["fixed_in"]
                        })

        if vulns:
            vulnerable_packages_count += 1
            total_vulnerabilities += len(vulns)
            for v in vulns:
                sev = v.get("severity", "MEDIUM").upper()
                if sev in severity_counts:
                    severity_counts[sev] += 1
                else:
                    severity_counts["MEDIUM"] += 1

            # Determine best recommended upgrade version
            fix_versions = [v.get("fixed_in") for v in vulns if v.get("fixed_in") != "Unknown"]
            recommended_version = fix_versions[0] if fix_versions else "Latest secure release"

            package_findings.append({
                "package_name": pkg["name"],
                "installed_version": version,
                "status": "VULNERABLE",
                "vulnerabilities": vulns,
                "recommended_fix": f"pip install --upgrade {pkg['name']}>={recommended_version}"
            })
        else:
            package_findings.append({
                "package_name": pkg["name"],
                "installed_version": version,
                "status": "SECURE",
                "vulnerabilities": [],
                "recommended_fix": "No action required"
            })

    return {
        "status": "success",
        "total_packages": len(parsed_packages),
        "vulnerable_packages": vulnerable_packages_count,
        "secure_packages": len(parsed_packages) - vulnerable_packages_count,
        "total_vulnerabilities": total_vulnerabilities,
        "severity_breakdown": severity_counts,
        "packages": package_findings,
        "message": (
            f"Found {total_vulnerabilities} vulnerability(ies) across {vulnerable_packages_count} package(s)."
            if vulnerable_packages_count > 0
            else "All scanned dependencies are secure and free of known vulnerabilities."
        )
    }

