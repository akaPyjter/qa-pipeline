import pytest

from step_2_test_cases_creation.code_tools import (
    MAX_FILE_CHARS,
    list_files,
    read_file_limited,
    resolve_in_dir,
    search_files,
)


@pytest.fixture
def code_dir(tmp_path):
    root = tmp_path / "app"
    (root / "api").mkdir(parents=True)
    (root / ".venv").mkdir()
    (root / "api" / "alerts.py").write_text(
        "def create_alert():\n    return 201\n", encoding="utf-8"
    )
    (root / ".venv" / "junk.py").write_text("create_alert", encoding="utf-8")
    (root / "logo.bin").write_bytes(b"\0\1\2create_alert")
    (tmp_path / "secret.txt").write_text("top secret", encoding="utf-8")
    return root


def test_resolve_blocks_parent_and_absolute(code_dir, tmp_path):
    with pytest.raises(ValueError):
        resolve_in_dir(code_dir, "../secret.txt")
    with pytest.raises(ValueError):
        resolve_in_dir(code_dir, str(tmp_path / "secret.txt"))


def test_list_skips_ignored_dirs(code_dir):
    assert "api/alerts.py" in list_files(code_dir)
    assert ".venv" not in list_files(code_dir)


def test_list_rejects_escape(code_dir):
    assert list_files(code_dir, "..").startswith("Error")


def test_read_file(code_dir):
    assert "create_alert" in read_file_limited(code_dir, "api/alerts.py")


def test_read_rejects_escape_and_binary(code_dir):
    assert read_file_limited(code_dir, "../secret.txt").startswith("Error")
    assert read_file_limited(code_dir, "logo.bin").startswith("Error")


def test_read_truncates(code_dir):
    (code_dir / "big.txt").write_text("x" * (MAX_FILE_CHARS + 10), encoding="utf-8")
    result = read_file_limited(code_dir, "big.txt")
    assert "truncated" in result
    assert len(result) < MAX_FILE_CHARS + 100


def test_search_finds_only_text_files_outside_skipped_dirs(code_dir):
    result = search_files(code_dir, "create_alert")
    assert "api/alerts.py:1:" in result
    assert ".venv" not in result
    assert "logo.bin" not in result


def test_search_invalid_regex_falls_back_to_literal(code_dir):
    assert "api/alerts.py:1:" in search_files(code_dir, "create_alert(")
