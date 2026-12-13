# CodeMind — AI-Powered Codebase Intelligence & Reasoning Engine

CodeMind is a Python-based codebase intelligence system designed to help developers understand, search, analyze, and reason about unfamiliar Python repositories.

It combines static code analysis, dependency intelligence, TF-IDF-based code search, Retrieval-Augmented Generation (RAG), and optional Generative AI.

## Problem Statement

Understanding an unfamiliar software repository can be time-consuming. Developers often need to manually locate functions, trace dependencies, identify potential bugs, and understand how different modules interact.

CodeMind aims to simplify this process through automated repository analysis and evidence-based code retrieval.

## Key Features

- Repository parsing using Python AST.
- Function, class, method, and import extraction.
- Dependency analysis and circular dependency detection.
- Intelligent code search using TF-IDF and cosine similarity.
- RAG-based code context retrieval.
- Evidence-based question answering.
- Static code quality and potential bug detection.
- Automatic test suggestions.
- Documentation suggestions.
- Optional Gemini-powered code explanations.
- Retrieval evaluation and performance benchmarking.
- Repository input validation.

## Technology Stack

- Python
- Abstract Syntax Trees (AST)
- TF-IDF
- Cosine Similarity
- Retrieval-Augmented Generation (RAG)
- Google Gemini API (optional)
- Pytest
- Python standard library

## Architecture

```mermaid
flowchart TD
    A[Python Repository] --> B[Input Validation]
    B --> C[Repository Parser]
    C --> D[Dependency Analyzer]
    C --> E[Code Search]
    E --> F[RAG Engine]
    F --> G[Offline Evidence Answer]
    F --> H[Optional Gemini AI]
    C --> I[Code Quality Analyzer]
    D --> J[Evaluation]
    E --> J
    I --> J
```

## Project Structure

```text
CodeMind/
│
├── core/
│   ├── repo_parser.py
│   ├── dependency_analyzer.py
│   ├── code_search.py
│   ├── rag_engine.py
│   ├── code_analyzer.py
│   ├── ai_engine.py
│   └── evaluation.py
│
├── tests/
├── data/
├── docs/
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd CodeMind
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run Tests

```bash
python -m pytest -v
```

The development test suite has successfully passed 122 tests in the author's environment.

## Optional Gemini Integration

CodeMind supports an optional Gemini-powered reasoning feature.

Create a `.env` file and add your own API key:

```env
GEMINI_API_KEY=your_api_key_here
```

Never upload your real API key to GitHub.

The core repository analysis and retrieval features are designed to work without an API key.

## Security Considerations

- Source code is analyzed statically rather than intentionally executed.
- Input validation checks selected path and size constraints.
- AI responses should be verified against source evidence.
- Input validation is not a complete security audit or sandbox.

## Limitations

- The current implementation primarily focuses on Python repositories.
- Static analysis detects selected patterns, not every possible bug.
- Retrieval quality depends on source code and query quality.
- Generative AI responses can contain mistakes.
- Live Gemini availability depends on external API access.

## Future Improvements

- Support additional programming languages.
- Improve semantic code retrieval.
- Expand the labelled evaluation dataset.
- Add more static analysis rules.
- Introduce continuous integration.
- Improve performance on large repositories.

## Project Status

Seven engineering modules completed.

122 automated tests passed in the development environment.

Final stage: documentation and portfolio preparation.

## Author

Developed as an Artificial Intelligence and Machine Learning engineering portfolio project.