import os
from unittest import mock

import pytest
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langchain_ollama import ChatOllama

from qa_common.llm import LLMConfigError, load_env, make_llm, make_response_format
from step_2_test_cases_creation import step_2_main
from step_2_test_cases_creation.review_schema import TestCaseReview

VARIABLES = (
    "LLM_PROVIDER",
    "CREATOR_MODEL",
    "FIXER_MODEL",
    "REVIEWER_MODEL",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_EFFORT",
    "SHARED",
)


@pytest.fixture(autouse=True)
def clean_env():
    """Start without our variables and undo whatever load_env() sets."""
    with mock.patch.dict(os.environ):
        for name in VARIABLES:
            os.environ.pop(name, None)
        yield


@pytest.fixture
def root(tmp_path):
    (tmp_path / ".env").write_text("LLM_PROVIDER=ollama\nSHARED=env\nFIXER_MODEL=stale\n")
    (tmp_path / ".env-ollama").write_text("CREATOR_MODEL=qwen\nFIXER_MODEL=qwen\n")
    (tmp_path / ".env-anthropic").write_text("CREATOR_MODEL=claude\nANTHROPIC_API_KEY=k\n")
    return tmp_path


def test_env_file_selects_the_provider(root):
    assert load_env(root) == "ollama"
    assert os.environ["CREATOR_MODEL"] == "qwen"
    assert os.environ["SHARED"] == "env"
    assert "ANTHROPIC_API_KEY" not in os.environ


def test_provider_file_wins_over_env_file(root):
    load_env(root)
    assert os.environ["FIXER_MODEL"] == "qwen"


def test_shell_variables_win_over_both_files(root):
    os.environ.update(LLM_PROVIDER="Anthropic", CREATOR_MODEL="from-shell")
    assert load_env(root) == "anthropic"
    assert os.environ["LLM_PROVIDER"] == "anthropic"
    assert os.environ["CREATOR_MODEL"] == "from-shell"
    assert os.environ["ANTHROPIC_API_KEY"] == "k"


def test_unknown_or_missing_provider_is_reported(root):
    os.environ["LLM_PROVIDER"] = "openai"
    with pytest.raises(LLMConfigError, match="'openai'.*ollama, anthropic"):
        load_env(root)
    del os.environ["LLM_PROVIDER"]
    (root / ".env").write_text("SHARED=env\n")
    with pytest.raises(LLMConfigError, match="LLM_PROVIDER"):
        load_env(root)


def test_missing_provider_file_is_reported(root):
    (root / ".env-ollama").unlink()
    with pytest.raises(LLMConfigError, match=r"\.env-ollama does not exist"):
        load_env(root)


def test_ollama_model_keeps_its_settings():
    os.environ["LLM_PROVIDER"] = "ollama"
    llm = make_llm("qwen")
    assert isinstance(llm, ChatOllama)
    assert (llm.model, llm.temperature, llm.num_predict) == ("qwen", 0, -1)
    assert (llm.num_ctx, llm.reasoning) == (32768, True)


def test_anthropic_needs_an_api_key():
    os.environ.update(LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="")
    with pytest.raises(LLMConfigError, match=r"ANTHROPIC_API_KEY.*\.env-anthropic"):
        make_llm("claude-opus-5-6")


def test_missing_model_exits_with_a_message(monkeypatch):
    os.environ["LLM_PROVIDER"] = "ollama"
    monkeypatch.setattr(step_2_main, "load_env", lambda: "ollama")
    with pytest.raises(SystemExit, match="CREATOR_MODEL is not set"):
        step_2_main.make_llms()


class RequestCaptured(Exception):
    pass


def captured_request(llm, monkeypatch) -> dict:
    """The body of the first request an agent running on ``llm`` would send to Anthropic."""
    build_payload = ChatAnthropic._get_request_payload

    def capture(self, *args, **kwargs):
        raise RequestCaptured(build_payload(self, *args, **kwargs))

    monkeypatch.setattr(ChatAnthropic, "_get_request_payload", capture)

    @tool
    def list_md_files() -> str:
        """List files."""
        return ""

    agent = create_agent(
        llm, tools=[list_md_files], response_format=make_response_format(llm, TestCaseReview)
    )
    with pytest.raises(RequestCaptured) as captured:
        agent.invoke({"messages": [("user", "hi")]})
    return captured.value.args[0]


@pytest.mark.parametrize("model", ["claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-5-5"])
def test_anthropic_request_is_accepted_by_current_models(model, monkeypatch):
    os.environ.update(LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="k", ANTHROPIC_EFFORT="high")
    request = captured_request(make_llm(model), monkeypatch)
    assert request["model"] == model
    assert request["max_tokens"] == 64000
    assert request.get("temperature") is None
    assert request.get("tool_choice") is None  # forced tool use returns a 400
    assert [t["name"] for t in request["tools"]] == ["list_md_files"]
    assert request["output_config"]["effort"] == "high"
    assert request["output_config"]["format"]["type"] == "json_schema"


def test_response_format_per_provider():
    os.environ.update(LLM_PROVIDER="anthropic", ANTHROPIC_API_KEY="k")
    assert type(make_response_format(make_llm("m"), TestCaseReview)).__name__ == "ProviderStrategy"
    os.environ["LLM_PROVIDER"] = "ollama"
    assert type(make_response_format(make_llm("m"), TestCaseReview)).__name__ == "ToolStrategy"
