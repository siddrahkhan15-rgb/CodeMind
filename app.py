import io
import zipfile
from pathlib import PurePosixPath

import streamlit as st

from core.code_search import search_code
from core.code_analyzer import (
    analyze_repository,
    generate_test_suggestions,
    generate_documentation,
)
from core.rag_engine import retrieve_context
from core.offline_knowledge import (
    answer_offline_question,
    get_supported_topics,
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="CodeMind | Offline Code Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# STYLING
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background: #f4f7fc;
        color: #24344d;
    }

    [data-testid="stSidebar"] {
        background: #e8eff9;
        border-right: 1px solid #d6e2f1;
    }

    .stApp p, .stApp li, .stApp label {
        color: #334155;
    }

    h1, h2, h3, h4 {
        color: #174477 !important;
        font-weight: 700 !important;
    }

    .main-title {
        color: #1765b3;
        font-size: 39px;
        font-weight: 800;
        margin-bottom: 4px;
    }

    .subtitle {
        color: #526782;
        font-size: 16px;
        margin-bottom: 22px;
    }

    .feature-card {
        background: white;
        border: 1px solid #dce6f2;
        border-radius: 14px;
        padding: 18px;
        min-height: 140px;
        box-shadow: 0 3px 12px rgba(30,64,120,0.05);
    }

    .feature-card h3 {
        color: #1765b3 !important;
    }

    .feature-card p {
        color: #526782 !important;
        font-size: 14px;
    }

    [data-testid="stMetric"] {
        background: white;
        border: 1px solid #dce5f0;
        padding: 13px;
        border-radius: 12px;
    }

    [data-testid="stMetricValue"] {
        color: #1765b3 !important;
    }

    .stTextInput input,
    .stTextArea textarea {
        background: white !important;
        color: #172b4d !important;
        border: 1px solid #bdcde0 !important;
    }

    .stButton button,
    .stDownloadButton button {
        border-radius: 9px;
        font-weight: 600;
    }

    [data-testid="stExpander"] {
        background: white;
        border: 1px solid #dce5f0;
        border-radius: 10px;
    }

    .footer {
        text-align: center;
        color: #64748b;
        padding: 18px;
        font-size: 13px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# CONSTANTS
# ============================================================

MAX_ARCHIVE_SIZE = 25 * 1024 * 1024
MAX_TOTAL_SOURCE_SIZE = 25 * 1024 * 1024
MAX_FILES = 300
MAX_FILE_SIZE = 2 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".py", ".java", ".c", ".cpp", ".js", ".ts",
    ".html", ".css", ".json", ".md", ".txt", ".sql",
}


# ============================================================
# SESSION STATE
# ============================================================

