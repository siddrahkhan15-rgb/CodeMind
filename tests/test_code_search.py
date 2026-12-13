from core.code_search import search_code


def test_finds_function_by_name():
    files = {
        "main.py": """
def calculate_total(price, tax):
    return price + tax
"""
    }

    results = search_code(files, "calculate total")

    assert len(results) > 0
    assert results[0]["name"] == "calculate_total"


def test_finds_code_by_description():
    files = {
        "users.py": """
def authenticate_user(username, password):
    return username == "admin"
""",
        "maths.py": """
def add_numbers(a, b):
    return a + b
"""
    }

    results = search_code(files, "authenticate user password")

    assert results[0]["name"] == "authenticate_user"


def test_returns_file_and_line_numbers():
    files = {
        "main.py": """
# Example
def greet():
    return "hello"
"""
    }

    results = search_code(files, "greet hello")

    assert results[0]["filename"] == "main.py"
    assert results[0]["start_line"] == 3
    assert results[0]["end_line"] == 4


def test_returns_similarity_score():
    files = {
        "main.py": "def login_user(): return True"
    }

    results = search_code(files, "login user")

    assert results[0]["score"] > 0
    assert results[0]["score"] <= 1


def test_respects_top_k():
    files = {
        "a.py": "def login_user(): pass",
        "b.py": "def login_admin(): pass",
        "c.py": "def login_student(): pass"
    }

    results = search_code(files, "login", top_k=2)

    assert len(results) <= 2


def test_ignores_non_python_files():
    files = {
        "notes.txt": "login user password",
        "main.py": "def login_user(): pass"
    }

    results = search_code(files, "login user")

    assert all(
        result["filename"].endswith(".py")
        for result in results
    )


def test_handles_empty_repository():
    assert search_code({}, "login") == []


def test_handles_empty_query():
    assert search_code(
        {"main.py": "def login(): pass"},
        ""
    ) == []


def test_handles_invalid_input():
    assert search_code(None, "login") == []


def test_handles_invalid_top_k():
    files = {"main.py": "def login(): pass"}

    assert search_code(files, "login", 0) == []
    assert search_code(files, "login", -1) == []
    assert search_code(files, "login", True) == []


def test_handles_invalid_python_syntax():
    files = {
        "broken.py": "def login(:"
    }

    results = search_code(files, "login")

    assert len(results) == 1
    assert results[0]["kind"] == "file"


def test_searches_class_methods():
    files = {
        "student.py": """
class Student:
    def calculate_marks(self):
        return 90
"""
    }

    results = search_code(files, "calculate marks")

    assert any(
        result["name"] == "calculate_marks"
        for result in results
    )


def test_returns_no_results_for_unrelated_query():
    files = {
        "main.py": "def calculate_total(a, b): return a + b"
    }

    results = search_code(files, "volcano spaceship")

    assert results == []