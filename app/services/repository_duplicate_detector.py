
import ast


def detect_repository_duplicates(file_results):
    """
    Detect structurally identical Python functions
    across different repository files.
    """

    function_groups = {}

    for file_result in file_results:

        if file_result.get("status") != "success":
            continue

        code = file_result.get("source_code", "")

        if not code:
            continue

        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue

        for node in ast.walk(tree):

            if not isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                continue

            if len(node.body) < 2:
                continue

            function_body = ast.Module(
                body=node.body,
                type_ignores=[]
            )

            signature = ast.dump(
                function_body,
                include_attributes=False
            )

            function_info = {
                "file_name": file_result.get("file_name"),
                "function_name": node.name,
                "start_line": node.lineno,
                "end_line": node.end_lineno
            }

            function_groups.setdefault(
                signature, []
            ).append(function_info)

    duplicate_groups = []

    for functions in function_groups.values():

        if len(functions) > 1:
            duplicate_groups.append({
                "functions": functions,
                "duplicate_count": len(functions)
            })

    duplicate_functions_count = sum(
        len(group["functions"])
        for group in duplicate_groups
    )

    return {
        "status": "success",
        "total_duplicate_groups": len(duplicate_groups),
        "duplicate_functions_count": duplicate_functions_count,
        "duplicate_groups": duplicate_groups
    }
