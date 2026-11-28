"""DeepSeek via its own API (OpenAI-compatible chat). Needs an API key: env:DEEPSEEK_API_KEY by default."""
from . import openai_compatible as _oc

KIND, LABEL, STREAMING = "api", "DeepSeek (API)", True
DEFAULTS = {"baseUrl": "https://api.deepseek.com", "model": "deepseek-chat", "key": "env:DEEPSEEK_API_KEY"}


def available(cfg):
    return _oc.available({**DEFAULTS, **cfg})


def ask(cfg, req):
    return _oc.ask({**DEFAULTS, **cfg}, req)
