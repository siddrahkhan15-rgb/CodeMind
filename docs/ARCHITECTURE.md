# CodeMind Architecture

## Overview

CodeMind follows a modular architecture in which repository parsing, dependency analysis, code retrieval, static analysis, and optional AI reasoning are handled separately.

## System Workflow

1. Repository source files are provided as input.
2. Input validation checks selected path and size constraints.
3. Repository Parser extracts structural information using Python AST.
4. Dependency Analyzer identifies module relationships and circular dependencies.
5. Code Search ranks relevant code chunks.
6. RAG Engine retrieves relevant evidence and constructs context.
7. The offline answer engine provides evidence-based results.
8. The optional Gemini layer generates natural-language explanations.
9. Code Analyzer identifies selected quality issues.
10. Evaluation measures retrieval quality and execution time.

## Module Responsibilities

### Module 1 — Repository Parser
Extracts functions, classes, methods, imports, and source locations using AST.

### Module 2 — Dependency Analyzer
Builds module relationships, resolves supported imports, and identifies circular dependencies.

### Module 3 — Intelligent Code Search
Uses tokenization, TF-IDF-style weighting, and cosine similarity to rank relevant code.

### Module 4 — RAG Engine
Retrieves relevant snippets and creates bounded context with source references.

### Module 5 — Code Quality Analyzer
Identifies selected static warning patterns and generates test and documentation suggestions.

### Module 6 — AI Engine
Provides optional Gemini-based reasoning using retrieved repository evidence.

### Module 7 — Evaluation and Quality
Measures retrieval precision, recall, hit rate, reciprocal rank, and execution time. Also validates repository inputs.

## Important Design Decisions

### Why AST?

AST allows Python source code to be inspected structurally without importing and executing the inspected files.

### Why TF-IDF and Cosine Similarity?

They provide a lightweight retrieval approach that can operate locally without requiring an external embedding service.

### Why RAG?

RAG separates evidence retrieval from answer generation. This makes it easier to inspect which source snippets support an answer.

### Why Optional Generative AI?

Core analysis should remain available even when internet access or an API key is unavailable.

## Limitations

- Current focus is Python source code.
- Static checks are rule-based and incomplete.
- Retrieval results depend on query quality.
- AI-generated explanations require verification.
- Input validation is not a complete security boundary.
