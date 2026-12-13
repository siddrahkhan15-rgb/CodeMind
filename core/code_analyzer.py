import ast
from pathlib import Path


def _finding(rule, severity, message, line):
    return {
        "rule": rule,
        "severity": severity,
        "message": message,
        "line": line
    }


def _is_mutable_default(node):
    return isinstance(node, (ast.List, ast.Dict, ast.Set))


def _function_complexity(node):
    """Estimate cyclomatic complexity for a function."""

    complexity = 1

    branch_types = (
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.ExceptHandler,
        ast.IfExp,
        ast.comprehension
    )

    for child in ast.walk(node):
        if isinstance(child, branch_types):
            complexity += 1

        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)

    return complexity


def _get_function_arguments(node):
    args = []

    for arg in node.args.posonlyargs:
        args.append(arg.arg)

    for arg in node.args.args:
        args.append(arg.arg)

    if node.args.vararg:
        args.append("*" + node.args.vararg.arg)

    for arg in node.args.kwonlyargs:
        args.append(arg.arg)

    if node.args.kwarg:
        args.append("**" + node.args.kwarg.arg)

    return args


def _analyze_function(node):
    end_line = node.end_lineno or node.lineno
    length = end_line - node.lineno + 1

    return {
        "name": node.name,
        "line": node.lineno,
        "end_line": end_line,
        "length": length,
        "complexity": _function_complexity(node),
        "arguments": _get_function_arguments(node),
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "has_docstring": (
            ast.get_docstring(node) is not None
        )
    }


def _check_call(node, findings):
    if not isinstance(node.func, ast.Name):
        return

    name = node.func.id

    if name in {"eval", "exec"}:
        findings.append(
            _finding(
                "dynamic_code_execution",
                "high",
                f"Use of {name}() can execute dynamically supplied code.",
                node.lineno
            )
        )

    if name in {"os.system", "subprocess.run"}:
        pass

    for keyword in node.keywords:
        if (
            keyword.arg == "shell"
            and isinstance(keyword.value, ast.Constant)
            and keyword.value.value is True
        ):
            findings.append(
                _finding(
                    "shell_execution",
                    "high",
                    "Shell execution is enabled. Review command construction.",
                    node.lineno
                )
            )


def _check_attribute_call(node, findings):
    if not isinstance(node.func, ast.Attribute):
        return

    if (
        isinstance(node.func.value, ast.Name)
        and node.func.value.id == "os"
        and node.func.attr == "system"
    ):
        findings.append(
            _finding(
                "shell_execution",
                "high",
                "os.system() executes a command through the system shell.",
                node.lineno
            )
        )


def _check_hardcoded_secrets(node, findings):
    """Flag suspicious string assignments, not confirm actual secrets."""

    secret_words = (
        "password",
        "passwd",
        "secret",
        "api_key",
        "apikey",
        "access_token"
    )

    targets = []

    if isinstance(node, (ast.Assign, ast.AnnAssign)):
        if isinstance(node, ast.Assign):
            targets = node.targets
            value = node.value
        else:
            targets = [node.target]
            value = node.value

        if not isinstance(value, ast.Constant):
            return

        if not isinstance(value.value, str) or not value.value:
            return

        for target in targets:
            names = []

            if isinstance(target, ast.Name):
                names.append(target.id)

            elif isinstance(target, (ast.Tuple, ast.List)):
                names.extend(
                    item.id
                    for item in target.elts
                    if isinstance(item, ast.Name)
                )

            for name in names:
                normalized = name.lower()

                if any(word in normalized for word in secret_words):
                    findings.append(
                        _finding(
                            "possible_hardcoded_secret",
                            "medium",
                            (
                                f"{name} contains a string value. "
                                "Check that it is not a real credential."
                            ),
                            node.lineno
                        )
                    )


