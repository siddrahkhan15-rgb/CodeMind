"""CodeMind evaluation, benchmarking, and input-safety utilities.

This module evaluates retrieval quality, measures callable performance,
and validates repository inputs. It never executes repository source code.
"""

from pathlib import PurePosixPath
from statistics import mean
from time import perf_counter
from typing import Any, Callable, Iterable, Mapping


def _get_result_name(item: Any) -> str:
    """Extract a comparable filename or identifier from a search result."""
    if isinstance(item, str):
        return item

    if isinstance(item, Mapping):
        for key in ("filename", "file", "path", "name"):
            value = item.get(key)
            if isinstance(value, str):
                return value

    return ""


def evaluate_retrieval(
    expected_relevant: Iterable[str],
    retrieved: Iterable[Any],
    k: int = 5,
) -> dict[str, Any]:
    """Calculate standard information-retrieval metrics at k."""
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError("k must be a positive integer")

    expected = {str(item) for item in expected_relevant}
    results = list(retrieved)[:k]
    names = [_get_result_name(item) for item in results]

    relevant_found = []
    seen = set()

    for name in names:
        if name and name in expected and name not in seen:
            relevant_found.append(name)
            seen.add(name)

    precision = len(relevant_found) / k
    recall = len(relevant_found) / len(expected) if expected else 0.0

    reciprocal_rank = 0.0
    for rank, name in enumerate(names, start=1):
        if name in expected:
            reciprocal_rank = 1.0 / rank
            break

    return {
        "k": k,
        "expected_count": len(expected),
        "retrieved_count": len(results),
        "relevant_found": len(relevant_found),
        "precision_at_k": precision,
        "recall_at_k": recall,
        "hit_rate": 1.0 if relevant_found else 0.0,
        "reciprocal_rank": reciprocal_rank,
    }


def evaluate_search_cases(
    search_function: Callable[[str], Iterable[Any]],
    cases: Iterable[Mapping[str, Any]],
    k: int = 5,
) -> dict[str, Any]:
    """Evaluate a search function against manually labelled test cases.

    Each case must contain:
      - query: the search question
      - relevant: an iterable of expected filenames or identifiers
    """
    case_results = []

    for index, case in enumerate(cases, start=1):
        if "query" not in case or "relevant" not in case:
            raise ValueError(
                f"Evaluation case {index} needs 'query' and 'relevant'"
            )

        query = case["query"]
        if not isinstance(query, str):
            raise ValueError(f"Evaluation case {index} query must be a string")

        retrieved = search_function(query)
        metrics = evaluate_retrieval(case["relevant"], retrieved, k)
        case_results.append(metrics)

    if not case_results:
        return {
            "case_count": 0,
            "average_precision_at_k": 0.0,
            "average_recall_at_k": 0.0,
            "average_hit_rate": 0.0,
            "average_reciprocal_rank": 0.0,
            "cases": [],
        }

    count = len(case_results)

    return {
        "case_count": count,
        "average_precision_at_k": mean(
            item["precision_at_k"] for item in case_results
        ),
        "average_recall_at_k": mean(
            item["recall_at_k"] for item in case_results
        ),
        "average_hit_rate": mean(
            item["hit_rate"] for item in case_results
        ),
        "average_reciprocal_rank": mean(
            item["reciprocal_rank"] for item in case_results
        ),
        "cases": case_results,
    }


def benchmark_callable(
    function: Callable[..., Any],
    *args: Any,
    repeats: int = 5,
    warmups: int = 1,
    **kwargs: Any,
) -> dict[str, Any]:
    """Measure execution time without changing the function's result."""
    if not callable(function):
        raise TypeError("function must be callable")

    if not isinstance(repeats, int) or isinstance(repeats, bool):
        raise ValueError("repeats must be an integer")
    if repeats < 1 or repeats > 10000:
        raise ValueError("repeats must be between 1 and 10000")

    if not isinstance(warmups, int) or isinstance(warmups, bool):
        raise ValueError("warmups must be an integer")
    if warmups < 0 or warmups > 1000:
        raise ValueError("warmups must be between 0 and 1000")

    for _ in range(warmups):
        function(*args, **kwargs)

    durations = []

    for _ in range(repeats):
        start = perf_counter()
        function(*args, **kwargs)
        durations.append(perf_counter() - start)

    return {
        "runs": repeats,
        "average_seconds": mean(durations),
        "minimum_seconds": min(durations),
        "maximum_seconds": max(durations),
        "durations_seconds": durations,
    }


def _validate_relative_path(filename: Any) -> str | None:
    """Return a rejection reason, or None if the path is safe."""
    if not isinstance(filename, str) or not filename:
        return "Invalid or empty filename"

    if "\x00" in filename:
        return "Filename contains a null byte"

    normalized = filename.replace("\\", "/")

    if normalized.startswith("/"):
        return "Absolute paths are not allowed"

    if len(normalized) >= 2 and normalized[1] == ":":
        return "Drive-qualified paths are not allowed"

    parts = PurePosixPath(normalized).parts

    if ".." in parts:
        return "Parent-directory traversal is not allowed"

    if not parts or normalized in (".", ""):
        return "Invalid filename"

    return None


def validate_repository_inputs(
    files: Mapping[str, str],
    max_files: int = 500,
    max_file_chars: int = 200_000,
    max_total_chars: int = 2_000_000,
) -> dict[str, Any]:
    """Validate in-memory repository files before further processing.

    This checks paths and size limits. It does not prove that source code
    is safe, and it never executes the supplied source.
    """
    limits = {
        "max_files": max_files,
        "max_file_chars": max_file_chars,
        "max_total_chars": max_total_chars,
    }

    for name, value in limits.items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")

    if not isinstance(files, Mapping):
        raise TypeError("files must be a mapping of filenames to text")

    accepted = {}
    rejected = []
    total_chars = 0

    if len(files) > max_files:
        return {
            "safe": False,
            "accepted_files": {},
            "rejected_files": [
                {
                    "filename": str(name),
                    "reason": f"Repository exceeds the {max_files}-file limit",
                }
                for name in files
            ],
            "total_chars": 0,
        }

    for filename, content in files.items():
        reason = _validate_relative_path(filename)

        if reason:
            rejected.append({"filename": str(filename), "reason": reason})
            continue

        if not isinstance(content, str):
            rejected.append({
                "filename": filename,
                "reason": "File content must be text",
            })
            continue

        if len(content) > max_file_chars:
            rejected.append({
                "filename": filename,
                "reason": f"File exceeds the {max_file_chars}-character limit",
            })
            continue

        if total_chars + len(content) > max_total_chars:
            rejected.append({
                "filename": filename,
                "reason": "Repository exceeds the total character limit",
            })
            continue

        accepted[filename] = content
        total_chars += len(content)

    return {
        "safe": not rejected,
        "accepted_files": accepted,
        "rejected_files": rejected,
        "total_chars": total_chars,
    }