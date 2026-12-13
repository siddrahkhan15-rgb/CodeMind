from core.code_analyzer import (
    analyze_python_code,
    analyze_repository,
    generate_test_suggestions,
    generate_documentation
)


def test_detects_functions():
    result = analyze_python_code("def greet(): pass")

    assert result["metrics"]["functions"] == 1
    assert result["functions"][0]["name"] == "greet"


def test_detects_classes():
    result = analyze_python_code("class Student: pass")

    assert result["metrics"]["classes"] == 1


def test_detects_eval_usage():
    result = analyze_python_code("def run(code): return eval(code)")

    assert any(
        item["rule"] == "dynamic_code_execution"
        for item in result["findings"]
    )


def test_detects_exec_usage():
    result = analyze_python_code("exec('print(1)')")

    assert any(
        item["rule"] == "dynamic_code_execution"
        for item in result["findings"]
    )


def test_detects_mutable_default():
    result = analyze_python_code(
        "def add_item(items=[]): return items"
    )

    assert any(
        item["rule"] == "mutable_default_argument"
        for item in result["findings"]
    )


def test_detects_bare_except():
    result = analyze_python_code(
        "try:\n    pass\nexcept:\n    pass"
    )

    assert any(
        item["rule"] == "bare_except"
        for item in result["findings"]
    )


def test_detects_broad_exception():
    result = analyze_python_code(
        "try:\n    pass\nexcept Exception:\n    pass"
    )

    assert any(
        item["rule"] == "broad_exception"
        for item in result["findings"]
    )


def test_detects_os_system():
    result = analyze_python_code(
        "import os\nos.system('echo hello')"
    )

    assert any(
        item["rule"] == "shell_execution"
        for item in result["findings"]
    )


def test_detects_possible_hardcoded_secret():
    result = analyze_python_code(
        'API_KEY = "example-value"'
    )

    assert any(
        item["rule"] == "possible_hardcoded_secret"
        for item in result["findings"]
    )


def test_does_not_flag_empty_secret():
    result = analyze_python_code('API_KEY = ""')

    assert not any(
        item["rule"] == "possible_hardcoded_secret"
        for item in result["findings"]
    )


def test_detects_missing_docstring():
    result = analyze_python_code("def calculate(): return 1")

    assert any(
        item["rule"] == "missing_docstring"
        for item in result["findings"]
    )


def test_detects_long_function():
    code = "def long_function():\n" + "\n".join(
        "    value = 1" for _ in range(55)
    )

    result = analyze_python_code(code)

    assert any(
        item["rule"] == "long_function"
        for item in result["findings"]
    )


def test_detects_high_complexity():
    code = "def complex_function(value):\n" + "\n".join(
        f"    if value == {number}:\n        value += 1"
        for number in range(11)
    )

    result = analyze_python_code(code)

    assert any(
        item["rule"] == "high_complexity"
        for item in result["findings"]
    )


def test_calculates_average_function_length():
    result = analyze_python_code(
        "def first():\n    return 1\n\n"
        "def second():\n    return 2"
    )

    assert result["metrics"]["functions"] == 2
    assert result["metrics"]["average_function_length"] > 0


def test_handles_invalid_syntax():
    result = analyze_python_code("def broken(:")

    assert result["status"] == "syntax_error"
    assert len(result["errors"]) == 1


def test_handles_invalid_input():
    result = analyze_python_code(None)

    assert result["status"] == "invalid_input"


def test_analyzes_repository():
    files = {
        "main.py": "def greet(): return 'hello'",
        "utils.py": "def calculate(): return 10",
        "notes.txt": "Not Python"
    }

    result = analyze_repository(files)

    assert result["total_files"] == 2
    assert result["successful_files"] == 2
    assert len(result["files"]) == 2


def test_repository_severity_summary():
    files = {
        "main.py": "def run(code): return eval(code)"
    }

    result = analyze_repository(files)

    assert result["severity_summary"]["high"] >= 1


def test_generates_test_suggestions():
    suggestions = generate_test_suggestions(
        "def calculate_total(price, tax): return price + tax"
    )

    assert suggestions[0]["function"] == "calculate_total"
    assert suggestions[0]["suggested_test"] == "test_calculate_total"
    assert len(suggestions[0]["tests"]) >= 3


def test_skips_private_functions_in_test_suggestions():
    suggestions = generate_test_suggestions(
        "def _internal(): pass\ndef public(): pass"
    )

    assert len(suggestions) == 1
    assert suggestions[0]["function"] == "public"


def test_handles_invalid_test_suggestion_input():
    assert generate_test_suggestions(None) == []
    assert generate_test_suggestions("def broken(:") == []


def test_generates_documentation():
    documentation = generate_documentation(
        '"""Example module."""\n'
        'def greet(name):\n'
        '    """Greet a user."""\n'
        '    return name',
        "greetings.py"
    )

    assert "# greetings.py" in documentation
    assert "## Functions" in documentation
    assert "greet" in documentation
    assert "Greet a user." in documentation


def test_documentation_includes_classes():
    documentation = generate_documentation(
        "class Student:\n"
        "    def study(self): pass",
        "student.py"
    )

    assert "## Classes" in documentation
    assert "Student" in documentation
    assert "study" in documentation


def test_handles_invalid_documentation_input():
    assert generate_documentation(None) == ""
    assert generate_documentation("def broken(:") == ""


def test_handles_empty_repository():
    result = analyze_repository({})

    assert result["total_files"] == 0
    assert result["total_findings"] == 0