def analyze_python_code(source_code, filename="<unknown>"):
    """Statically inspect Python code without executing it."""

    result = {
        "filename": filename,
        "status": "success",
        "metrics": {
            "lines": 0,
            "functions": 0,
            "classes": 0,
            "average_function_length": 0,
            "long_functions": 0,
            "high_complexity_functions": 0
        },
        "functions": [],
        "findings": [],
        "errors": []
    }

    if not isinstance(source_code, str):
        result["status"] = "invalid_input"
        result["errors"].append("Source code must be a string.")
        return result

    result["metrics"]["lines"] = len(source_code.splitlines())

    try:
        tree = ast.parse(source_code, filename=filename)
    except SyntaxError as error:
        result["status"] = "syntax_error"
        result["errors"].append({
            "message": error.msg,
            "line": error.lineno
        })
        return result

    for node in ast.walk(tree):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = _analyze_function(node)
            result["functions"].append(function)

            if function["length"] > 50:
                result["findings"].append(
                    _finding(
                        "long_function",
                        "medium",
                        (
                            f"Function '{node.name}' has "
                            f"{function['length']} lines. "
                            "Consider splitting it into smaller functions."
                        ),
                        node.lineno
                    )
                )

            if function["complexity"] > 10:
                result["findings"].append(
                    _finding(
                        "high_complexity",
                        "medium",
                        (
                            f"Function '{node.name}' has an estimated "
                            f"complexity of {function['complexity']}."
                        ),
                        node.lineno
                    )
                )

            if not function["has_docstring"] and not node.name.startswith("_"):
                result["findings"].append(
                    _finding(
                        "missing_docstring",
                        "low",
                        f"Public function '{node.name}' has no docstring.",
                        node.lineno
                    )
                )

        elif isinstance(node, ast.ClassDef):
            if ast.get_docstring(node) is None:
                result["findings"].append(
                    _finding(
                        "missing_docstring",
                        "low",
                        f"Class '{node.name}' has no docstring.",
                        node.lineno
                    )
                )

        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                result["findings"].append(
                    _finding(
                        "bare_except",
                        "medium",
                        "Bare except catches every exception. Catch specific exceptions instead.",
                        node.lineno
                    )
                )

            elif (
                isinstance(node.type, ast.Name)
                and node.type.id in {"Exception", "BaseException"}
            ):
                result["findings"].append(
                    _finding(
                        "broad_exception",
                        "low",
                        "Broad exception handling may hide unexpected errors.",
                        node.lineno
                    )
                )

        elif isinstance(node, ast.Call):
            _check_call(node, result["findings"])
            _check_attribute_call(node, result["findings"])

        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            _check_hardcoded_secrets(node, result["findings"])

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = (
                list(node.args.defaults)
                + [
                    value
                    for value in node.args.kw_defaults
                    if value is not None
                ]
            )

            for default in defaults:
                if _is_mutable_default(default):
                    result["findings"].append(
                        _finding(
                            "mutable_default_argument",
                            "high",
                            (
                                f"Function '{node.name}' uses a mutable "
                                "default argument."
                            ),
                            node.lineno
                        )
                    )
                    break

    result["functions"].sort(key=lambda item: (item["line"], item["name"]))

    function_count = len(result["functions"])
    result["metrics"]["functions"] = function_count
    result["metrics"]["classes"] = sum(
        isinstance(node, ast.ClassDef)
        for node in ast.walk(tree)
    )

    if function_count:
        result["metrics"]["average_function_length"] = round(
            sum(item["length"] for item in result["functions"])
            / function_count,
            2
        )

    result["metrics"]["long_functions"] = sum(
        item["length"] > 50 for item in result["functions"]
    )

    result["metrics"]["high_complexity_functions"] = sum(
        item["complexity"] > 10 for item in result["functions"]
    )

    result["findings"].sort(
        key=lambda item: (
            item["line"] if item["line"] is not None else 0,
            item["rule"]
        )
    )

    return result


def analyze_repository(files):
    """Analyse every Python file in a repository."""

    output = {
        "total_files": 0,
        "successful_files": 0,
        "total_findings": 0,
        "severity_summary": {
            "high": 0,
            "medium": 0,
            "low": 0
        },
        "files": {}
    }

    if not isinstance(files, dict):
        return output

    for filename, source_code in files.items():
        if not isinstance(filename, str):
            continue

        if Path(filename).suffix.lower() != ".py":
            continue

        analysis = analyze_python_code(source_code, filename)

        output["files"][filename] = analysis
        output["total_files"] += 1

        if analysis["status"] == "success":
            output["successful_files"] += 1

        output["total_findings"] += len(analysis["findings"])

        for finding in analysis["findings"]:
            severity = finding["severity"]
            output["severity_summary"][severity] += 1

    return output


def generate_test_suggestions(source_code, filename="<unknown>"):
    """Suggest basic unit tests from public function definitions."""

    if not isinstance(source_code, str):
        return []

    try:
        tree = ast.parse(source_code, filename=filename)
    except SyntaxError:
        return []

    suggestions = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        if node.name.startswith("_"):
            continue

        arguments = _get_function_arguments(node)

        suggestions.append({
            "function": node.name,
            "suggested_test": f"test_{node.name}",
            "tests": [
                "Test normal input.",
                "Test boundary or edge-case input.",
                "Test invalid input where applicable.",
                "Test expected return value."
            ],
            "arguments": arguments,
            "filename": filename,
            "line": node.lineno
        })

    return sorted(
        suggestions,
        key=lambda item: (item["line"], item["function"])
    )


def generate_documentation(source_code, filename="module.py"):
    """Generate Markdown documentation from Python definitions."""

    if not isinstance(source_code, str):
        return ""

    try:
        tree = ast.parse(source_code, filename=filename)
    except SyntaxError:
        return ""

    module_doc = ast.get_docstring(tree)
    lines = [f"# {Path(filename).name}", ""]

    if module_doc:
        lines.extend([module_doc, ""])

    classes = [
        node for node in tree.body
        if isinstance(node, ast.ClassDef)
    ]

    functions = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    lines.extend(["## Classes", ""])

    if not classes:
        lines.extend(["No top-level classes found.", ""])

    for node in classes:
        lines.extend([
            f"### {node.name}",
            "",
            ast.get_docstring(node) or "No class description available.",
            ""
        ])

        for method in node.body:
            if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lines.append(
                    f"- `{method.name}({', '.join(_get_function_arguments(method))})`"
                )

        lines.append("")

    lines.extend(["## Functions", ""])

    if not functions:
        lines.extend(["No top-level functions found.", ""])

    for node in functions:
        prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
        arguments = ", ".join(_get_function_arguments(node))

        lines.extend([
            f"### `{prefix}{node.name}({arguments})`",
            "",
            ast.get_docstring(node) or "No function description available.",
            "",
            f"- **Defined at:** line {node.lineno}",
            ""
        ])

    return "\n".join(lines).rstrip() + "\n"