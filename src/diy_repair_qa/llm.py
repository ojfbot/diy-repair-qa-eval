"""LLM client factories. The generator is keyless (local Ollama via OpenAI-compatible endpoint);
the judge tier is wired in judge.py. Models are adapters at the edge — never named in the domain."""

from __future__ import annotations

import os

import instructor
from openai import OpenAI


def generator_provider() -> str:
    return os.environ.get("GENERATOR_PROVIDER", "local").lower()


def generator_model() -> str:
    return os.environ.get("GENERATOR_MODEL", "qwen2.5:14b")


def generator_client() -> instructor.Instructor:
    """Instructor-patched generator client.

    - 'local' (default): local Ollama via the OpenAI-compatible endpoint, JSON mode (Ollama models
      don't support tool-calling reliably; Instructor still validates + retries on malformed output).
    - 'anthropic': a cloud Claude generator (e.g. claude-sonnet-4-6) for the model-capability comparison.
      Held FIXED across that comparison's baseline/corrected, exactly like the local generator.
    """
    if generator_provider() == "anthropic":
        import anthropic

        return instructor.from_anthropic(anthropic.Anthropic())
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    return instructor.from_openai(
        OpenAI(base_url=base_url, api_key="ollama"),  # api_key is ignored by Ollama
        mode=instructor.Mode.JSON,
    )
