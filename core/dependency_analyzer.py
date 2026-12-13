from pathlib import PurePosixPath


def _normalize_filename(filename):
    return str(filename).replace("\\", "/")


def _build_module_index(files):
    """Map Python module names to repository filenames."""

    index = {}

    for filename in files:
        if not isinstance(filename, str):
            continue

        path = PurePosixPath(_normalize_filename(filename))

        if path.suffix.lower() != ".py":
            continue

        parts = list(path.with_suffix("").parts)

        if parts[-1] == "__init__":
            parts.pop()

        if parts:
            index[".".join(parts)] = filename

    return index


def _resolve_import(imported, filename, module_index):
    """Resolve an import to one or more local Python files."""

    module = imported.get("module", "")
    level = imported.get("level", 0)
    names = imported.get("names", [])

    if not isinstance(module, str):
        return set()

    if not isinstance(level, int) or level < 0:
        return set()

    candidates = []

    if level > 0:
        parts = list(
            PurePosixPath(_normalize_filename(filename)).parts
        )

        if parts[-1] == "__init__.py":
            package_parts = parts[:-1]
        else:
            package_parts = parts[:-1]

        remove_count = level - 1

        if remove_count > len(package_parts):
            return set()

        if remove_count:
            package_parts = package_parts[:-remove_count]

        base = ".".join(package_parts)

        if module:
            base = f"{base}.{module}" if base else module

        if base:
            candidates.append(base)

        for name in names:
            if name != "*":
                candidates.append(
                    f"{base}.{name}" if base else name
                )

    else:
        if module:
            candidates.append(module)

        for name in names:
            if module and name != "*":
                candidates.append(f"{module}.{name}")

    resolved = set()

    for candidate in candidates:
        target = module_index.get(candidate)

        if target and target != filename:
            resolved.add(target)

    return resolved


def _find_circular_dependencies(graph):
    """Find circular dependency groups using Tarjan's algorithm."""

    index = 0
    stack = []
    on_stack = set()
    indexes = {}
    low_links = {}
    cycles = []

    def strong_connect(node):
        nonlocal index

        indexes[node] = index
        low_links[node] = index
        index += 1

        stack.append(node)
        on_stack.add(node)

        for neighbor in graph.get(node, []):

            if neighbor not in indexes:
                strong_connect(neighbor)
                low_links[node] = min(
                    low_links[node],
                    low_links[neighbor]
                )

            elif neighbor in on_stack:
                low_links[node] = min(
                    low_links[node],
                    indexes[neighbor]
                )

        if low_links[node] == indexes[node]:
            component = []

            while stack:
                member = stack.pop()
                on_stack.remove(member)
                component.append(member)

                if member == node:
                    break

            if len(component) > 1:
                cycles.append(sorted(component))

    for node in graph:
        if node not in indexes:
            strong_connect(node)

    return sorted(cycles)


def analyze_dependencies(repository_result):
    """
    Analyse local Python dependencies without executing source code.

    Reports dependencies, unresolved imports and circular dependency groups.
    """

    output = {
        "total_dependencies": 0,
        "dependencies": {},
        "unresolved_imports": {},
        "circular_dependencies": []
    }

    if not isinstance(repository_result, dict):
        return output

    files = repository_result.get("files", {})

    if not isinstance(files, dict):
        return output

    module_index = _build_module_index(files)

    graph = {}

    for filename, analysis in files.items():

        if not isinstance(filename, str):
            continue

        if not isinstance(analysis, dict):
            continue

        imports = analysis.get("imports", [])

        if not isinstance(imports, list):
            continue

        dependencies = set()
        unresolved = set()

        for imported in imports:

            if not isinstance(imported, dict):
                continue

            resolved = _resolve_import(
                imported,
                filename,
                module_index
            )

            dependencies.update(resolved)

            if not resolved:
                module = imported.get("module", "")
                level = imported.get("level", 0)

                if isinstance(module, str) and module:
                    unresolved.add(module)
                elif level > 0:
                    unresolved.add(
                        "." * level
                    )

        graph[filename] = sorted(dependencies)

        if unresolved:
            output["unresolved_imports"][filename] = sorted(
                unresolved
            )

    output["dependencies"] = graph

    output["total_dependencies"] = sum(
        len(dependencies)
        for dependencies in graph.values()
    )

    output["circular_dependencies"] = (
        _find_circular_dependencies(graph)
    )

    return output