DEFAULT_STATE = {
    "files": {},
    "repository_name": "",
    "selected_file": None,
    "search_result": None,
    "general_result": None,
    "repository_result": None,
    "bug_analysis_result": None,
    "test_suggestions": None,
    "generated_documentation": None,
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


def clear_results():
    """Clear results that depend on the loaded repository."""
    for key in (
        "search_result",
        "repository_result",
        "bug_analysis_result",
        "test_suggestions",
        "generated_documentation",
    ):
        st.session_state[key] = None


def has_repository():
    return bool(st.session_state.files)


# ============================================================
# SAFE ZIP READER
# ============================================================

def read_repository(uploaded_file):
    """Read approved text files without executing uploaded code."""

    if uploaded_file is None:
        raise ValueError("Please select a ZIP file.")

    archive_bytes = uploaded_file.getvalue()

    if len(archive_bytes) > MAX_ARCHIVE_SIZE:
        raise ValueError("ZIP archive exceeds the 25 MB limit.")

    files = {}
    total_size = 0

    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:

            entries = archive.infolist()

            if len(entries) > MAX_FILES:
                raise ValueError(
                    f"Archive contains more than {MAX_FILES} entries."
                )

            for info in entries:

                if info.is_dir():
                    continue

                raw_name = info.filename

                if "\\" in raw_name:
                    continue

                path = PurePosixPath(raw_name)

                if path.is_absolute() or ".." in path.parts:
                    continue

                if not path.parts:
                    continue

                if any(part.startswith(".") for part in path.parts):
                    continue

                if "__MACOSX" in path.parts:
                    continue

                unix_mode = info.external_attr >> 16

                if unix_mode and (unix_mode & 0o170000) == 0o120000:
                    continue

                if info.flag_bits & 0x1:
                    continue

                if info.file_size > MAX_FILE_SIZE:
                    continue

                if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                    continue

                total_size += info.file_size

                if total_size > MAX_TOTAL_SOURCE_SIZE:
                    raise ValueError(
                        "Total source file size exceeds 25 MB."
                    )

                try:
                    content = archive.read(info)
                    decoded = content.decode("utf-8")
                except (
                    UnicodeDecodeError,
                    RuntimeError,
                    zipfile.BadZipFile,
                ):
                    continue

                files[str(path)] = decoded

    except zipfile.BadZipFile:
        raise ValueError("The uploaded file is not a valid ZIP archive.")

    if not files:
        raise ValueError(
            "No supported text source files were found in the ZIP."
        )

    return files


# ============================================================
# DISPLAY HELPERS
# ============================================================

def show_sources(sources):

    if not sources:
        st.info("No supporting repository evidence was retrieved.")
        return

    for index, source in enumerate(sources, start=1):

        if not isinstance(source, dict):
            continue

        filename = source.get("filename", "Unknown file")
        name = source.get("name", "Code section")
        start = source.get("start_line", "?")
        end = source.get("end_line", start)

        heading = (
            f"{index}. {filename} — {name} "
            f"(Lines {start}-{end})"
        )

        with st.expander(heading):

            st.caption(
                f"Type: {source.get('kind', 'unknown')} | "
                f"Relevance: {source.get('score', 'N/A')}"
            )

            snippet = source.get("snippet", "")

            if snippet:
                st.code(snippet)
            else:
                st.info("No code snippet is available.")


def show_findings(findings):

    if not findings:
        st.success("No findings were reported.")
        return

    for finding in findings:

        if not isinstance(finding, dict):
            continue

        severity = str(
            finding.get("severity", "low")
        ).upper()

        rule = finding.get("rule", "unknown")
        line = finding.get("line", "?")
        message = finding.get("message", "")

        description = f"**{rule} — Line {line}**\n\n{message}"

        if severity == "HIGH":
            st.error("🔴 HIGH\n\n" + description)
        elif severity == "MEDIUM":
            st.warning("🟠 MEDIUM\n\n" + description)
        else:
            st.info("🟢 LOW\n\n" + description)


# ============================================================
# REPOSITORY QUESTION ANSWERING
# ============================================================

def ask_repository_question(files, question):
    """Retrieve repository evidence using the existing RAG engine."""

    retrieval = retrieve_context(
        files=files,
        question=question,
        top_k=6,
        min_score=0.05,
        max_context_chars=12000,
    )

    sources = retrieval.get("sources", [])
    context = retrieval.get("context", "")

    if not sources or not context:
        return {
            "status": "insufficient_evidence",
            "answer": (
                "I couldn't find enough relevant evidence in the "
                "uploaded repository to answer this question. "
                "Try a function name, class name, module name "
                "or more specific keywords."
            ),
            "sources": [],
            "context": "",
        }

    citations = "\n".join(
        f"- {source.get('citation', source.get('filename', 'Unknown'))}: "
        f"{source.get('name', 'Code section')}"
        for source in sources
    )

    answer = (
        "### Repository evidence found\n\n"
        f"CodeMind retrieved {len(sources)} relevant source section(s).\n\n"
        "### Relevant locations\n\n"
        f"{citations}\n\n"
        "### How to use this evidence\n\n"
        "Inspect the retrieved code snippets below to understand "
        "the implementation. The file names and line ranges show "
        "where the relevant code is located.\n\n"
        "**Limitation:** This mode uses offline retrieval and "
        "does not perform unrestricted language-model reasoning "
        "or execute the repository."
    )

    return {
        "status": "evidence_found",
        "answer": answer,
        "sources": sources,
        "context": context,
    }


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🧠 CodeMind")
    st.caption("Offline Codebase Intelligence")
    st.divider()

    st.subheader("Upload Repository")

    uploaded_file = st.file_uploader(
        "Choose a ZIP file",
        type=["zip"],
        help="Upload a ZIP containing supported source files.",
    )

    if st.button(
        "Load Repository",
        type="primary",
        use_container_width=True,
    ):

        if uploaded_file is None:
            st.error("Please upload a ZIP file.")

        else:
            try:
                with st.spinner("Loading repository..."):

                    new_files = read_repository(uploaded_file)

                    st.session_state.files = new_files
                    st.session_state.repository_name = uploaded_file.name
                    st.session_state.selected_file = next(iter(new_files))

                    clear_results()

                st.success("Repository loaded successfully.")

            except Exception as error:
                st.error(str(error))

    if has_repository():

        st.divider()
        st.subheader("Repository Status")

        st.metric(
            "Source files loaded",
            len(st.session_state.files),
        )

        st.caption(st.session_state.repository_name)

        if st.button(
            "Clear Repository",
            use_container_width=True,
        ):

            for key, value in DEFAULT_STATE.items():
                st.session_state[key] = value

            st.rerun()

    st.divider()

    st.subheader("Offline Knowledge")

    topics = get_supported_topics()

    st.caption(f"{len(topics)} built-in knowledge topics")

    with st.expander("View supported topics"):
        for topic in topics:
            st.write("•", topic)

    st.divider()

    st.caption("No internet or API key required.")
    st.caption("Uploaded code is analysed, never executed.")


# ============================================================
# MAIN HEADER
# ============================================================

st.markdown(
    '<div class="main-title">🧠 CodeMind</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="subtitle">'
    'Offline Codebase Intelligence & Question Answering Engine'
    '</div>',
    unsafe_allow_html=True,
)


# ============================================================
# FEATURE CARDS
# ============================================================

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        <div class="feature-card">
            <h3>📚 Offline Knowledge</h3>
            <p>Learn common programming, AI and technology concepts
            through simple explanations and examples.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <div class="feature-card">
            <h3>🔎 Repository Intelligence</h3>
            <p>Search uploaded source code and retrieve relevant
            functions, classes and code evidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col3:
    st.markdown(
        """
        <div class="feature-card">
            <h3>🛡️ Code Analysis</h3>
            <p>Inspect Python source files, identify potential
            quality issues and generate test suggestions.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# MAIN TABS
# ============================================================

tab_knowledge, tab_repository, tab_search, tab_bug, tab_explorer = (
    st.tabs(
        [
            "📚 Offline Assistant",
            "🧠 Repository Assistant",
            "🔎 Code Search",
            "🛡️ Bug Analysis",
            "📁 Explorer",
        ]
    )
)


# ============================================================
# TAB 1: GENERAL OFFLINE ASSISTANT
# ============================================================

with tab_knowledge:

    st.header("Offline Knowledge Assistant")

    st.write(
        "Ask basic questions about programming, computer science, "
        "AI and technology. Answers come from CodeMind's built-in "
        "knowledge base."
    )

    st.info(
        "This assistant works without internet, external APIs "
        "or a language model. It supports a defined collection "
        "of common topics."
    )

    with st.form("general_question_form"):

        general_question = st.text_area(
            "Ask a basic question",
            placeholder=(
                "Examples:\n"
                "What is Python?\n"
                "Explain OOP with an example.\n"
                "What is RAG?\n"
                "Explain time complexity."
            ),
            height=120,
        )

        general_submitted = st.form_submit_button(
            "Ask CodeMind",
            type="primary",
        )

    if general_submitted:

        if not general_question.strip():
            st.warning("Please enter a question.")

        else:

            result = answer_offline_question(
                general_question.strip()
            )

            st.session_state.general_result = {
                "question": general_question.strip(),
                "result": result,
            }

    general_result = st.session_state.general_result

    if general_result is not None:

        st.divider()
        st.subheader("Answer")

        result = general_result["result"]

        if result is None:

            st.warning(
                "I don't currently have a reliable built-in answer "
                "for this question. Try asking about one of the "
                "supported topics listed in the sidebar."
            )

        else:

            st.success(
                f"Topic identified: {result['topic']}"
            )

            st.markdown(result["answer"])

            st.caption(result["message"])

    st.divider()

    st.subheader("Try asking")

    example_questions = [
        "What is Python?",
        "Explain OOP.",
        "What is a stack?",
        "What is an API?",
        "What is RAG?",
        "Explain time complexity.",
    ]

    example_columns = st.columns(3)

    for index, example in enumerate(example_questions):

        with example_columns[index % 3]:

            if st.button(
                example,
                key=f"example_question_{index}",
                use_container_width=True,
            ):

                result = answer_offline_question(example)

                st.session_state.general_result = {
                    "question": example,
                    "result": result,
                }

                st.rerun()


# ============================================================
# TAB 2: REPOSITORY ASSISTANT
# ============================================================

with tab_repository:

    st.header("Repository Question Answering")

    if not has_repository():

        st.info(
            "Load a repository using the sidebar to ask questions "
            "about its source code."
        )

    else:

        st.write(
            "Ask questions about functions, classes, modules "
            "and implementation details in your uploaded project."
        )

        with st.form("repository_question_form"):

            repository_question = st.text_area(
                "Ask about your uploaded repository",
                placeholder=(
                    "Example: Explain how the repository parser works."
                ),
                height=110,
            )

            repository_submitted = st.form_submit_button(
                "Analyse Repository Question",
                type="primary",
            )

        if repository_submitted:

            if not repository_question.strip():

                st.warning("Please enter a question.")

            else:

                try:

                    with st.spinner(
                        "Searching the repository for evidence..."
                    ):

                        result = ask_repository_question(
                            st.session_state.files,
                            repository_question.strip(),
                        )

                        result["question"] = repository_question.strip()

                        st.session_state.repository_result = result

                except Exception as error:

                    st.session_state.repository_result = None

                    st.error(
                        "Repository question answering failed."
                    )

                    st.exception(error)

        result = st.session_state.repository_result

        if result is not None:

            st.divider()
            st.subheader("Answer")

            st.markdown(result["answer"])

            if result["status"] == "evidence_found":
                st.success("Relevant repository evidence retrieved.")
            else:
                st.warning("Insufficient repository evidence.")

            st.divider()
            st.subheader("Retrieved Source Evidence")

            show_sources(result["sources"])

            if result["context"]:

                with st.expander("View complete retrieval context"):
                    st.text(result["context"])


# ============================================================
# TAB 3: CODE SEARCH
# ============================================================

with tab_search:

    st.header("Intelligent Code Search")

    with st.form("code_search_form"):

        search_query = st.text_input(
            "What are you looking for?",
            placeholder="Example: authentication function",
        )

        search_limit = st.slider(
            "Maximum results",
            min_value=1,
            max_value=20,
            value=5,
        )

        search_submitted = st.form_submit_button(
            "Search Code",
            type="primary",
        )

    if search_submitted:

        if not search_query.strip():

            st.warning("Please enter a search query.")
            st.session_state.search_result = None

        else:

            try:

                with st.spinner("Searching source files..."):

                    results = search_code(
                        files=st.session_state.files,
                        query=search_query.strip(),
                        top_k=search_limit,
                    )

                    st.session_state.search_result = results

            except Exception as error:

                st.error("Code search failed.")
                st.exception(error)

    results = st.session_state.search_result

    if results is not None:

        if not results:

            st.warning("No matching code sections were found.")

        else:

            st.success(f"Found {len(results)} relevant code sections.")

            for index, result in enumerate(results, start=1):

                heading = (
                    f"{index}. {result.get('name', 'Code')} — "
                    f"{result.get('filename', 'Unknown file')}"
                )

                with st.expander(heading):

                    first, second = st.columns(2)

                    first.metric(
                        "Relevance score",
                        f"{result.get('score', 0):.4f}",
                    )

                    second.metric(
                        "Start line",
                        result.get("start_line", "?"),
                    )

                    st.caption(
                        f"Type: {result.get('kind', 'unknown')} | "
                        f"Lines: {result.get('start_line', '?')}-"
                        f"{result.get('end_line', '?')}"
                    )

                    st.code(result.get("snippet", ""))


# ============================================================
# TAB 4: BUG ANALYSIS
# ============================================================

with tab_bug:

    st.header("Code Quality & Bug Analysis")

    st.write(
        "Inspect Python files for potential code quality issues. "
        "This tool performs static analysis and does not execute code."
    )

    if st.button(
        "Run Bug Analysis",
        type="primary",
        key="run_bug_analysis",
    ):

        try:

            with st.spinner("Analysing Python files..."):

                analysis = analyze_repository(
                    st.session_state.files
                )

                st.session_state.bug_analysis_result = analysis
                st.session_state.test_suggestions = None
                st.session_state.generated_documentation = None

        except Exception as error:

            st.error("Bug analysis failed.")
            st.exception(error)

    analysis = st.session_state.bug_analysis_result

    if analysis is not None:

        st.divider()
        st.subheader("Analysis Overview")

        metric1, metric2, metric3, metric4 = st.columns(4)

        metric1.metric("Python files", analysis["total_files"])

        metric2.metric(
            "Successfully analysed",
            analysis["successful_files"],
        )

        metric3.metric(
            "Total findings",
            analysis["total_findings"],
        )

        metric4.metric(
            "High severity",
            analysis["severity_summary"]["high"],
        )

        severity = analysis["severity_summary"]

        st.subheader("Severity Summary")

        high, medium, low = st.columns(3)

        high.metric("🔴 High", severity["high"])
        medium.metric("🟠 Medium", severity["medium"])
        low.metric("🟢 Low", severity["low"])

        st.divider()
        st.subheader("File-by-File Analysis")

        if not analysis["files"]:

            st.warning("No Python files were found.")

        else:

            for filename, file_result in analysis["files"].items():

                findings = file_result.get("findings", [])

                with st.expander(
                    f"{filename} — {len(findings)} finding(s)"
                ):

                    st.write(
                        "Status:",
                        file_result.get("status", "unknown"),
                    )

                    if file_result.get("status") == "success":

                        metrics = file_result.get("metrics", {})

                        a, b, c = st.columns(3)

                        a.metric("Lines", metrics.get("lines", 0))
                        b.metric("Functions", metrics.get("functions", 0))
                        c.metric("Classes", metrics.get("classes", 0))

                        d, e, f = st.columns(3)

                        d.metric(
                            "Average function length",
                            metrics.get("average_function_length", 0),
                        )

                        e.metric(
                            "Long functions",
                            metrics.get("long_functions", 0),
                        )

                        f.metric(
                            "High complexity functions",
                            metrics.get("high_complexity_functions", 0),
                        )

                    errors = file_result.get("errors", [])

                    if errors:
                        st.error("Analysis errors")
                        st.write(errors)

                    st.markdown("#### Findings")
                    show_findings(findings)

        st.divider()
        st.subheader("Additional Developer Tools")

        python_files = [
            filename
            for filename in st.session_state.files
            if filename.lower().endswith(".py")
        ]

        if python_files:

            selected_analysis_file = st.selectbox(
                "Select a Python file",
                python_files,
                key="analysis_selected_file",
            )

            source_code = st.session_state.files[
                selected_analysis_file
            ]

            tool1, tool2 = st.columns(2)

            with tool1:

                if st.button(
                    "Generate Test Suggestions",
                    use_container_width=True,
                ):

                    try:

                        st.session_state.test_suggestions = (
                            generate_test_suggestions(
                                source_code,
                                selected_analysis_file,
                            )
                        )

                    except Exception as error:
                        st.error(str(error))

            with tool2:

                if st.button(
                    "Generate Documentation",
                    use_container_width=True,
                ):

                    try:

                        st.session_state.generated_documentation = (
                            generate_documentation(
                                source_code,
                                selected_analysis_file,
                            )
                        )

                    except Exception as error:
                        st.error(str(error))

            suggestions = st.session_state.test_suggestions

            if suggestions is not None:

                st.markdown("#### Suggested Unit Tests")

                if not suggestions:
                    st.info("No public functions were found.")

                for suggestion in suggestions:

                    with st.expander(
                        suggestion.get(
                            "suggested_test",
                            "Suggested test",
                        )
                    ):

                        st.write(
                            "Function:",
                            suggestion.get("function", ""),
                        )

                        st.write(
                            "Arguments:",
                            suggestion.get("arguments", ""),
                        )

                        st.write(
                            "Line:",
                            suggestion.get("line", ""),
                        )

                        for test in suggestion.get("tests", []):
                            st.write("•", test)

            documentation = st.session_state.generated_documentation

            if documentation is not None:

                st.markdown("#### Generated Documentation")

                if documentation:

                    st.markdown(documentation)

                    st.download_button(
                        "Download Documentation",
                        data=documentation,
                        file_name="generated_documentation.md",
                        mime="text/markdown",
                        key="download_documentation",
                    )

                else:

                    st.warning(
                        "Documentation could not be generated."
                    )

        else:

            st.info("No Python files are available for these tools.")


# ============================================================
# TAB 5: REPOSITORY EXPLORER
# ============================================================

with tab_explorer:

    st.header("Repository Explorer")

    filenames = list(st.session_state.files.keys())

    if filenames:

        current_file = st.session_state.selected_file

        default_index = (
            filenames.index(current_file)
            if current_file in filenames
            else 0
        )

        selected_file = st.selectbox(
            "Choose a source file",
            filenames,
            index=default_index,
            key="repository_file_selector",
        )

        st.session_state.selected_file = selected_file

        source_code = st.session_state.files[selected_file]

        first, second = st.columns(2)

        first.metric("File characters", len(source_code))

        second.metric(
            "Lines of code",
            len(source_code.splitlines()),
        )

        st.divider()
        st.subheader(selected_file)

        suffix = PurePosixPath(selected_file).suffix.lower()

        language_map = {
            ".py": "python",
            ".java": "java",
            ".c": "c",
            ".cpp": "cpp",
            ".js": "javascript",
            ".ts": "typescript",
            ".html": "html",
            ".css": "css",
            ".json": "json",
            ".sql": "sql",
            ".md": "markdown",
            ".txt": "text",
        }

        st.code(
            source_code,
            language=language_map.get(suffix, "text"),
            line_numbers=True,
        )

        st.download_button(
            "Download Selected File",
            data=source_code,
            file_name=PurePosixPath(selected_file).name,
            mime="text/plain",
            key="download_selected_file",
        )

    else:

        st.info("No repository is currently loaded.")


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div class="footer">
        <b>CodeMind</b><br>
        Offline Codebase Intelligence & Question Answering Engine
        <br><br>
        Python • AST • TF-IDF • RAG • Static Analysis
        <br><br>
        No external AI service required.
        <br>
        Repository code is analysed without execution.
    </div>
    """,
    unsafe_allow_html=True,
)