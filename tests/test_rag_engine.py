from core.rag_engine import retrieve_context, answer_question


SAMPLE_FILES = {
    "auth.py": """
def authenticate_user(username, password):
    if username == "admin" and password == "secret":
        return True
    return False
""",
    "payments.py": """
def calculate_total(price, tax):
    return price + tax
""",
    "database.py": """
def connect_database():
    return "database connection"
"""
}


def test_retrieves_relevant_code():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate user password"
    )

    assert result["status"] == "evidence_found"
    assert result["retrieved_count"] > 0
    assert result["sources"][0]["name"] == "authenticate_user"


def test_returns_source_citations():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate user"
    )

    source = result["sources"][0]

    assert source["filename"] == "auth.py"
    assert source["start_line"] > 0
    assert source["end_line"] >= source["start_line"]
    assert "auth.py:" in source["citation"]


def test_context_contains_retrieved_code():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate user password"
    )

    assert "authenticate_user" in result["context"]


def test_respects_top_k():
    result = retrieve_context(
        SAMPLE_FILES,
        "user database payment",
        top_k=1
    )

    assert result["retrieved_count"] <= 1


def test_handles_no_relevant_evidence():
    result = retrieve_context(
        SAMPLE_FILES,
        "volcano spaceship"
    )

    assert result["status"] == "insufficient_evidence"
    assert result["sources"] == []


def test_handles_empty_question():
    result = retrieve_context(SAMPLE_FILES, "")

    assert result["status"] == "insufficient_evidence"


def test_handles_invalid_repository():
    result = retrieve_context(None, "authenticate user")

    assert result["status"] == "insufficient_evidence"


def test_rejects_invalid_top_k():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate",
        top_k=0
    )

    assert result["status"] == "insufficient_evidence"


def test_rejects_invalid_min_score():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate",
        min_score=2
    )

    assert result["status"] == "insufficient_evidence"


def test_rejects_invalid_context_limit():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate",
        max_context_chars=0
    )

    assert result["status"] == "insufficient_evidence"


def test_respects_context_character_limit():
    result = retrieve_context(
        SAMPLE_FILES,
        "authenticate user database payment",
        max_context_chars=100
    )

    assert len(result["context"]) <= 100


def test_answer_includes_evidence_citations():
    result = answer_question(
        SAMPLE_FILES,
        "authenticate user password"
    )

    assert result["status"] == "evidence_found"
    assert "auth.py:" in result["answer"]


def test_answer_admits_insufficient_evidence():
    result = answer_question(
        SAMPLE_FILES,
        "volcano spaceship"
    )

    assert result["status"] == "insufficient_evidence"
    assert "couldn't find sufficient evidence" in result["answer"]


def test_answer_returns_sources_and_context():
    result = answer_question(
        SAMPLE_FILES,
        "calculate total price tax"
    )

    assert result["retrieved_count"] > 0
    assert len(result["sources"]) > 0
    assert "calculate_total" in result["context"]