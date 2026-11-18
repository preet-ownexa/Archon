"""
Verify the .env setup with one tiny Claude call (well under $0.01).

Usage:
  .venv/Scripts/python.exe -m promptsemver_experimentation.check_api   (Windows)
  .venv/bin/python -m promptsemver_experimentation.check_api           (macOS/Linux)
"""
from __future__ import annotations

import sys

from .config import ConfigError, load_settings, make_client


def main() -> int:
    try:
        settings = load_settings()
    except ConfigError as exc:
        print(f"[setup] {exc}")
        return 1

    import anthropic

    in_price, out_price = settings.price_per_mtok
    print(f"[setup] endpoint: {settings.base_url}")
    print(f"[setup] model:    {settings.model} (${in_price:.2f} in / ${out_price:.2f} out per 1M tokens)")
    print(f"[setup] effort:   {settings.effort} | suite n={settings.suite_size} | batch={settings.use_batch}"
          f" | spend cap=${settings.max_spend_usd:.2f}")

    client = make_client(settings)
    try:
        # No server-side `fallbacks`: a silent switch to another model would break the
        # pinned measurement context, so a refusal must surface as a failure instead.
        response = client.messages.create(
            model=settings.model,
            max_tokens=1024,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": "Reply with exactly the word: OK"}],
        )
    except anthropic.AuthenticationError:
        print("[setup] FAILED: the API key in .env was rejected (401).")
        return 1
    except anthropic.PermissionDeniedError as exc:
        print(f"[setup] FAILED: key lacks permission for {settings.model}: {exc.message}")
        return 1
    except anthropic.NotFoundError:
        print(f"[setup] FAILED: model {settings.model!r} or endpoint not found.")
        return 1
    except anthropic.RateLimitError:
        print("[setup] FAILED: rate limited (429). Check the key's credit balance and limits.")
        return 1
    except anthropic.APIStatusError as exc:
        print(f"[setup] FAILED: API error {exc.status_code}: {exc.message}")
        return 1
    except anthropic.APIConnectionError:
        print(f"[setup] FAILED: could not reach {settings.base_url}.")
        return 1

    if response.stop_reason == "refusal":
        print("[setup] FAILED: the model refused the check prompt.")
        return 1
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    usage = response.usage
    cost = usage.input_tokens * in_price / 1e6 + usage.output_tokens * out_price / 1e6
    print(f"[setup] reply: {text!r} (stop_reason={response.stop_reason})")
    print(f"[setup] tokens: {usage.input_tokens} in / {usage.output_tokens} out -> ${cost:.6f}")
    print("[setup] OK: API key, endpoint and model are working.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
