
def generate_repository_summary(file_results):

    successful_results = [
        item for item in file_results
        if item.get("status") == "success"
    ]

    total_files = len(successful_results)
    total_lines = 0
    total_functions = 0
    total_security_issues = 0
    debt_scores = []

    for item in successful_results:

        quality = item.get("quality_analysis", {})
        security = item.get("security_analysis", {})
        debt = item.get("technical_debt", {})

        total_lines += quality.get("total_lines", 0)
        total_functions += quality.get("total_functions", 0)
        total_security_issues += security.get("total_issues", 0)

        score = debt.get("technical_debt_score")

        if isinstance(score, (int, float)):
            debt_scores.append(score)

    average_score = (
        round(sum(debt_scores) / len(debt_scores), 2)
        if debt_scores else 0
    )

    return {
        "total_files": total_files,
        "total_lines": total_lines,
        "total_functions": total_functions,
        "total_security_issues": total_security_issues,
        "average_technical_debt_score": average_score
    }
