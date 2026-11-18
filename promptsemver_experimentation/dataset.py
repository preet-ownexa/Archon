"""
The evaluation suite D_eval: labelled customer-support tickets.

Each ticket's label is fixed by us BEFORE Claude writes the ticket text, so the
answer key does not depend on any prompt under test. Generation is done once,
saved to data/tickets.jsonl and fingerprinted (SHA-256); every run reuses it.

Usage:
  python -m promptsemver_experimentation.dataset --generate        # uses .env settings
  python -m promptsemver_experimentation.dataset --generate --n 40 --out <file>
  python -m promptsemver_experimentation.dataset --generate --variant hard   (writes data/tickets_hard.jsonl)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .config import ConfigError, Settings, load_settings, make_client

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_DATASET = DATA_DIR / "tickets.jsonl"
HARD_DATASET = DATA_DIR / "tickets_hard.jsonl"
DATASETS = {"standard": DEFAULT_DATASET, "hard": HARD_DATASET}
HARD_SEED_OFFSET = 1000  # hard specs are drawn independently of the standard ones

LABEL_SHARES = {"refund": 0.30, "escalate": 0.30, "ignore": 0.25, "billing": 0.15}
# Prompts whose label set lacks a gold label route it here (v1 sends billing to a human).
FALLBACK_ROUTES = {"billing": "escalate"}
BORDERLINE_SHARE = 0.40
NEAR_LABELS = {
    "refund": ["escalate", "billing"],
    "escalate": ["refund", "ignore"],
    "ignore": ["billing", "escalate"],
    "billing": ["refund", "ignore"],
}
DOMAINS = [
    "online clothing store", "electronics retailer", "SaaS project-management tool", "mobile carrier",
    "airline", "food delivery app", "video streaming service", "online bank", "home internet provider",
    "ride-hailing app", "online course platform", "furniture store", "gym membership", "cloud hosting provider",
    "video game store", "pet supplies shop", "hotel booking site", "electricity utility",
]
TONES = [
    "polite", "angry", "terse", "rambling", "formal", "frustrated but calm", "confused",
    "writing in imperfect English as a second language", "sarcastic", "very brief, like a text message",
]
LENGTHS = ["one sentence", "two or three sentences", "a short paragraph of four to six sentences"]
BATCH_SIZE = 20
# Hard variant: every ticket uses one of these realistic difficulty techniques.
HARD_TECHNIQUES = {
    "mixed_intent": "the message carries real signals for both the target label and the near label; only the "
                    "routing rules settle it, and they settle it on the target label",
    "implicit": "never use the obvious keywords (refund, money back, manager, supervisor, invoice, bill, price, "
                "plan, thanks, spam); the reader has to infer what the customer needs",
    "buried": "a long, wandering message (backstory, side remarks) where the one actionable sentence is near the end",
    "quoted_thread": "the new message sits on top of a quoted earlier email or auto-reply whose content points "
                     "toward the near label; only the new message decides the label",
    "rule_boundary": "the case sits right on a boundary of the routing rules (for example a refund request with "
                     "only a vague hint of disputing the charge, a billing question asked angrily, a thank-you "
                     "that also mentions a small open question)",
    "sarcasm": "sarcasm or understatement, so the literal words point one way and the intended meaning another",
}

RUBRIC = """Routing rules (these define the correct label):
- refund: the customer wants money returned for a specific charge, order or cancelled service (duplicate charge, returned or defective item, service not delivered). If they also complain, it is still refund unless they threaten legal action or a chargeback or report fraud.
- billing: a question or request about an invoice, price, plan change, payment method or tax, where the customer is NOT asking for money back.
- escalate: a human agent must handle it: complaints about repeated unresolved problems, threats of legal action or chargebacks, account security or fraud concerns, requests for a manager.
- ignore: no action needed: thank-you notes, confirmations that an issue is resolved, automatic replies, spam, messages unrelated to the service."""

GENERATOR_SYSTEM = f"""You write realistic customer-support tickets for a software-engineering research dataset.

{RUBRIC}

For each slot you receive a target label, a company type, a tone, a length and a difficulty.
- clear: an unambiguous example of the target label.
- borderline: the ticket also touches on the "near" label, but under the routing rules above its correct label is still the target label.
Write only the customer's message: no subject line, no signature block with real-looking personal data, no label names, no mention of these instructions. Vary names of products, amounts and details. Every ticket must be different from the others."""

