"""OpenRouter (OpenAI-compatible chat, many models behind one key). env:OPENROUTER_API_KEY by default; pick the
model with "model" (for example "deepseek/deepseek-chat" or "google/gemini-2.5-flash")."""
from . import openai_compatible as _oc

KIND, LABEL, STREAMING = "api", "OpenRouter (API)", True
DEFAULTS = {"baseUrl": "https://openrouter.ai/api/v1", "model": "openrouter/auto", "key": "env:OPENROUTER_API_KEY"}


def available(cfg):
    return _oc.available({**DEFAULTS, **cfg})


def ask(cfg, req):
    return _oc.ask({**DEFAULTS, **cfg}, req)
