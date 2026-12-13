from core.dependency_analyzer import analyze_dependencies


def test_detects_local_dependency():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "utils", "line": 1, "level": 0}
                ]
            },
            "utils.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["total_dependencies"] == 1
    assert result["dependencies"]["main.py"] == ["utils.py"]


def test_detects_external_import():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "os", "line": 1, "level": 0}
                ]
            }
        }
    }

    result = analyze_dependencies(repository)

    assert result["unresolved_imports"]["main.py"] == ["os"]


def test_handles_empty_repository():
    result = analyze_dependencies({"files": {}})

    assert result["total_dependencies"] == 0
    assert result["dependencies"] == {}


def test_handles_invalid_input():
    result = analyze_dependencies(None)

    assert result["total_dependencies"] == 0


def test_ignores_self_dependency():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "main", "line": 1, "level": 0}
                ]
            }
        }
    }

    result = analyze_dependencies(repository)

    assert result["total_dependencies"] == 0


def test_detects_nested_package_dependency():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "package.utils", "line": 1, "level": 0}
                ]
            },
            "package/utils.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["dependencies"]["main.py"] == [
        "package/utils.py"
    ]


def test_detects_from_import_dependency():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {
                        "module": "utils",
                        "names": ["helper"],
                        "line": 1,
                        "level": 0
                    }
                ]
            },
            "utils.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["dependencies"]["main.py"] == ["utils.py"]


def test_detects_relative_import():
    repository = {
        "files": {
            "package/main.py": {
                "imports": [
                    {
                        "module": "utils",
                        "names": ["helper"],
                        "line": 1,
                        "level": 1
                    }
                ]
            },
            "package/utils.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["dependencies"]["package/main.py"] == [
        "package/utils.py"
    ]


def test_detects_circular_dependencies():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "utils", "level": 0}
                ]
            },
            "utils.py": {
                "imports": [
                    {"module": "main", "level": 0}
                ]
            }
        }
    }

    result = analyze_dependencies(repository)

    assert result["circular_dependencies"] == [
        ["main.py", "utils.py"]
    ]


def test_detects_no_circular_dependencies():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {"module": "utils", "level": 0}
                ]
            },
            "utils.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["circular_dependencies"] == []


def test_detects_package_submodule_import():
    repository = {
        "files": {
            "main.py": {
                "imports": [
                    {
                        "module": "package",
                        "names": ["helper"],
                        "level": 0
                    }
                ]
            },
            "package/__init__.py": {"imports": []},
            "package/helper.py": {"imports": []}
        }
    }

    result = analyze_dependencies(repository)

    assert result["dependencies"]["main.py"] == [
        "package/__init__.py",
        "package/helper.py"
    ]