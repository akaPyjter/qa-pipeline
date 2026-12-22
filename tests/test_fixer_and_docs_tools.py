from step_2_test_cases_creation.docs_tools import build_docs_tools, read_md_file
from step_2_test_cases_creation.fix_schema import FixedTestCases


def test_fixed_test_cases_numbers_steps():
    fixed = FixedTestCases.model_validate(
        {
            "test_cases": [
                {
                    "test_type": "E2E",
                    "description": "d",
                    "steps": ["1) open", "go"],
                    "expected_results": ["ok"],
                }
            ],
            "changes": ["TC 1: fixed"],
        }
    )
    assert fixed.test_cases[0].steps == ["1. open", "2. go"]
    assert fixed.test_cases[0].expected_results == ["1. ok"]


def test_docs_tools_only_markdown(tmp_path):
    (tmp_path / "a.md").write_text("hello standards", encoding="utf-8")
    (tmp_path / "b.java").write_text("class B {}", encoding="utf-8")
    tools = {t.name: t for t in build_docs_tools(tmp_path)}

    assert set(tools) == {"list_md_files", "read_md_file", "search_md_files"}
    assert tools["list_md_files"].invoke({}) == "a.md"
    assert "hello" in tools["read_md_file"].invoke({"path": "a.md"})
    assert tools["read_md_file"].invoke({"path": "b.java"}).startswith("Error")
    assert "b.java" not in tools["search_md_files"].invoke({"pattern": "class"})


def test_read_md_file_refuses_outside_root(tmp_path):
    root = tmp_path / "docs"
    root.mkdir()
    (tmp_path / "secret.md").write_text("x", encoding="utf-8")
    assert read_md_file(root, "../secret.md").startswith("Error")
