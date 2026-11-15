
import ast
from radon.complexity import cc_visit, cc_rank
from radon.metrics import mi_visit


def analyze_python_code(code):
    try:
        tree = ast.parse(code)

        total_lines = len(code.splitlines())

        functions = [
            node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        classes = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
        ]

        complexity_results = cc_visit(code)

        complexity = []

        for item in complexity_results:
            complexity.append({
                "name": item.name,
                "complexity": item.complexity,
                "rank": cc_rank(item.complexity)
            })

        maintainability = mi_visit(code, multi=True)

        return {
            "status": "success",
            "total_lines": total_lines,
            "total_functions": len(functions),
            "total_classes": len(classes),
            "cyclomatic_complexity": complexity,
            "maintainability_index": round(maintainability, 2)
        }

    except SyntaxError as error:
        return {
            "status": "error",
            "message": f"Invalid Python syntax: {error}"
        }
