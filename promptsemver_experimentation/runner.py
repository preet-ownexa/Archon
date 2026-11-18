"""
Runs prompts on the ticket suite with Claude and caches every prediction.

Cache layout (committed with the paper as raw evidence, and reused so a re-run
never pays twice):
  promptsemver_paper/experiment_outputs/predictions/<dataset>-<sha8>/<model>/<digest16>_<effort>_r<replicate>.jsonl

Two transports: the Message Batches API (50% cheaper, asynchronous) or parallel
synchronous calls. Decoding is constrained to the prompt's ABI label set via
structured outputs, so every successful prediction is a valid label.
"""
from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .config import REPO_ROOT, Settings, make_client
from .prompts_loader import PromptArtifact

PRED_DIR = REPO_ROOT / "promptsemver_paper" / "experiment_outputs" / "predictions"
MAX_TOKENS = 1024  # thinking counts toward max_tokens; a label needs ~10 tokens
BATCH_CHUNK = 50_000
# Generous per-call token guesses for the pre-run estimate.
_SCHEMA_OVERHEAD_TOKENS, _OUT_TOKENS = 250, 250


@dataclass(frozen=True)
class RunSpec:
    prompt: PromptArtifact
    replicate: int

    @property
    def tag(self) -> str:
        return f"{self.prompt.id}-r{self.replicate}"


class BudgetExceeded(RuntimeError):
    pass


