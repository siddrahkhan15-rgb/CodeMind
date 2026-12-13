import pytest

from core.evaluation import (
    benchmark_callable,
    evaluate_retrieval,
    evaluate_search_cases,
    validate_repository_inputs,
)


# -------------------------
# Retrieval evaluation tests
# -------------------------

def test_perfect_retrieval():
    result = evaluate_retrieval(
        ["a.py", "b.py"],
        ["a.py", "b.py"],
        k=2,
    )
    assert result["precision_at_k"] == 1.0
    assert result["recall_at_k"] == 1.0
    assert result["hit_rate"] == 1.0
    assert result["reciprocal_rank"] == 1.0


def test_no_relevant_results():
    result = evaluate_retrieval(["a.py"], ["b.py"], k=1)
    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["hit_rate"] == 0.0


def test_reciprocal_rank_uses_first_relevant_result():
    result = evaluate_retrieval(
        ["c.py"],
        ["a.py", "b.py", "c.py"],
        k=3,
    )
    assert result["reciprocal_rank"] == pytest.approx(1 / 3)


def test_precision_uses_k_as_denominator():
    result = evaluate_retrieval(["a.py"], ["a.py"], k=5)
    assert result["precision_at_k"] == pytest.approx(0.2)


def test_recall_with_partial_results():
    result = evaluate_retrieval(
        ["a.py", "b.py", "c.py"],
        ["a.py", "x.py"],
        k=2,
    )
    assert result["recall_at_k"] == pytest.approx(1 / 3)


def test_empty_expected_set():
    result = evaluate_retrieval([], ["a.py"], k=1)
    assert result["recall_at_k"] == 0.0
    assert result["hit_rate"] == 0.0


def test_duplicate_results_are_not_counted_twice():
    result = evaluate_retrieval(
        ["a.py", "b.py"],
        ["a.py", "a.py"],
        k=2,
    )
    assert result["relevant_found"] == 1


def test_dictionary_search_results_are_supported():
    result = evaluate_retrieval(
        ["a.py"],
        [{"filename": "a.py", "score": 0.9}],
        k=1,
    )
    assert result["hit_rate"] == 1.0


def test_invalid_k_is_rejected():
    with pytest.raises(ValueError):
        evaluate_retrieval(["a.py"], ["a.py"], k=0)


# -------------------------
# Search evaluation tests
# -------------------------

def test_search_cases_returns_aggregate_metrics():
    def fake_search(query):
        return ["auth.py"] if "login" in query else ["math.py"]

    cases = [
        {"query": "login feature", "relevant": ["auth.py"]},
        {"query": "math feature", "relevant": ["math.py"]},
    ]

    result = evaluate_search_cases(fake_search, cases, k=1)

    assert result["case_count"] == 2
    assert result["average_precision_at_k"] == 1.0
    assert result["average_recall_at_k"] == 1.0


def test_search_cases_empty_dataset():
    result = evaluate_search_cases(lambda query: [], [])
    assert result["case_count"] == 0
    assert result["cases"] == []


def test_search_case_requires_expected_fields():
    with pytest.raises(ValueError):
        evaluate_search_cases(lambda query: [], [{"query": "login"}])


def test_search_case_requires_string_query():
    with pytest.raises(ValueError):
        evaluate_search_cases(
            lambda query: [],
            [{"query": 123, "relevant": ["a.py"]}],
        )


# -------------------------
# Benchmark tests
# -------------------------

def test_benchmark_returns_timing_metrics():
    result = benchmark_callable(lambda: sum(range(10)), repeats=3, warmups=0)

    assert result["runs"] == 3
    assert result["average_seconds"] >= 0
    assert result["minimum_seconds"] >= 0
    assert result["maximum_seconds"] >= result["minimum_seconds"]
    assert len(result["durations_seconds"]) == 3


def test_benchmark_runs_warmups():
    calls = []

    def sample():
        calls.append(1)

    benchmark_callable(sample, repeats=2, warmups=3)
    assert len(calls) == 5


def test_benchmark_rejects_invalid_repeats():
    with pytest.raises(ValueError):
        benchmark_callable(lambda: None, repeats=0)


def test_benchmark_rejects_non_callable():
    with pytest.raises(TypeError):
        benchmark_callable("not a function")


# -------------------------
# Input validation tests
# -------------------------

def test_valid_repository_inputs_are_accepted():
    result = validate_repository_inputs({
        "main.py": "print('hello')",
        "core/helper.py": "def help_user(): pass",
    })

    assert result["safe"] is True
    assert len(result["accepted_files"]) == 2
    assert result["total_chars"] > 0


def test_parent_directory_traversal_is_rejected():
    result = validate_repository_inputs({
        "../secret.py": "print('unsafe')",
    })

    assert result["safe"] is False
    assert len(result["rejected_files"]) == 1


def test_absolute_path_is_rejected():
    result = validate_repository_inputs({
        "/private/secret.py": "secret = True",
    })
    assert result["safe"] is False


def test_windows_drive_path_is_rejected():
    result = validate_repository_inputs({
        "C:\\private\\secret.py": "secret = True",
    })
    assert result["safe"] is False


def test_oversized_file_is_rejected():
    result = validate_repository_inputs(
        {"large.py": "x" * 20},
        max_file_chars=10,
    )
    assert result["safe"] is False


def test_total_repository_size_is_limited():
    result = validate_repository_inputs(
        {"a.py": "12345", "b.py": "67890"},
        max_total_chars=7,
    )
    assert result["safe"] is False
    assert result["total_chars"] <= 7


def test_non_text_content_is_rejected():
    result = validate_repository_inputs({"main.py": 123})
    assert result["safe"] is False


def test_excessive_file_count_is_rejected():
    result = validate_repository_inputs(
        {"a.py": "a", "b.py": "b"},
        max_files=1,
    )
    assert result["safe"] is False
    assert result["accepted_files"] == {}


def test_invalid_size_limit_is_rejected():
    with pytest.raises(ValueError):
        validate_repository_inputs({"a.py": "a"}, max_files=0)


def test_non_mapping_input_is_rejected():
    with pytest.raises(TypeError):
        validate_repository_inputs(["main.py"])