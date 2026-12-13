import ast
from pathlib import Path


def parse_python_file(source_code, filename="<unknown>"):
    """Analyse Python source code without executing it."""

    result = {
        "filename": filename,
        "functions": [],
        "classes": [],
        "imports": [],
        "errors": []
    }

    if not isinstance(source_code, str):
        result["errors"].append({
            "type": "InvalidInput",
            "message": "Source code must be a string.",
            "line": None
        })
        return result

    try:
        tree = ast.parse(source_code, filename=filename)
    except SyntaxError as error:
        result["errors"].append({
            "type": "SyntaxError",
            "message": error.msg,
            "line": error.lineno
        })
        return result

    def get_arguments(args):
        arguments = []

        for arg in args.posonlyargs:
            arguments.append({
                "name": arg.arg,
                "kind": "positional_only"
            })

        for arg in args.args:
            arguments.append({
                "name": arg.arg,
                "kind": "positional"
            })

        if args.vararg:
            arguments.append({
                "name": args.vararg.arg,
                "kind": "var_positional"
            })

        for arg in args.kwonlyargs:
            arguments.append({
                "name": arg.arg,
                "kind": "keyword_only"
            })

        if args.kwarg:
            arguments.append({
                "name": args.kwarg.arg,
                "kind": "var_keyword"
            })

        return arguments

    def visit_scope(node, parent=None):
        for child in ast.iter_child_nodes(node):

            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                result["functions"].append({
                    "name": child.name,
                    "parent": parent,
                    "line": child.lineno,
                    "end_line": child.end_lineno,
                    "is_async": isinstance(child, ast.AsyncFunctionDef),
                    "arguments": get_arguments(child.args)
                })

                visit_scope(child, child.name)

            elif isinstance(child, ast.ClassDef):
                methods = [
                    item.name
                    for item in child.body
                    if isinstance(
                        item,
                        (ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                ]

                result["classes"].append({
                    "name": child.name,
                    "parent": parent,
                    "line": child.lineno,
                    "end_line": child.end_lineno,
                    "methods": methods
                })

                visit_scope(child, child.name)

            else:
                visit_scope(child, parent)

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):
            for alias in node.names:
                result["imports"].append({
                    "module": alias.name,
                    "line": node.lineno,
                    "level": 0,
                    "names": []
                })

        elif isinstance(node, ast.ImportFrom):
            result["imports"].append({
                "module": node.module or "",
                "line": node.lineno,
                "level": node.level,
                "names": [alias.name for alias in node.names]
            })

    visit_scope(tree)

    return result


def parse_repository(files):
    """Analyse multiple Python source files."""

    repository_result = {
        "total_files": 0,
        "total_functions": 0,
        "total_classes": 0,
        "total_imports": 0,
        "files": {}
    }

    if not isinstance(files, dict):
        return repository_result

    for filename, source_code in files.items():

        if not isinstance(filename, str):
            continue

        if Path(filename).suffix.lower() != ".py":
            continue

        if not isinstance(source_code, str):
            continue

        analysis = parse_python_file(source_code, filename)

        repository_result["files"][filename] = analysis
        repository_result["total_files"] += 1
        repository_result["total_functions"] += len(
            analysis["functions"]
        )
        repository_result["total_classes"] += len(
            analysis["classes"]
        )
        repository_result["total_imports"] += len(
            analysis["imports"]
        )

    return repository_result