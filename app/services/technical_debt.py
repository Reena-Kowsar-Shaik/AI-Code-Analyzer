def calculate_technical_debt(quality_result, security_result):

    score = 100
    reasons = []

    # 1. Maintainability Index
    maintainability = quality_result.get("maintainability_index", 100)

    if maintainability < 20:
        score -= 30
        reasons.append("Very low maintainability")
    elif maintainability < 40:
        score -= 20
        reasons.append("Low maintainability")
    elif maintainability < 60:
        score -= 10
        reasons.append("Moderate maintainability")

    # 2. Cyclomatic Complexity
    complexity_list = quality_result.get("cyclomatic_complexity", [])

    for item in complexity_list:
        complexity = item.get("complexity", 1)

        if complexity > 15:
            score -= 10
            reasons.append(f"High complexity in {item.get('name')}")
        elif complexity > 10:
            score -= 5
            reasons.append(f"Moderate complexity in {item.get('name')}")

    # 3. Security Issues
    security_issues = security_result.get("security_issues", [])

    for issue in security_issues:
        severity = issue.get("severity", "").upper()

        if severity == "HIGH":
            score -= 10
        elif severity == "MEDIUM":
            score -= 5
        elif severity == "LOW":
            score -= 2

        reasons.append(
            f"{severity} security issue: {issue.get('issue')}"
        )

    # Keep score between 0 and 100
    score = max(0, min(100, score))

    # Quality rating
    if score >= 85:
        rating = "Excellent"
    elif score >= 70:
        rating = "Good"
    elif score >= 50:
        rating = "Moderate"
    else:
        rating = "Poor"

    return {
        "technical_debt_score": score,
        "quality_rating": rating,
        "issues_found": len(reasons),
        "recommendations": reasons
    }