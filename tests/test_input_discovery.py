import pytest

from step_2_test_cases_creation.input_discovery import DiscoveryError, discover_inputs


def make(tmp_path, files=(), dirs=()):
    for name in files:
        (tmp_path / name).write_text("x", encoding="utf-8")
    for name in dirs:
        (tmp_path / name).mkdir()
    return tmp_path


def test_full_layout(tmp_path):
    make(tmp_path, ["add-requirements.md", "test-standards.md"], ["code_change"])
    found = discover_inputs(tmp_path)
    assert found.story_file.name == "add-requirements.md"
    assert found.standards_file.name == "test-standards.md"
    assert found.code_dir.name == "code_change"


def test_standards_and_code_are_optional(tmp_path):
    make(tmp_path, ["story.md"])
    found = discover_inputs(tmp_path)
    assert found.story_file.name == "story.md"
    assert found.standards_file is None
    assert found.code_dir is None


def test_ignored_dirs_are_not_code(tmp_path):
    make(tmp_path, ["story.md"], ["output", ".git"])
    assert discover_inputs(tmp_path).code_dir is None


def test_missing_story_fails(tmp_path):
    make(tmp_path, ["test-standards.md"])
    with pytest.raises(DiscoveryError):
        discover_inputs(tmp_path)


def test_several_stories_prefer_requirements_name(tmp_path):
    make(tmp_path, ["notes.md", "feature-requirements.md"])
    assert discover_inputs(tmp_path).story_file.name == "feature-requirements.md"


def test_ambiguous_stories_fail(tmp_path):
    make(tmp_path, ["a.md", "b.md"])
    with pytest.raises(DiscoveryError, match="--story"):
        discover_inputs(tmp_path)


def test_several_dirs_prefer_code_prefix(tmp_path):
    make(tmp_path, ["story.md"], ["docs", "code_change"])
    assert discover_inputs(tmp_path).code_dir.name == "code_change"


def test_ambiguous_code_dirs_fail(tmp_path):
    make(tmp_path, ["story.md"], ["docs", "assets"])
    with pytest.raises(DiscoveryError, match="--code-dir"):
        discover_inputs(tmp_path)
