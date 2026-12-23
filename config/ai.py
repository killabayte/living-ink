"""The models that can answer, each through a command its reader is signed in to.

Choose one with LIVING_INK_MODEL, for example: LIVING_INK_MODEL=sonnet ./start
"""

from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class Model:
    code: str
    name: str
    program: str
    account: str
    company: str


CLAUDE = {"program": "claude", "account": "Claude", "company": "Anthropic"}
CODEX = {"program": "codex", "account": "Codex", "company": "OpenAI"}
DEFAULT = "opus"
MODELS = {
    "opus": Model("claude-opus-5-6", "Opus 5.6", **CLAUDE),
    "sonnet": Model("claude-sonnet-5-6", "Sonnet 5.6", **CLAUDE),
    "astra": Model("gpt-6.3-astra", "Astra 6.3", **CODEX),
    "terra": Model("gpt-6.1-terra", "Terra 6.1", **CODEX),
    "luna": Model("gpt-6-luna", "Luna 6", **CODEX),
}


def chosen(request) -> dict:
    """The pages name the model and the company that gets the reader's texts."""
    return {"ai": settings.AI}
