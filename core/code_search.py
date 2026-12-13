import ast
import math
import re
from collections import Counter
from pathlib import Path


STOP_WORDS = {
    "self", "cls", "def", "class", "return", "import",
    "from", "as", "if", "else", "elif", "for", "while",
    "try", "except", "pass", "none", "true", "false",
    "and", "or", "not", "in", "is", "with", "lambda"
}


def _tokenize(text):
    """Convert code or a search query into searchable tokens."""

    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)

    words = re.findall(r"[A-Za-z][A-Za-z0-9_]*|\d+", text)

    tokens = []

    for word in words:
        parts = word.lower().split("_")

        for part in parts:
            if part and part not in STOP_WORDS:
                tokens.append(part)

    return tokens


def _extract_chunks(source, filename):
    """Extract searchable Python code sections without executing code."""

    lines = source.splitlines()
    chunks = []

    if not source.strip():
        return chunks

    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError:
        return [{
            "filename": filename,
            "name": "<file>",
            "kind": "file",
            "start_line": 1,
            "end_line": len(lines),
            "snippet": source
        }]

    definitions = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            definitions.append((node, "function"))

        elif isinstance(node, ast.ClassDef):
            definitions.append((node, "class"))

    definitions.sort(key=lambda item: item[0].lineno)

    for node, kind in definitions:
        start = node.lineno
        end = node.end_lineno or start

        snippet = "\n".join(lines[start - 1:end])

        chunks.append({
            "filename": filename,
            "name": node.name,
            "kind": kind,
            "start_line": start,
            "end_line": end,
            "snippet": snippet
        })

    # Also index top-level statements such as imports and constants.
    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef
            )
        ):
            continue

        start = node.lineno
        end = node.end_lineno or start

        chunks.append({
            "filename": filename,
            "name": "<module>",
            "kind": "module",
            "start_line": start,
            "end_line": end,
            "snippet": "\n".join(lines[start - 1:end])
        })

    if not chunks:
        chunks.append({
            "filename": filename,
            "name": "<file>",
            "kind": "file",
            "start_line": 1,
            "end_line": len(lines),
            "snippet": source
        })

    return chunks


def _cosine_similarity(vector_a, vector_b):
    """Calculate cosine similarity between two sparse vectors."""

    common = set(vector_a) & set(vector_b)

    dot_product = sum(
        vector_a[token] * vector_b[token]
        for token in common
    )

    magnitude_a = math.sqrt(
        sum(value * value for value in vector_a.values())
    )

    magnitude_b = math.sqrt(
        sum(value * value for value in vector_b.values())
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def search_code(files, query, top_k=5):
    """
    Search Python source files using TF-IDF and cosine similarity.

    Returns the most relevant code sections with file names,
    line numbers, similarity scores and source snippets.
    """

    if not isinstance(files, dict):
        return []

    if not isinstance(query, str) or not query.strip():
        return []

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):
        return []

    query_tokens = _tokenize(query)

    if not query_tokens:
        return []

    documents = []

    for filename, source in files.items():
        if not isinstance(filename, str):
            continue

        if not isinstance(source, str):
            continue

        if Path(filename).suffix.lower() != ".py":
            continue

        documents.extend(
            _extract_chunks(source, filename)
        )

    if not documents:
        return []

    document_tokens = [
        _tokenize(document["snippet"])
        for document in documents
    ]

    document_frequency = Counter()

    for tokens in document_tokens:
        document_frequency.update(set(tokens))

    total_documents = len(documents)

    def create_vector(tokens):
        counts = Counter(tokens)
        vector = {}

        for token, frequency in counts.items():
            if token not in document_frequency:
                continue

            inverse_document_frequency = (
                math.log(
                    (total_documents + 1)
                    / (document_frequency[token] + 1)
                ) + 1
            )

            vector[token] = (
                (1 + math.log(frequency))
                * inverse_document_frequency
            )

        return vector

    query_vector = create_vector(query_tokens)

    if not query_vector:
        return []

    results = []

    for document, tokens in zip(documents, document_tokens):
        document_vector = create_vector(tokens)

        score = _cosine_similarity(
            query_vector,
            document_vector
        )

        if score > 0:
            results.append({
                **document,
                "score": round(score, 4)
            })

    results.sort(
        key=lambda item: (
            -item["score"],
            item["filename"],
            item["start_line"],
            item["name"]
        )
    )

    return results[:top_k]