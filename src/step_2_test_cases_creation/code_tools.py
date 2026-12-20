"""Read-only helpers that let an agent explore an application's source code.

Every function works relative to a single root directory and refuses to leave it.
"""

import os
import re
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".idea",
    ".vscode",
    "dist",
    "build",
    "target",
    ".pytest_cache",
    ".ruff_cache",
}
MAX_FILE_CHARS = 20_000
MAX_LIST_ENTRIES = 300
MAX_SEARCH_HITS = 100


def resolve_in_dir(root: Path, relative: str) -> Path:
    """Resolve ``relative`` against ``root``; raise ValueError if it points outside ``root``."""
    root = root.resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"Path '{relative}' is outside the code directory.")
    return target


def _iter_files(base: Path):
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def _read_text(path: Path) -> str | None:
    """Return the file's text, or None if it looks binary."""
    data = path.read_bytes()
    if b"\0" in data[:1024]:
        return None
    return data.decode("utf-8", errors="replace")


def list_files(root: Path, subdir: str = ".") -> str:
    try:
        base = resolve_in_dir(root, subdir)
    except ValueError as exc:
        return f"Error: {exc}"
    if not base.is_dir():
        return f"Error: '{subdir}' is not a directory."

    root = root.resolve()
    lines = [p.relative_to(root).as_posix() for p in _iter_files(base)]
    if not lines:
        return "(no files)"
    if len(lines) > MAX_LIST_ENTRIES:
        extra = len(lines) - MAX_LIST_ENTRIES
        lines = lines[:MAX_LIST_ENTRIES] + [f"... {extra} more files (narrow down with subdir)"]
    return "\n".join(lines)


def read_file_limited(root: Path, path: str) -> str:
    try:
        target = resolve_in_dir(root, path)
    except ValueError as exc:
        return f"Error: {exc}"
    if not target.is_file():
        return f"Error: '{path}' is not a file."

    text = _read_text(target)
    if text is None:
        return f"Error: '{path}' looks like a binary file."
    if len(text) > MAX_FILE_CHARS:
        omitted = len(text) - MAX_FILE_CHARS
        return text[:MAX_FILE_CHARS] + f"\n... [truncated, {omitted} more characters]"
    return text


def search_files(root: Path, pattern: str) -> str:
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error:
        regex = re.compile(re.escape(pattern), re.IGNORECASE)

    root = root.resolve()
    hits: list[str] = []
    for path in _iter_files(root):
        text = _read_text(path)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if regex.search(line):
                hits.append(f"{path.relative_to(root).as_posix()}:{number}: {line.strip()[:200]}")
                if len(hits) >= MAX_SEARCH_HITS:
                    return "\n".join(hits) + f"\n... stopped after {MAX_SEARCH_HITS} matches"
    return "\n".join(hits) if hits else "No matches."