class ClaudeRunner:
    def __init__(self, settings: Settings, dataset_tag: str, client=None, store_dir: Path = PRED_DIR,
                 workers: int = 8, poll_seconds: float = 20.0, log=print):
        """dataset_tag (e.g. 'tickets-f5699004') keeps caches of different suites apart: ticket ids repeat."""
        self.settings = settings
        self.client = client if client is not None else make_client(settings).with_options(max_retries=6)
        self.store_dir = store_dir / dataset_tag
        self.workers = workers
        self.poll_seconds = poll_seconds
        self.log = log
        self._lock = threading.Lock()
        self.usage = {"input_tokens": 0, "output_tokens": 0, "calls": 0, "cost_usd": 0.0}

    # ---------------------------------------------------------------- cache
    def store_path(self, run: RunSpec) -> Path:
        return (self.store_dir / self.settings.model /
                f"{run.prompt.digest[:16]}_{self.settings.effort}_r{run.replicate}.jsonl")

    def load(self, run: RunSpec) -> Dict[str, Dict]:
        path = self.store_path(run)
        if not path.exists():
            return {}
        records = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                records[rec["id"]] = rec
        return records

    def _append(self, run: RunSpec, record: Dict) -> None:
        path = self.store_path(run)
        with self._lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def missing(self, run: RunSpec, tickets: Sequence[Dict]) -> List[Dict]:
        done = self.load(run)
        return [t for t in tickets if t["id"] not in done]

    def predictions(self, run: RunSpec, tickets: Sequence[Dict]) -> List[Optional[str]]:
        done = self.load(run)
        return [done[t["id"]]["pred"] if t["id"] in done else None for t in tickets]

    def evidence_usage(self, runs: Sequence[RunSpec], tickets: Sequence[Dict]) -> Dict:
        """Total tokens and cost of every cached prediction behind these results (all past runs)."""
        pin, pout = self.settings.price_per_mtok
        ids = {t["id"] for t in tickets}
        total = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
        for run in runs:
            for rec in self.load(run).values():
                if rec["id"] not in ids:
                    continue
                factor = 0.5 if rec.get("batch") else 1.0
                total["calls"] += 1
                total["input_tokens"] += rec["input_tokens"]
                total["output_tokens"] += rec["output_tokens"]
                total["cost_usd"] += (rec["input_tokens"] * pin + rec["output_tokens"] * pout) / 1e6 * factor
        total["cost_usd"] = round(total["cost_usd"], 6)
        return total

    # ------------------------------------------------------------- requests
    def _params(self, prompt: PromptArtifact, ticket: Dict) -> Dict:
        # No `fallbacks`: a silent model switch would break the pinned context M.
        return {
            "model": self.settings.model,
            "max_tokens": MAX_TOKENS,
            "system": prompt.system,
            "output_config": {
                "effort": self.settings.effort,
                "format": {"type": "json_schema", "schema": prompt.output_schema()},
            },
            "messages": [{"role": "user", "content": prompt.render_user(ticket["text"])}],
        }

    def estimate_usd(self, runs: Sequence[RunSpec], tickets: Sequence[Dict]) -> float:
        pin, pout = self.settings.price_per_mtok
        total = 0.0
        for run in runs:
            todo = self.missing(run, tickets)
            sys_tokens = len(run.prompt.system) / 3.5 + _SCHEMA_OVERHEAD_TOKENS
            in_tokens = sum(sys_tokens + len(t["text"]) / 3.5 + 10 for t in todo)
            total += (in_tokens * pin + len(todo) * _OUT_TOKENS * pout) / 1e6
        return total * (0.5 if self.settings.use_batch else 1.0)

    def _record(self, ticket_id: str, message, batch: bool) -> Dict:
        pred = None
        if message.stop_reason == "end_turn":
            text = next((b.text for b in message.content if b.type == "text"), "")
            try:
                pred = json.loads(text).get("label")
            except (json.JSONDecodeError, AttributeError):
                pred = None
        u_in, u_out = message.usage.input_tokens, message.usage.output_tokens
        pin, pout = self.settings.price_per_mtok
        cost = (u_in * pin + u_out * pout) / 1e6 * (0.5 if batch else 1.0)
        with self._lock:
            self.usage["input_tokens"] += u_in
            self.usage["output_tokens"] += u_out
            self.usage["calls"] += 1
            self.usage["cost_usd"] += cost
        return {"id": ticket_id, "pred": pred, "stop_reason": message.stop_reason,
                "input_tokens": u_in, "output_tokens": u_out, "batch": batch}

    # ------------------------------------------------------------- execution
    def ensure(self, runs: Sequence[RunSpec], tickets: Sequence[Dict]) -> None:
        """Fill the cache for every (run, ticket) pair that is not cached yet."""
        work = [(run, t) for run in runs for t in self.missing(run, tickets)]
        if not work:
            self.log("[runner] all predictions already cached; no API calls needed")
            return
        estimate = self.estimate_usd(runs, tickets)
        self.log(f"[runner] {len(work)} calls to make, estimated ${estimate:.3f} "
                 f"({'batch' if self.settings.use_batch else 'sync'}, cap ${self.settings.max_spend_usd:.2f})")
        if estimate > self.settings.max_spend_usd:
            raise BudgetExceeded(
                f"estimated ${estimate:.2f} exceeds PROMPTSEMVER_MAX_SPEND_USD=${self.settings.max_spend_usd:.2f}")
        leftovers = self._run_batch(work) if self.settings.use_batch else work
        if leftovers:
            self._run_sync(leftovers)

    def _run_sync(self, work: List[tuple]) -> None:
        total = len(work)
        self.log(f"[runner] running {total} synchronous calls with {self.workers} workers")

        def call(run: RunSpec, ticket: Dict):
            message = self.client.messages.create(**self._params(run.prompt, ticket))
            self._append(run, self._record(ticket["id"], message, batch=False))

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = [pool.submit(call, run, t) for run, t in work]
            for done, future in enumerate(as_completed(futures), 1):
                future.result()
                if done % 250 == 0 or done == total:
                    self.log(f"[runner] sync {done}/{total} (spent ${self.usage['cost_usd']:.4f})")

    def _run_batch(self, work: List[tuple]) -> List[tuple]:
        from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
        from anthropic.types.messages.batch_create_params import Request

        run_index = {}
        for run, _ in work:
            run_index.setdefault(run.tag, run)
        tags = list(run_index)
        lookup = {}
        requests = []
        for run, ticket in work:
            custom_id = f"r{tags.index(run.tag)}-{ticket['id']}"
            lookup[custom_id] = (run, ticket)
            requests.append(Request(custom_id=custom_id,
                                    params=MessageCreateParamsNonStreaming(**self._params(run.prompt, ticket))))

        leftovers: List[tuple] = []
        for start in range(0, len(requests), BATCH_CHUNK):
            chunk = requests[start:start + BATCH_CHUNK]
            batch = self.client.messages.batches.create(requests=chunk)
            self.log(f"[runner] submitted batch {batch.id} with {len(chunk)} requests")
            while True:
                batch = self.client.messages.batches.retrieve(batch.id)
                if batch.processing_status == "ended":
                    break
                c = batch.request_counts
                self.log(f"[runner] batch {batch.id}: processing={c.processing} succeeded={c.succeeded} "
                         f"errored={c.errored}")
                time.sleep(self.poll_seconds)
            seen = set()
            for result in self.client.messages.batches.results(batch.id):
                run, ticket = lookup[result.custom_id]
                seen.add(result.custom_id)
                if result.result.type == "succeeded":
                    self._append(run, self._record(ticket["id"], result.result.message, batch=True))
                else:
                    leftovers.append((run, ticket))
            leftovers += [lookup[r.custom_id] for r in chunk if r["custom_id"] not in seen]
            self.log(f"[runner] batch {batch.id} ended; {len(leftovers)} requests to retry synchronously "
                     f"(spent ${self.usage['cost_usd']:.4f})")
        return leftovers
