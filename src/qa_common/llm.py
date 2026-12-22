"""LLM provider selection, shared by all pipeline steps.

LLM_PROVIDER picks the provider; its models and settings are in the file .env-<provider>.
To add a provider: write a _make_<provider>() function, register it in PROVIDERS and create
its .env-<provider> file.
"""

import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from langchain.agents.structured_output import ProviderStrategy, ToolStrategy
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class LLMConfigError(Exception):
    """The provider configuration (LLM_PROVIDER, .env-<provider>) is missing or wrong."""


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise LLMConfigError(
            f"{name} is not set. Add it to .env-{os.environ.get('LLM_PROVIDER', '<provider>')}."
        )
    return value


def _make_ollama(model: str) -> ChatOllama:
    return ChatOllama(model=model, temperature=0.5, num_predict=-1, num_ctx=32768, reasoning=False)


def _make_anthropic(model: str) -> ChatAnthropic:
    # No temperature: current Claude models reject it. max_tokens is explicit because
    # langchain-anthropic falls back to 4096 for models it does not know yet.
    return ChatAnthropic(
        model=model,
        api_key=require_env("ANTHROPIC_API_KEY"),
        max_tokens=64000,
        effort=os.environ.get("ANTHROPIC_EFFORT") or "medium",
        streaming=True,
        model_kwargs={"cache_control": {"type": "ephemeral"}},  # agents resend their history
    )


PROVIDERS = {"ollama": _make_ollama, "anthropic": _make_anthropic}


def _check_provider(provider: str) -> str:
    if provider not in PROVIDERS:
        raise LLMConfigError(
            f"LLM_PROVIDER is {provider!r}; set it in .env to one of: {', '.join(PROVIDERS)}."
        )
    return provider


def load_env(root: Path = PROJECT_ROOT) -> str:
    """Load the settings of the provider chosen by LLM_PROVIDER; returns the provider name.

    Precedence: variables already set in the shell, then .env-<provider>, then .env.
    """
    chosen = os.environ.get("LLM_PROVIDER") or dotenv_values(root / ".env").get("LLM_PROVIDER")
    provider = _check_provider((chosen or "").strip().lower())
    provider_file = root / f".env-{provider}"
    if not provider_file.is_file():
        raise LLMConfigError(f"LLM_PROVIDER is {provider!r}, but {provider_file} does not exist.")
    os.environ["LLM_PROVIDER"] = provider
    load_dotenv(provider_file)
    load_dotenv(root / ".env")
    return provider


def make_llm(model: str) -> BaseChatModel:
    """The chat model ``model`` of the provider chosen by LLM_PROVIDER (see load_env)."""
    return PROVIDERS[_check_provider(os.environ.get("LLM_PROVIDER", ""))](model)


def make_response_format(
    llm: BaseChatModel, schema: type[BaseModel]
) -> ProviderStrategy | ToolStrategy:
    """How an agent running on ``llm`` should return its final answer as ``schema``.

    ToolStrategy forces a tool call (tool_choice "any"), which current Claude models reject,
    so Claude uses its native JSON-schema output instead.
    """
    if isinstance(llm, ChatAnthropic):
        return ProviderStrategy(schema)
    return ToolStrategy(schema)