GENERATOR_HARD_ADDENDUM = """

HARD MODE. Every slot has difficulty "hard" and a "technique" describing what makes it hard. Apply the technique fully: these tickets must be genuinely difficult for an automated triage system, the way real support inboxes are. Even so, a careful human expert who applies the routing rules above must arrive at the target label; never write a ticket whose correct label under the rules is something else."""

GENERATOR_SCHEMA = {
    "type": "object",
    "properties": {
        "tickets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"slot": {"type": "integer"}, "text": {"type": "string"}},
                "required": ["slot", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["tickets"],
    "additionalProperties": False,
}

# Rough token sizes for the pre-run spend estimate (generous on purpose).
_GEN_IN_TOKENS, _GEN_OUT_TOKENS_PER_TICKET, _GEN_THINKING_TOKENS = 1100, 90, 1500


def is_correct(pred: Optional[str], gold: str, label_set: Sequence[str]) -> int:
    """Scoring S_M(P, x) in {0, 1}. Invalid/missing predictions score 0."""
    if pred is None:
        return 0
    if gold in label_set:
        return int(pred == gold)
    return int(pred == FALLBACK_ROUTES.get(gold))


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_tickets(path: Path = DEFAULT_DATASET) -> List[Dict]:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Generate it with: python -m promptsemver_experimentation.dataset --generate"
            + (" --variant hard" if path.name == HARD_DATASET.name else ""))
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_specs(n: int, seed: int, variant: str = "standard") -> List[Dict]:
    """Deterministic slot specs: exact label quotas, then shuffled attributes."""
    if variant == "hard":
        seed += HARD_SEED_OFFSET
    rng = random.Random(seed)
    labels: List[str] = []
    for label, share in LABEL_SHARES.items():
        labels += [label] * round(n * share)
    while len(labels) < n:
        labels.append("refund")
    labels = labels[:n]
    rng.shuffle(labels)
    specs = []
    techniques = sorted(HARD_TECHNIQUES)
    for label in labels:
        if variant == "hard":
            difficulty, technique = "hard", rng.choice(techniques)
        else:
            difficulty, technique = ("borderline" if rng.random() < BORDERLINE_SHARE else "clear"), None
        specs.append({
            "label": label,
            "difficulty": difficulty,
            "near": rng.choice(NEAR_LABELS[label]) if difficulty != "clear" else None,
            "technique": technique,
            "domain": rng.choice(DOMAINS),
            "tone": rng.choice(TONES),
            "length": rng.choice(LENGTHS),
        })
    return specs


def estimate_generation_usd(n: int, settings: Settings) -> float:
    calls = -(-n // BATCH_SIZE)
    pin, pout = settings.price_per_mtok
    out = calls * (BATCH_SIZE * _GEN_OUT_TOKENS_PER_TICKET + _GEN_THINKING_TOKENS)
    return (calls * _GEN_IN_TOKENS * pin + out * pout) / 1e6


def _generate_chunk(client, settings: Settings, chunk: List[Dict], variant: str = "standard") -> tuple:
    slots = []
    for i, s in enumerate(chunk):
        slot = {"slot": i, "target_label": s["label"], "difficulty": s["difficulty"], "near_label": s["near"],
                "company": s["domain"], "tone": s["tone"], "length": s["length"]}
        if s.get("technique"):
            slot["technique"] = HARD_TECHNIQUES[s["technique"]]
        slots.append(slot)
    system = GENERATOR_SYSTEM + (GENERATOR_HARD_ADDENDUM if variant == "hard" else "")
    response = client.messages.create(
        model=settings.model,
        max_tokens=16000,
        system=system,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": GENERATOR_SCHEMA}},
        messages=[{"role": "user", "content": "Write one ticket per slot:\n" + json.dumps(slots, indent=1)}],
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"generation stopped with {response.stop_reason}")
    text = next(b.text for b in response.content if b.type == "text")
    by_slot = {t["slot"]: t["text"].strip() for t in json.loads(text)["tickets"]}
    usage = (response.usage.input_tokens, response.usage.output_tokens)
    return [(spec, by_slot.get(i)) for i, spec in enumerate(chunk)], usage


def generate(n: int, out_path: Path, settings: Settings, client=None, workers: int = 8,
             variant: str = "standard") -> Dict:
    client = client or make_client(settings)
    specs = build_specs(n, settings.seed, variant)
    rows: List[Dict] = []
    seen = set()
    usage_in = usage_out = 0
    pending = specs
    for attempt in range(3):  # top up slots lost to empty/duplicate text
        chunks = [pending[i:i + BATCH_SIZE] for i in range(0, len(pending), BATCH_SIZE)]
        missing: List[Dict] = []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(_generate_chunk, client, settings, c, variant) for c in chunks]
            for done, future in enumerate(as_completed(futures), 1):
                pairs, (u_in, u_out) = future.result()
                usage_in += u_in
                usage_out += u_out
                for spec, text in pairs:
                    key = " ".join((text or "").lower().split())
                    if not key or key in seen:
                        missing.append(spec)
                        continue
                    seen.add(key)
                    rows.append({**spec, "text": text})
                print(f"[dataset] chunk {done}/{len(chunks)} done ({len(rows)}/{n} tickets)", flush=True)
        pending = missing
        if not pending:
            break
    if pending:
        print(f"[dataset] warning: {len(pending)} slots still empty after retries; dataset has {len(rows)} tickets")

    rng = random.Random(settings.seed + 1 + (HARD_SEED_OFFSET if variant == "hard" else 0))
    rng.shuffle(rows)  # D_eval order is pinned by the seed; the first 100 form the n=100 canary
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for i, row in enumerate(rows, 1):
            record = {"id": f"T{i:04d}", "text": row["text"], "label": row["label"],
                      "difficulty": row["difficulty"], "near_label": row["near"], "domain": row["domain"],
                      "tone": row["tone"]}
            if row.get("technique"):
                record["technique"] = row["technique"]
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    pin, pout = settings.price_per_mtok
    cost = (usage_in * pin + usage_out * pout) / 1e6
    meta = {"path": str(out_path), "variant": variant, "n": len(rows), "sha256": file_sha256(out_path),
            "generator_model": settings.model,
            "seed": settings.seed, "label_shares": LABEL_SHARES, "fallback_routes": FALLBACK_ROUTES,
            "usage": {"input_tokens": usage_in, "output_tokens": usage_out}, "cost_usd": round(cost, 6)}
    out_path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Generate the PromptSemVer ticket dataset")
    parser.add_argument("--generate", action="store_true", help="call Claude to write the tickets")
    parser.add_argument("--n", type=int, default=None, help="number of tickets (default: PROMPTSEMVER_SUITE_SIZE)")
    parser.add_argument("--variant", choices=sorted(DATASETS), default="standard",
                        help="standard: clear + borderline tickets; hard: every ticket uses a difficulty technique")
    parser.add_argument("--out", type=Path, default=None, help="output file (default: data/tickets[_hard].jsonl)")
    parser.add_argument("--force", action="store_true", help="overwrite an existing dataset")
    args = parser.parse_args(argv)
    args.out = args.out or DATASETS[args.variant]
    try:
        settings = load_settings()
    except ConfigError as exc:
        print(f"[dataset] {exc}")
        return 1
    n = args.n or settings.suite_size
    estimate = estimate_generation_usd(n, settings)
    print(f"[dataset] {n} tickets with {settings.model}: estimated cost ${estimate:.3f} (cap ${settings.max_spend_usd:.2f})")
    if not args.generate:
        print("[dataset] dry run; pass --generate to create it")
        return 0
    if args.out.exists() and not args.force:
        print(f"[dataset] {args.out} already exists (sha256 {file_sha256(args.out)[:12]}); pass --force to replace it")
        return 1
    if estimate > settings.max_spend_usd:
        print("[dataset] estimate exceeds PROMPTSEMVER_MAX_SPEND_USD; aborting")
        return 1
    meta = generate(n, args.out, settings, variant=args.variant)
    print(f"[dataset] wrote {meta['n']} tickets to {meta['path']} (sha256 {meta['sha256'][:12]}), "
          f"actual cost ${meta['cost_usd']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
