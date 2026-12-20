"""Recognise the inputs of a test-case run from the layout of a single directory.

Convention (top level of the directory only):
  * a ``.md``/``.txt`` file with "standards" in its name -> test standards,
  * a sub-directory -> code of the application under test,
  * another ``.md``/``.txt`` file -> the story / requirements.
"""

from dataclasses import dataclass
from pathlib import Path

from step_2_test_cases_creation.code_tools import SKIP_DIRS

TEXT_SUFFIXES = {".md", ".txt"}
IGNORED_DIRS = SKIP_DIRS | {"output"}
STORY_HINTS = ("requirements", "story")
CODE_DIR_PREFIXES = ("code", "src")


class DiscoveryError(Exception):
    """The directory layout is missing something required or is ambiguous."""


@dataclass
class DiscoveredInputs:
    story_file: Path
    standards_file: Path | None
    code_dir: Path | None


def _pick(candidates: list[Path], preferred, what: str, flag: str) -> Path | None:
    if len(candidates) <= 1:
        return candidates[0] if candidates else None
    preferred_matches = [c for c in candidates if preferred(c.name.lower())]
    if len(preferred_matches) == 1:
        return preferred_matches[0]
    names = ", ".join(c.name for c in candidates)
    raise DiscoveryError(f"Ambiguous {what} ({names}). Use {flag} to choose one.")


def discover_inputs(input_dir: Path) -> DiscoveredInputs:
    entries = sorted(input_dir.iterdir(), key=lambda p: p.name.lower())
    files = [p for p in entries if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES]
    dirs = [p for p in entries if p.is_dir() and p.name not in IGNORED_DIRS]

    standards = [f for f in files if "standards" in f.name.lower()]
    standards_file = _pick(standards, lambda _: False, "standards files", "--standards")

    stories = [f for f in files if f not in standards]
    story_file = _pick(
        stories, lambda n: any(h in n for h in STORY_HINTS), "story files", "--story"
    )
    if story_file is None:
        raise DiscoveryError(f"No story file (.md/.txt) found in {input_dir}. Use --story.")

    code_dir = _pick(
        dirs, lambda n: n.startswith(CODE_DIR_PREFIXES), "code directories", "--code-dir"
    )
    return DiscoveredInputs(story_file, standards_file, code_dir)
