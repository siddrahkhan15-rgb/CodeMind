from core.repo_parser import parse_python_file, parse_repository


def test_detects_function():
    code = """
def greet(name):
    return f"Hello {name}"
"""
    result = parse_python_file(code, "sample.py")

    assert result["functions"][0]["name"] == "greet"
    assert result["functions"][0]["arguments"][0]["name"] == "name"
    assert result["functions"][0]["arguments"][0]["kind"] == "positional"


def test_detects_class_and_method():
    code = """
class Student:
    def study(self):
        pass
"""
    result = parse_python_file(code)

    assert result["classes"][0]["name"] == "Student"
    assert "study" in result["classes"][0]["methods"]


def test_detects_imports():
    code = """
import os
from pathlib import Path
"""
    result = parse_python_file(code)

    assert len(result["imports"]) == 2


def test_detects_async_function():
    result = parse_python_file("async def fetch_data(): pass")

    assert result["functions"][0]["is_async"] is True


def test_handles_invalid_syntax():
    result = parse_python_file("def broken(:")

    assert result["errors"][0]["type"] == "SyntaxError"


def test_repository_summary():
    files = {
        "main.py": "def start(): pass",
        "student.py": "class Student: pass",
        "notes.txt": "Not Python"
    }

    result = parse_repository(files)

    assert result["total_files"] == 2
    assert result["total_functions"] == 1
    assert result["total_classes"] == 1


def test_empty_repository():
    result = parse_repository({})

    assert result["total_files"] == 0
    assert result["total_functions"] == 0
    assert result["total_classes"] == 0


def test_detects_nested_function():
    code = """
def outer():
    def inner():
        pass
"""
    result = parse_python_file(code)

    assert len(result["functions"]) == 2
    assert result["functions"][1]["name"] == "inner"
    assert result["functions"][1]["parent"] == "outer"


def test_detects_args_and_kwargs():
    result = parse_python_file(
        "def example(*args, **kwargs): pass"
    )

    arguments = result["functions"][0]["arguments"]

    assert arguments[0]["kind"] == "var_positional"
    assert arguments[1]["kind"] == "var_keyword"


def test_detects_positional_and_keyword_only_arguments():
    result = parse_python_file(
        "def example(a, /, b, *, c): pass"
    )

    arguments = result["functions"][0]["arguments"]

    assert arguments[0]["kind"] == "positional_only"
    assert arguments[1]["kind"] == "positional"
    assert arguments[2]["kind"] == "keyword_only"


def test_handles_invalid_input():
    result = parse_python_file(None)

    assert result["errors"][0]["type"] == "InvalidInput"


def test_preserves_relative_import_level():
    result = parse_python_file(
        "from .utils import helper"
    )

    assert result["imports"][0]["level"] == 1
    assert result["imports"][0]["module"] == "utils"