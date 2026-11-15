import ast
from collections import defaultdict
from copy import deepcopy


class NormalizeCode(ast.NodeTransformer):
    """Normalize variable names and constants for structural comparison."""

    def visit_Name(self, node):
        node = self.generic_visit(node)
        node.id = "VARIABLE"
        return node

    def visit_arg(self, node):
        node.arg = "ARGUMENT"
        return node

    def visit_Constant(self, node):
        node.value = "CONSTANT"
        node.kind = None
        return node


def get_function_signature(function):
    """Generate a normalized signature from a function's body."""

    function_body = deepcopy(function.body)

    # Ignore the docstring when comparing functions.
    if (
        function_body
        and isinstance(function_body[0], ast.Expr)
        and isinstance(function_body[0].value, ast.Constant)
        and isinstance(function_body[0].value.value, str)
    ):
        function_body = function_body[1:]

    if len(function_body) < 2:
        return None

    normalized_body = NormalizeCode().visit(
        ast.Module(body=function_body, type_ignores=[])
    )

    return ast.dump(normalized_body, include_attributes=False)


def detect_duplicate_functions(code):
    """
    Detect structurally similar Python functions.

    Returns function names and their line numbers.
    """

    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return {
            "status": "error",
            "message": f"Syntax error: {error}"
        }

    function_groups = defaultdict(list)

    for node in ast.walk(tree):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

            signature = get_function_signature(node)

            if signature is None:
                continue

            function_groups[signature].append({
                "function_name": node.name,
                "start_line": node.lineno,
                "end_line": getattr(node, "end_lineno", node.lineno)
            })

    duplicate_groups = []

    for functions in function_groups.values():

        if len(functions) > 1:
            duplicate_groups.append({
                "functions": functions,
                "duplicate_count": len(functions)
            })

    total_duplicate_functions = sum(
        group["duplicate_count"] for group in duplicate_groups
    )

    return {
        "status": "success",
        "duplicate_groups": duplicate_groups,
        "total_duplicate_groups": len(duplicate_groups),
        "total_duplicate_functions": total_duplicate_functions,
        "message": (
            "Duplicate functions detected."
            if duplicate_groups
            else "No duplicate functions detected."
        )
    }