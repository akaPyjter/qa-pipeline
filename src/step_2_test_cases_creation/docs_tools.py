"""Read-only helpers that let an agent explore *Markdown files only* under one root directory.

Reuses the path-safety helpers from code_tools; any non-.md file is invisible to the agent.
"""

import re
from pathlib import Path

from langchain_core.tools import tool

from step_2_test_cases_creation.code_tools import (
    MAX_FILE_CHARS,
    MAX_LIST_ENTRIES,
    MAX_SEARCH_HITS,
    _iter_files,
    _read_text,
    resolve_in_dir,
)

MD_SUFFIX = ".md"


def _md_files(base: Path):
    return (p for p in _iter_files(base) if p.suffix.lower() == MD_SUFFIX)


def list_md_files(root: Path, subdir: str = ".") -> str:
    try:
        base = resolve_in_dir(root, subdir)
    except ValueError as exc:
        return f"Error: {exc}"
    if not base.is_dir():
        return f"Error: '{subdir}' is not a directory."

    root = root.resolve()
    lines = [p.relative_to(root).as_posix() for p in _md_files(base)]
    if not lines:
        return "(no markdown files)"
    if len(lines) > MAX_LIST_ENTRIES:
        extra = len(lines) - MAX_LIST_ENTRIES
        lines = lines[:MAX_LIST_ENTRIES] + [f"... {extra} more files"]
    return "\n".join(lines)


def read_md_file(root: Path, path: str) -> str:
    try:
        target = resolve_in_dir(root, path)
    except ValueError as exc:
        return f"Error: {exc}"
    if target.suffix.lower() != MD_SUFFIX:
        return f"Error: only {MD_SUFFIX} files can be read."
    if not target.is_file():
        return f"Error: '{path}' is not a file."

    text = _read_text(target)
    if text is None:
        return f"Error: '{path}' looks like a binary file."
    if len(text) > MAX_FILE_CHARS:
        omitted = len(text) - MAX_FILE_CHARS
        return text[:MAX_FILE_CHARS] + f"\n... [truncated, {omitted} more characters]"
    return text


def search_md_files(root: Path, pattern: str) -> str:
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error:
        regex = re.compile(re.escape(pattern), re.IGNORECASE)

    root = root.resolve()
    hits: list[str] = []
    for path in _md_files(root):
        text = _read_text(path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if regex.search(line):
                hits.append(f"{path.relative_to(root).as_posix()}:{number}: {line.strip()[:200]}")
                if len(hits) >= MAX_SEARCH_HITS:
                    return "\n".join(hits) + f"\n... stopped after {MAX_SEARCH_HITS} matches"
    return "\n".join(hits) if hits else "No matches."


def build_docs_tools(docs_dir: Path) -> list:
    """Read-only tools limited to Markdown files under ``docs_dir``."""

    @tool("list_md_files")
    def list_md_files_tool(subdir: str = ".") -> str:
        """List Markdown documents (relative paths). Optionally pass a subdirectory."""
        return list_md_files(docs_dir, subdir)

    @tool("read_md_file")
    def read_md_file_tool(path: str) -> str:
        """Read a Markdown document. The path is relative to the docs root, as returned by
        list_md_files or search_md_files. Very long files are truncated."""
        return read_md_file(docs_dir, path)

    @tool("search_md_files")
    def search_md_files_tool(pattern: str) -> str:
        """Search Markdown documents (case-insensitive regex or plain text).
        Returns matching lines as 'path:line: text'."""
        return search_md_files(docs_dir, pattern)

    return [list_md_files_tool, read_md_file_tool, search_md_files_tool]
