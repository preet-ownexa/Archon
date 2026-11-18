"""
Settings for the PromptSemVer experiments, read from the repo-root `.env`.

The pinned measurement context M = <model, params, D_eval, seed> from the paper
(Section 4.3) comes from here, so every run records exactly what it measured.

Credentials are read only from `.env`, never from variables already set in the
shell: an ANTHROPIC_BASE_URL or ANTHROPIC_AUTH_TOKEN set by another tool must not
redirect or re-authenticate the experiment's calls.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = REPO_ROOT / ".env"
DEFAULT_BASE_URL = "https://api.anthropic.com"

# USD per 1M tokens (input, output), standard first-party API rates.
MODEL_PRICES_PER_MTOK: Dict[str, tuple] = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
VALID_EFFORTS = ("low", "medium", "high")


class ConfigError(RuntimeError):
    """Raised when .env is missing or holds an invalid value."""


def parse_env_file(path: Path) -> Dict[str, str]:
    """Parse KEY=VALUE lines; ignores blanks and # comments, strips matching quotes."""
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].strip()
        values[key] = value
    return values


def _as_bool(raw: str, key: str) -> bool:
    lowered = raw.strip().lower()
    if lowered in ("1", "true", "yes", "on"):
        return True
    if lowered in ("0", "false", "no", "off"):
        return False
    raise ConfigError(f"{key} must be true or false, got {raw!r}")


def _as_number(raw: str, key: str, cast):
    try:
        return cast(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str
    effort: str
    suite_size: int
    seed: int
    use_batch: bool
    max_spend_usd: float

    @property
    def price_per_mtok(self) -> tuple:
        return MODEL_PRICES_PER_MTOK[self.model]

    def measurement_context(self) -> Dict[str, object]:
        """The pinned context M recorded alongside every verdict (no secrets)."""
        return {
            "model": self.model,
            "params": {"effort": self.effort},
            "suite_size": self.suite_size,
            "seed": self.seed,
        }


def load_settings(env_path: Path = ENV_PATH, require_key: bool = True) -> Settings:
    if not env_path.exists():
        raise ConfigError(
            f"{env_path} not found. Copy .env.example to .env and add ANTHROPIC_API_KEY."
        )
    env = parse_env_file(env_path)

    api_key = env.get("ANTHROPIC_API_KEY", "")
    if require_key and not api_key:
        raise ConfigError(f"ANTHROPIC_API_KEY is empty in {env_path}.")

    model = env.get("PROMPTSEMVER_MODEL", "claude-opus-5-5")
    if model not in MODEL_PRICES_PER_MTOK:
        raise ConfigError(
            f"PROMPTSEMVER_MODEL={model!r} is not one of {sorted(MODEL_PRICES_PER_MTOK)}"
        )
    effort = env.get("PROMPTSEMVER_EFFORT", "low")
    if effort not in VALID_EFFORTS:
        raise ConfigError(f"PROMPTSEMVER_EFFORT must be one of {VALID_EFFORTS}, got {effort!r}")

    suite_size = _as_number(env.get("PROMPTSEMVER_SUITE_SIZE", "3000"), "PROMPTSEMVER_SUITE_SIZE", int)
    if suite_size < 100:
        raise ConfigError("PROMPTSEMVER_SUITE_SIZE must be at least 100 (the n=100 canary tier).")
    max_spend = _as_number(env.get("PROMPTSEMVER_MAX_SPEND_USD", "10"), "PROMPTSEMVER_MAX_SPEND_USD", float)

    return Settings(
        api_key=api_key,
        base_url=env.get("ANTHROPIC_BASE_URL") or DEFAULT_BASE_URL,
        model=model,
        effort=effort,
        suite_size=suite_size,
        seed=_as_number(env.get("PROMPTSEMVER_SEED", "11"), "PROMPTSEMVER_SEED", int),
        use_batch=_as_bool(env.get("PROMPTSEMVER_USE_BATCH", "true"), "PROMPTSEMVER_USE_BATCH"),
        max_spend_usd=max_spend,
    )


def make_client(settings: Settings):
    """Anthropic client bound to the .env key and endpoint only."""
    import anthropic

    return anthropic.Anthropic(api_key=settings.api_key, base_url=settings.base_url)
