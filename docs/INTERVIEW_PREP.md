# CodeMind — Technical Interview Preparation

## 1. Explain your project in 60 seconds

CodeMind is a Python-based codebase intelligence and reasoning engine.

It helps developers understand unfamiliar Python repositories by extracting code structures, analyzing dependencies, searching relevant code, retrieving evidence, and identifying selected code-quality issues.

It uses Python AST for parsing, TF-IDF-style retrieval and cosine similarity for code search, and RAG for evidence-based context construction.

It also supports optional Gemini-powered explanations.

The project includes seven engineering modules and has 122 passing automated tests in the development environment.

## 2. Why did you build CodeMind?

To make exploring unfamiliar repositories easier and demonstrate how static analysis, information retrieval, RAG, and Generative AI can work together.

## 3. What is AST?

AST stands for Abstract Syntax Tree.

It represents source code as a structured tree that allows programs to inspect functions, classes, imports, and other syntax elements.

## 4. Why use AST instead of executing source code?

Executing unknown source code can cause unwanted side effects.

AST allows structural inspection without importing and running the inspected code.

## 5. What is TF-IDF?

TF-IDF stands for Term Frequency–Inverse Document Frequency.

It gives importance to terms based on how frequently they appear in a document and how uncommon they are across the collection.

## 6. What is cosine similarity?

Cosine similarity measures how similar two vectors are by comparing the angle between them.

It helps rank code chunks according to their similarity to a search query.

## 7. What is RAG?

RAG stands for Retrieval-Augmented Generation.

It retrieves relevant information first and uses that information as context for generating an answer.

## 8. Why is RAG useful in CodeMind?

It helps ground explanations in actual repository source rather than relying only on the language model's general knowledge.

## 9. What is the difference between search and RAG?

Search finds and ranks relevant code.

RAG retrieves relevant code and prepares evidence-based context for answering a question.

## 10. Why is Gemini optional?

The core analysis features should work without internet access or an API key.

Gemini adds natural-language reasoning but is not required for the basic repository intelligence features.

## 11. How are circular dependencies identified?

The dependency analyzer models modules as a directed graph.

Strongly connected components help identify groups of modules that depend on each other through cycles.

## 12. What is precision@k?

It measures the proportion of the top-k retrieved results that are relevant.

## 13. What is recall@k?

It measures how many of all labelled relevant results appear in the top-k retrieved results.

## 14. What are the limitations?

The current project focuses on Python, uses selected static rules, and depends on query quality for retrieval.

AI answers can be inaccurate and should be checked against source evidence.

## 15. What would you improve next?

I would improve the evaluation dataset, add more language support, expand static analysis, improve retrieval, and introduce continuous integration.

## Important

Be prepared to explain and demonstrate every module yourself. Do not claim features or results that you have not personally verified.