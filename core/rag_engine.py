import math

from core.code_search import search_code


def _valid_min_score(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 1
    )


def _build_context(results, max_context_chars):
    """Build a context with citations within the character limit."""

    context_parts = []
    sources = []
    remaining = max_context_chars

    for result in results:
        citation = (
            f'{result["filename"]}:'
            f'{result["start_line"]}-{result["end_line"]}'
        )

        heading = (
            f'[{citation}] '
            f'{result["name"]} ({result["kind"]})\n'
        )

        separator = "\n\n" if context_parts else ""
        available = remaining - len(separator)

        if available <= 0:
            break

        block = heading + result["snippet"]
        included_block = block[:available]

        if not included_block.strip():
            break

        snippet_length = max(
            0,
            len(included_block) - len(heading)
        )

        actual_snippet = result["snippet"][:snippet_length]

        context_parts.append(separator + included_block)

        sources.append({
            "filename": result["filename"],
            "name": result["name"],
            "kind": result["kind"],
            "start_line": result["start_line"],
            "end_line": result["end_line"],
            "score": result["score"],
            "citation": citation,
            "snippet": actual_snippet,
            "truncated": len(actual_snippet) < len(result["snippet"])
        })

        remaining -= len(separator) + len(included_block)

    return "".join(context_parts), sources


def retrieve_context(
    files,
    question,
    top_k=5,
    min_score=0.05,
    max_context_chars=12000
):
    """Retrieve relevant code and prepare cited evidence."""

    empty_result = {
        "question": question if isinstance(question, str) else "",
        "status": "insufficient_evidence",
        "retrieved_count": 0,
        "sources": [],
        "context": ""
    }

    if not isinstance(files, dict):
        return empty_result

    if not isinstance(question, str) or not question.strip():
        return empty_result

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):
        return empty_result

    if not _valid_min_score(min_score):
        return empty_result

    if (
        not isinstance(max_context_chars, int)
        or isinstance(max_context_chars, bool)
        or max_context_chars <= 0
    ):
        return empty_result

    results = search_code(files, question, top_k=top_k)

    relevant_results = [
        result for result in results
        if result["score"] >= min_score
    ]

    if not relevant_results:
        return empty_result

    context, sources = _build_context(
        relevant_results,
        max_context_chars
    )

    if not sources:
        return empty_result

    return {
        "question": question,
        "status": "evidence_found",
        "retrieved_count": len(sources),
        "sources": sources,
        "context": context
    }


def answer_question(
    files,
    question,
    top_k=5,
    min_score=0.05,
    max_context_chars=12000
):
    """
    Create a deterministic evidence-based response.

    This version uses offline retrieval, not an external AI model.
    """

    retrieval = retrieve_context(
        files,
        question,
        top_k=top_k,
        min_score=min_score,
        max_context_chars=max_context_chars
    )

    if retrieval["status"] == "insufficient_evidence":
        answer = (
            "I couldn't find sufficient evidence in the repository "
            "to answer this question. Try using different keywords "
            "or checking whether the relevant Python files are included."
        )
    else:
        citations = "\n".join(
            f'- {source["citation"]}: '
            f'{source["name"]} ({source["kind"]})'
            for source in retrieval["sources"]
        )

        answer = (
            "I found relevant code evidence for your question.\n\n"
            "Relevant locations:\n"
            f"{citations}\n\n"
            "Review the retrieved source snippets below to verify "
            "how the code works. This response is based on code "
            "retrieval, not an AI-generated explanation."
        )

    return {
        "question": retrieval["question"],
        "status": retrieval["status"],
        "answer": answer,
        "retrieved_count": retrieval["retrieved_count"],
        "sources": retrieval["sources"],
        "context": retrieval["context"]
    }