import core.ai_engine as ai_engine

from core.ai_engine import (
    answer_code_question,
    check_ai_availability,
    _question_steps
)


SAMPLE_FILES = {
    "auth.py": """
def authenticate_user(username, password):
    return username == "admin" and password == "secret"
""",
    "database.py": """
def connect_database():
    return "connected"
""",
    "payments.py": """
def calculate_total(price, tax):
    return price + tax
"""
}


def test_ai_availability_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = check_ai_availability()

    assert result["available"] is False
    assert result["mode"] == "offline"


def test_ai_availability_with_key():
    result = check_ai_availability("example-test-key")

    assert result["available"] is True
    assert result["mode"] == "gemini"


def test_question_steps_include_original_question():
    steps = _question_steps("Where is authentication handled?")

    assert steps[0] == "Where is authentication handled?"


def test_question_steps_split_multiple_parts():
    steps = _question_steps(
        "Where is authentication handled and where is the database connected?"
    )

    assert len(steps) >= 2


def test_question_steps_handle_empty_input():
    assert _question_steps("") == []
    assert _question_steps(None) == []


def test_question_steps_are_limited():
    steps = _question_steps(
        "First question? Second question? Third question? Fourth question?"
    )

    assert len(steps) <= 4


def test_answers_question_in_offline_mode(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user password"
    )

    assert result["status"] == "evidence_found"
    assert result["mode"] == "offline"
    assert len(result["sources"]) > 0


def test_offline_answer_contains_citations(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user"
    )

    assert "auth.py:" in result["answer"]


def test_retrieves_multiple_evidence_sources(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = answer_code_question(
        SAMPLE_FILES,
        "How does authenticate user password work and how does database connect work?"
    )

    filenames = {
        source["filename"]
        for source in result["sources"]
    }

    assert "auth.py" in filenames
    assert "database.py" in filenames


def test_does_not_call_ai_without_evidence(monkeypatch):
    monkeypatch.setattr(
        ai_engine,
        "_request_gemini",
        lambda *args: (_ for _ in ()).throw(
            AssertionError("AI should not be called")
        )
    )

    result = answer_code_question(
        SAMPLE_FILES,
        "volcano spaceship",
        api_key="example-test-key"
    )

    assert result["status"] == "insufficient_evidence"


def test_uses_mocked_gemini_response(monkeypatch):
    def fake_request(prompt, api_key, model):
        assert "REPOSITORY EVIDENCE" in prompt
        assert "auth.py" in prompt
        assert api_key == "example-test-key"
        return "Authentication is handled by authenticate_user."

    monkeypatch.setattr(
        ai_engine,
        "_request_gemini",
        fake_request
    )

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user",
        api_key="example-test-key"
    )

    assert result["mode"] == "gemini"
    assert "authenticate_user" in result["answer"]


def test_falls_back_when_gemini_fails(monkeypatch):
    monkeypatch.setattr(
        ai_engine,
        "_request_gemini",
        lambda *args: (_ for _ in ()).throw(
            RuntimeError("Simulated service failure")
        )
    )

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user",
        api_key="example-test-key"
    )

    assert result["status"] == "evidence_found"
    assert result["mode"] == "offline"
    assert "auth.py:" in result["answer"]


def test_does_not_expose_api_key(monkeypatch):
    test_key = "private-example-key"

    monkeypatch.setattr(
        ai_engine,
        "_request_gemini",
        lambda *args: "Authentication evidence found."
    )

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user",
        api_key=test_key
    )

    assert test_key not in str(result)


def test_handles_invalid_repository():
    result = answer_code_question(
        None,
        "authenticate user"
    )

    assert result["status"] == "insufficient_evidence"


def test_handles_empty_question():
    result = answer_code_question(
        SAMPLE_FILES,
        ""
    )

    assert result["status"] == "insufficient_evidence"


def test_rejects_invalid_top_k():
    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user",
        top_k=0
    )

    assert result["status"] == "insufficient_evidence"


def test_rejects_invalid_context_limit():
    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user",
        max_context_chars=0
    )

    assert result["status"] == "insufficient_evidence"


def test_respects_context_character_limit(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = answer_code_question(
        SAMPLE_FILES,
        "authenticate user database payment",
        max_context_chars=150
    )

    assert len(result["context"]) <= 150


def test_uses_configured_model(monkeypatch):
    monkeypatch.setenv("CODEMIND_MODEL", "test-model")

    assert ai_engine._get_model() == "test-model"


def test_uses_explicit_model():
    assert ai_engine._get_model("custom-model") == "custom-model"