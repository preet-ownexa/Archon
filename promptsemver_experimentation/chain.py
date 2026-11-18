"""
The Baseline -> E1..E4 test case chain (paper Section 6.2), run on a real model.

For each edit:
  Tier 0  PromptABI check against the baseline (0 model calls); a break is MAJOR.
  Tier 1  paired certification on the first 100 tickets (canary).
  Tier 2  paired certification on the full suite (n = PROMPTSEMVER_SUITE_SIZE).
  Gate    the developer's declared bump is checked against the certified verdict.
The baseline is run twice to measure the replicate noise floor p_floor, and the
two baseline runs are also certified against each other as an A/A control.

Usage:
  python -m promptsemver_experimentation.chain            # run (asks nothing; obeys the spend cap)
  python -m promptsemver_experimentation.chain --dry-run  # show the cost estimate only
  python -m promptsemver_experimentation.chain --dataset hard   # hard ticket set -> experiment_outputs/hard/
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from .abi import abi_compatible, labels_expanded, time_abi_check_us
from .config import REPO_ROOT, ConfigError, Settings, load_settings
from .dataset import DATASETS, DEFAULT_DATASET, FALLBACK_ROUTES, file_sha256, is_correct, load_tickets
from .prompts_loader import PromptArtifact, load_chain
from .runner import PRED_DIR, BudgetExceeded, ClaudeRunner, RunSpec
from .stats import certify, certify_abi_break, paired_table, promotion_gate, replicate_discordance

OUT_DIR = REPO_ROOT / "promptsemver_paper" / "experiment_outputs"
TAU_P, TAU_M = 0.02, 0.03
CANARY_N = 100
TABLE_LABELS = {"standard": "tab:benchmark_poc_results", "hard": "tab:benchmark_hard_results"}


def output_dir_for(variant: str) -> Path:
    return OUT_DIR if variant == "standard" else OUT_DIR / variant


def _accuracy_by_label(tickets: List[Dict], correct: List[int]) -> Dict[str, float]:
    totals: Dict[str, List[int]] = {}
    for t, ok in zip(tickets, correct):
        totals.setdefault(t["label"], []).append(ok)
    return {label: round(sum(v) / len(v), 4) for label, v in sorted(totals.items())}


def _score(tickets: List[Dict], preds: List[Optional[str]], prompt: PromptArtifact) -> List[int]:
    labels = sorted(prompt.abi.output_labels)
    return [is_correct(p, t["label"], labels) for t, p in zip(tickets, preds)]


def run_chain(settings: Settings, client=None, dataset_path: Path = DEFAULT_DATASET,
              out_dir: Path = OUT_DIR, store_dir: Path = PRED_DIR, dry_run: bool = False, log=print,
              variant: str = "standard") -> Dict:
    t_start = time.perf_counter()
    tickets = load_tickets(dataset_path)
    if len(tickets) < settings.suite_size:
        log(f"[chain] dataset has {len(tickets)} tickets, fewer than PROMPTSEMVER_SUITE_SIZE={settings.suite_size}")
    tickets = tickets[: settings.suite_size]
    n_full = len(tickets)
    sizes = sorted({min(CANARY_N, n_full), n_full})

    chain = load_chain()
    base: PromptArtifact = chain["baseline"]
    edits: List[PromptArtifact] = chain["edits"]

    # ---- Tier 0: PromptABI static check (zero model calls)
    tier0 = {}
    for edit in edits:
        ok, reasons = abi_compatible(base.abi, edit.abi)
        tier0[edit.id] = {"compatible": ok, "reasons": reasons,
                          "check_time_us": round(time_abi_check_us(base.abi, edit.abi), 3)}
        log(f"[chain] Tier 0 {edit.id}: {'compatible' if ok else 'BREAK -> MAJOR'} "
            f"({tier0[edit.id]['check_time_us']:.1f} us){'' if ok else ': ' + '; '.join(reasons)}")

    runs = [RunSpec(base, 1), RunSpec(base, 2)] + [RunSpec(e, 1) for e in edits if tier0[e.id]["compatible"]]
    dataset_sha = file_sha256(dataset_path)
    dataset_tag = f"{dataset_path.stem}-{dataset_sha[:8]}"
    runner = ClaudeRunner(settings, dataset_tag, client=client, store_dir=store_dir, log=log)
    estimate = runner.estimate_usd(runs, tickets)
    if dry_run:
        calls = sum(len(runner.missing(r, tickets)) for r in runs)
        log(f"[chain] dry run: {calls} uncached calls, estimated ${estimate:.3f} with {settings.model}")
        return {"dry_run": True, "uncached_calls": calls, "estimated_usd": estimate}

    t_models = time.perf_counter()
    runner.ensure(runs, tickets)
    model_seconds = time.perf_counter() - t_models

    # ---- Baseline, noise floor and A/A control
    base1 = runner.predictions(RunSpec(base, 1), tickets)
    base2 = runner.predictions(RunSpec(base, 2), tickets)
    p_floor = replicate_discordance(base1, base2)
    base_correct = _score(tickets, base1, base)
    base2_correct = _score(tickets, base2, base)
    aa = certify(paired_table(base_correct, base2_correct), p_floor, TAU_P, TAU_M, labels_expanded=False)
    log(f"[chain] baseline accuracy {sum(base_correct) / n_full:.4f}; noise floor p_floor={p_floor:.4f}; "
        f"A/A control {aa.verdict}")

    # ---- Tiers 1-2 per edit, then the promotion gate
    edit_results = []
    for edit in edits:
        entry = {"id": edit.id, "version": edit.version, "edit": edit.edit, "short": edit.short, "declared_bump": edit.declared_bump,
                 "digest": edit.digest, "tier0": tier0[edit.id], "certifications": []}
        if not tier0[edit.id]["compatible"]:
            entry["certifications"].append(certify_abi_break(tier0[edit.id]["reasons"]).to_dict())
            entry["model_calls"] = 0
        else:
            preds = runner.predictions(RunSpec(edit, 1), tickets)
            correct = _score(tickets, preds, edit)
            for n in sizes:
                cert = certify(paired_table(base_correct[:n], correct[:n]), p_floor, TAU_P, TAU_M,
                               labels_expanded(base.abi, edit.abi))
                entry["certifications"].append(cert.to_dict())
            entry["model_calls"] = n_full
            entry["accuracy_by_label"] = _accuracy_by_label(tickets, correct)
            entry["invalid_predictions"] = sum(1 for p in preds if p is None)
        final = entry["certifications"][-1]["verdict"]
        entry["final_verdict"] = final
        entry["promotion_gate"] = promotion_gate(edit.declared_bump, final)
        for c in entry["certifications"]:
            ci = "" if c["ci_lo"] is None else f" d={c['diff']:+.3f} CI[{c['ci_lo']:+.3f},{c['ci_hi']:+.3f}]"
            log(f"[chain] {edit.id} n={c['n']}: {c['verdict']}{ci} | {c['basis']}")
        log(f"[chain] {edit.id} gate: {'ALLOWED' if entry['promotion_gate']['allowed'] else 'BLOCKED'} "
            f"({entry['promotion_gate']['reason']})")
        edit_results.append(entry)

    results = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "measurement_context": settings.measurement_context(),
        "margins": {"tau_p": TAU_P, "tau_m": TAU_M, "alpha": 0.05, "power": 0.80},
        "dataset": {"path": str(dataset_path.relative_to(REPO_ROOT)) if dataset_path.is_relative_to(REPO_ROOT)
                    else str(dataset_path), "variant": variant, "tag": dataset_tag, "sha256": dataset_sha,
                    "n": n_full,
                    "fallback_routes": FALLBACK_ROUTES},
        "baseline": {
            "version": base.version, "digest": base.digest,
            "accuracy": sum(base_correct) / n_full,
            "accuracy_replicate_2": sum(base2_correct) / n_full,
            "accuracy_by_label": _accuracy_by_label(tickets, base_correct),
            "invalid_predictions": sum(1 for p in base1 if p is None),
            "p_floor": p_floor,
            "aa_control": aa.to_dict(),
        },
        "edits": edit_results,
        "usage": {**runner.usage, "cost_usd": round(runner.usage["cost_usd"], 6),
                  "transport": "batch" if settings.use_batch else "sync"},
        "evidence_usage": runner.evidence_usage(runs, tickets),
        "timing": {"model_phase_seconds": round(model_seconds, 2),
                   "total_seconds": round(time.perf_counter() - t_start, 2)},
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "chain_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out_dir / "table_chain_results.tex").write_text(render_latex_table(results), encoding="utf-8")
    (out_dir / "macros_chain.tex").write_text(render_macros(results), encoding="utf-8")
    log(f"[chain] wrote {out_dir / 'chain_results.json'}, table_chain_results.tex and macros_chain.tex "
        f"(spent ${results['usage']['cost_usd']:.4f} this run)")
    return results


_WORDS = {"E1": "Eone", "E2": "Etwo", "E3": "Ethree", "E4": "Efour"}


def _ci(lo: float, hi: float) -> str:
    # \ensuremath: the macro must work both in running text and inside $...$
    return rf"\ensuremath{{[{_signed(lo)}, {_signed(hi)}]}}"


def render_macros(results: Dict) -> str:
    """LaTeX macros carrying every measured number the manuscript text quotes."""
    variant = results["dataset"].get("variant", "standard")
    prefix = "psv" if variant == "standard" else "psv" + variant.capitalize()
    base, ev = results["baseline"], results["evidence_usage"]
    values = {
        "Model": rf"\texttt{{{results['measurement_context']['model']}}}",
        "Effort": results["measurement_context"]["params"]["effort"],
        "N": f"{results['dataset']['n']:,}".replace(",", "{,}"),
        "Calls": f"{ev['calls']:,}".replace(",", "{,}"),
        "Cost": rf"\${ev['cost_usd']:.2f}",
        "BaseAcc": f"{base['accuracy']:.3f}",
        "BaseAccPct": rf"{100 * base['accuracy']:.1f}\%",
        "Pfloor": f"{base['p_floor']:.4f}",
        "PfloorPct": rf"{100 * base['p_floor']:.2f}\%",
        "AAci": _ci(base["aa_control"]["ci_lo"], base["aa_control"]["ci_hi"]),
        "AAneed": f"{base['aa_control']['n_needed']:,}".replace(",", "{,}"),
    }
    for e in results["edits"]:
        w = _WORDS.get(e["id"], e["id"])
        values[w + "Verdict"] = e["final_verdict"]
        values[w + "AbiUs"] = f"{e['tier0']['check_time_us']:.1f}"
        certs = [c for c in e["certifications"] if c["ci_lo"] is not None]
        if not certs:
            continue
        small, full = certs[0], certs[-1]
        values[w + "Diff"] = rf"\ensuremath{{{_signed(full['diff'])}}}"
        values[w + "CI"] = _ci(full["ci_lo"], full["ci_hi"])
        values[w + "Need"] = f"{full['n_needed']:,}".replace(",", "{,}")
        values[w + "Disc"] = f"{full['p_disc']:.3f}"
        values[w + "Gains"] = str(full["table"]["b"])
        values[w + "Regressions"] = str(full["table"]["c"])
        values[w + "SmallCI"] = _ci(small["ci_lo"], small["ci_hi"])
        values[w + "SmallVerdict"] = small["verdict"]
        for label, acc in (e.get("accuracy_by_label") or {}).items():
            values[w + "Acc" + label.capitalize()] = f"{acc:.2f}"
    for label, acc in base["accuracy_by_label"].items():
        values["BaseAcc" + label.capitalize()] = f"{acc:.2f}"
    lines = [r"% Auto-generated by promptsemver_experimentation/chain.py. Do not edit by hand."]
    lines += [rf"\newcommand{{\{prefix}{k}}}{{{v}}}" for k, v in values.items()]
    return "\n".join(lines) + "\n"


_MATH_TOKENS = (  # applied before escaping; placeholders keep their underscores safe
    ("+/-tau_p", "\x00PMTP\x00"), ("-tau_m", "\x00MTM\x00"), ("tau_p", "\x00TP\x00"), ("tau_m", "\x00TM\x00"),
    ("CI_lo", "\x00CILO\x00"), ("CI_hi", "\x00CIHI\x00"), ("n_needed", "\x00NN\x00"),
    ("->", "\x00TO\x00"), (">=", "\x00GE\x00"), ("<", "\x00LT\x00"), (">", "\x00GT\x00"),
)
_MATH_LATEX = {
    "PMTP": r"$\pm\tau_p$", "MTM": r"$-\tau_m$", "TP": r"$\tau_p$", "TM": r"$\tau_m$",
    "CILO": r"$\mathrm{CI}_{\mathrm{lo}}$", "CIHI": r"$\mathrm{CI}_{\mathrm{hi}}$", "NN": r"$n_{\text{need}}$",
    "GE": r"$\geq$", "LT": r"$<$", "GT": r"$>$", "TO": r"$\to$",
}


def _tex(s: str) -> str:
    for token, placeholder in _MATH_TOKENS:
        s = s.replace(token, placeholder)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#")):
        s = s.replace(a, b)
    for key, latex in _MATH_LATEX.items():
        s = s.replace(f"\x00{key}\x00", latex)
    return s


def _signed(x: float) -> str:
    return f"{0.0 if abs(x) < 0.0005 else x:+.3f}"


def _short_basis(c: Dict, tau_m: float) -> str:
    """One-line decision reason for the paper table (the full basis stays in the JSON)."""
    lo, hi = c["ci_lo"], c["ci_hi"]
    if lo is None:
        return _tex(c["basis"].replace("Part A: ", "PromptABI ")) + "; 0 model calls"
    verdict = c["verdict"]
    if verdict == "MAJOR":
        return r"$\mathrm{CI}_{\mathrm{hi}} < -\tau_m$"
    if verdict == "PATCH":
        return r"CI within $\pm\tau_p$"
    if verdict == "MINOR":
        return "label set expanded" if "label set expanded" in c["basis"] else r"$\mathrm{CI}_{\mathrm{lo}} > 0$"
    if lo < -tau_m:
        return r"$\mathrm{CI}_{\mathrm{lo}} < -\tau_m$" + ("" if c["powered"] else "; underpowered")
    if not c["powered"]:
        return r"underpowered ($n < n_{\text{need}}$)"
    return "neither equivalent nor a gain"


def render_latex_table(results: Dict) -> str:
    ctx = results["measurement_context"]
    variant = results["dataset"].get("variant", "standard")
    set_name = "standard" if variant == "standard" else variant
    base = results["baseline"]
    lines = [
        r"% Auto-generated by promptsemver_experimentation/chain.py. Do not edit by hand.",
        r"\begin{table*}[!t]",
        r"\centering",
        r"\small",
        (r"\caption{\textsc{Measured PromptSemVer Certification of Edits E1--E4} "
         rf"({set_name} ticket set, model \texttt{{{ctx['model']}}}, effort {ctx['params']['effort']}, "
         rf"$n_{{\max}}={results['dataset']['n']}$, baseline accuracy {base['accuracy']:.3f}, "
         rf"$p_{{\text{{floor}}}}={base['p_floor']:.3f}$, $\tau_p={results['margins']['tau_p']}$, "
         rf"$\tau_m={results['margins']['tau_m']}$)}}"),
        rf"\label{{{TABLE_LABELS.get(variant, 'tab:benchmark_' + variant + '_results')}}}",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{tabularx}{\textwidth}{lccccccY}",
        r"\toprule",
        (r"\textbf{Edit} & \textbf{$n$} & \textbf{$\hat{d}$} & \textbf{95\% CI} & \textbf{$p_{\text{eff}}$} & "
         r"\textbf{$n_{\text{need}}$} & \textbf{Verdict} & \textbf{Decision basis} \\"),
        r"\midrule",
    ]
    tau_m = results["margins"]["tau_m"]
    for i, e in enumerate(results["edits"]):
        if i:
            lines.append(r"\addlinespace")
        for j, c in enumerate(e["certifications"]):
            name = rf"\textbf{{{e['id']}}} {_tex(e.get('short') or e['edit'])}" if j == 0 else ""
            basis = _short_basis(c, tau_m)
            if c["ci_lo"] is None:
                lines.append(rf"{name} & --- & --- & --- & --- & 0 & \textbf{{{c['verdict']}}} & {basis} \\")
            else:
                lines.append(
                    rf"{name} & {c['n']:,} & ${_signed(c['diff'])}$ & $[{_signed(c['ci_lo'])}, {_signed(c['ci_hi'])}]$ & "
                    rf"{c['p_eff']:.3f} & {c['n_needed']:,} & \textbf{{{c['verdict']}}} & {basis} \\")
    aa = base["aa_control"]
    lines += [
        r"\addlinespace",
        (rf"\textbf{{A/A}} baseline vs.\ replicate & {aa['n']:,} & ${_signed(aa['diff'])}$ & "
         rf"$[{_signed(aa['ci_lo'])}, {_signed(aa['ci_hi'])}]$ & {aa['p_eff']:.3f} & {aa['n_needed']:,} & "
         rf"\textbf{{{aa['verdict']}}} & control: same prompt, two runs \\"),
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table*}",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the PromptSemVer Baseline -> E1..E4 chain")
    parser.add_argument("--dry-run", action="store_true", help="estimate the cost without calling the API")
    parser.add_argument("--dataset", choices=sorted(DATASETS), default="standard", help="which ticket suite to use")
    args = parser.parse_args(argv)
    try:
        settings = load_settings()
        run_chain(settings, dataset_path=DATASETS[args.dataset], out_dir=output_dir_for(args.dataset),
                  dry_run=args.dry_run, variant=args.dataset)
    except (ConfigError, FileNotFoundError, BudgetExceeded) as exc:
        print(f"[chain] {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
