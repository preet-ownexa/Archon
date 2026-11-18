"""
RQ3: Monte Carlo study of the power gate and of the certification error rates
(paper Section 7.3, RQ3). No model calls: paired outcomes are drawn from a
multinomial with a chosen true difference delta and discordance p_disc.

Cell probabilities for (old, new) correctness, with baseline accuracy fixed:
  p01 (gain)       = (p_disc + delta) / 2
  p10 (regression) = (p_disc - delta) / 2
  p11 = ACC_OLD - p10,  p00 = 1 - p_disc - p11

Policies compared:
  naive          ship on the point estimate, no interval (common eval-harness practice)
  ci_only        the paper's Wald interval and decision rule, no fallback, no power gate
  draft_rules    the manuscript draft: Newcombe fallback + power gate eq. (14) with z_{1-b},
                 behavioural MINOR when CI_hi > tau_p
  promptsemver   final rules = stats.certify: gate uses z_{1-b/2} (stats.required_n_equivalence), and a
                 behavioural MINOR needs a demonstrated gain (CI_lo > 0) instead of CI_hi > tau_p,
                 which otherwise labels wide-interval neutral edits as MINOR

Usage:
  python -m promptsemver_experimentation.simulation            # full grid, ~1 minute
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

from .config import REPO_ROOT
from .stats import (WALD_MIN_DISCORDANT, Z_975, Z_POWER, Z_POWER_TWO_SIDED, required_n,
                    required_n_equivalence)

OUT_DIR = REPO_ROOT / "promptsemver_paper" / "experiment_outputs" / "rq3"
FIG_DIR = REPO_ROOT / "promptsemver_paper" / "figures"

ACC_OLD = 0.85
P_FLOOR = 0.0023  # measured replicate noise floor from the real chain run (Haiku 5.5)
TAU_M_RATIO = 1.5  # tau_m = 1.5 tau_p, as in the paper (0.02 / 0.03)
N_GRID = [50, 100, 200, 300, 500, 1000, 2000, 3000, 5000]
TAU_GRID = [0.01, 0.02, 0.03, 0.05]
P_DISC_GRID = [0.0023, 0.02, 0.05, 0.10, 0.15, 0.25]
POLICIES = ["naive", "ci_only", "draft_rules", "promptsemver"]
VERDICTS = ["PATCH", "MINOR", "MAJOR", "NOT CERTIFIED"]
PATCH, MINOR, MAJOR, NC = range(4)


def deltas_for(tau_p: float) -> Dict[str, float]:
    tau_m = round(TAU_M_RATIO * tau_p, 6)
    return {"zero": 0.0, "margin": -tau_m, "double_margin": -2 * tau_m, "gain": 2 * tau_p}


def cell_probs(p_disc: float, delta: float, acc_old: float = ACC_OLD):
    """(p11, p01, p10, p00) or None when the scenario is impossible."""
    p01, p10 = (p_disc + delta) / 2, (p_disc - delta) / 2
    p11 = acc_old - p10
    p00 = 1 - p_disc - p11
    probs = np.array([p11, p01, p10, p00])
    return None if (probs < -1e-12).any() else np.clip(probs, 0, 1) / np.clip(probs, 0, 1).sum()


# ------------------------------------------------------------- vectorised stats
def _wald(a, b, c, d):
    n = a + b + c + d
    diff = (b - c) / n
    var = np.maximum((b + c) - (b - c) ** 2 / n, 0.0)
    se = np.sqrt(var) / n
    return diff - Z_975 * se, diff + Z_975 * se


def _wilson(x, n):
    z = Z_975
    denom = n + z * z
    centre = (x + z * z / 2) / denom
    half = z * np.sqrt(x * (n - x) / n + z * z / 4) / denom
    return centre - half, centre + half


def _newcombe(a, b, c, d):
    n = a + b + c + d
    p_new, p_old = (a + b) / n, (a + c) / n
    l_new, u_new = _wilson(a + b, n)
    l_old, u_old = _wilson(a + c, n)
    denom = (a + b) * (c + d) * (a + c) * (b + d)
    with np.errstate(divide="ignore", invalid="ignore"):
        phi = np.where(denom > 0, (a * d - b * c) / np.sqrt(np.where(denom > 0, denom, 1.0)), 0.0)
    delta = p_new - p_old
    lower = delta - np.sqrt(np.maximum(
        (p_new - l_new) ** 2 - 2 * phi * (p_new - l_new) * (u_old - p_old) + (u_old - p_old) ** 2, 0.0))
    upper = delta + np.sqrt(np.maximum(
        (u_new - p_new) ** 2 - 2 * phi * (u_new - p_new) * (p_old - l_old) + (p_old - l_old) ** 2, 0.0))
    return lower, upper


def verdicts(counts: np.ndarray, tau_p: float, tau_m: float, policy: str,
             p_floor: float = P_FLOOR, power: float = 0.80) -> np.ndarray:
    """Verdict codes for an (iterations, 4) array of paired tables [a, b, c, d]."""
    a, b, c, d = (counts[:, i].astype(float) for i in range(4))
    n = a + b + c + d
    out = np.full(len(a), NC)
    if policy == "naive":
        diff = (b - c) / n
        out[diff >= -tau_m] = PATCH          # a harness would ship anything not visibly worse
        out[diff > tau_p] = MINOR
        out[diff < -tau_m] = MAJOR
        return out

    lo, hi = _wald(a, b, c, d)
    gated = policy in ("draft_rules", "promptsemver")
    if gated:
        nlo, nhi = _newcombe(a, b, c, d)
        small = (b + c) < WALD_MIN_DISCORDANT
        lo, hi = np.where(small, nlo, lo), np.where(small, nhi, hi)
        p_eff = np.maximum((b + c) / n, p_floor)
        z_b = Z_POWER[power] if policy == "draft_rules" else Z_POWER_TWO_SIDED[power]
        need = np.ceil(((Z_975 + z_b) ** 2) * p_eff / tau_p ** 2)
        powered = n >= need
    else:
        powered = np.ones(len(a), dtype=bool)

    # Same order as stats.certify (labels_expanded=False)
    major = hi < -tau_m
    nc_lo = ~major & (lo < -tau_m)
    nc_gate = ~major & ~nc_lo & ~powered
    rest = ~major & ~nc_lo & ~nc_gate
    patch = rest & (lo >= -tau_p) & (hi <= tau_p)
    minor = rest & ~patch & ((lo > 0) if policy == "promptsemver" else (hi > tau_p))
    out[major] = MAJOR
    out[patch] = PATCH
    out[minor] = MINOR
    return out


# ---------------------------------------------------------------- simulation
def simulate_cell(rng, n: int, tau_p: float, p_disc: float, delta: float, iterations: int) -> Dict:
    probs = cell_probs(p_disc, delta)
    if probs is None:
        return None
    tau_m = round(TAU_M_RATIO * tau_p, 6)
    counts = rng.multinomial(n, probs, size=iterations)
    result = {}
    for policy in POLICIES:
        v = verdicts(counts, tau_p, tau_m, policy)
        result[policy] = {name: float(np.mean(v == code)) for code, name in enumerate(VERDICTS)}
    # Held back: runs the bare Wald rule would have certified (PATCH/MINOR) that the
    # Newcombe fallback or the power gate turned into NOT CERTIFIED.
    ci = verdicts(counts, tau_p, tau_m, "ci_only")
    for policy in ("draft_rules", "promptsemver"):
        v = verdicts(counts, tau_p, tau_m, policy)
        result[policy]["held_back"] = float(np.mean(((ci == PATCH) | (ci == MINOR)) & (v == NC)))
    return result


def run_grid(iterations: int = 1000, seed: int = 20261118, log=print) -> Dict:
    rng = np.random.default_rng(seed)
    cells: List[Dict] = []
    t0 = time.perf_counter()
    for tau_p in TAU_GRID:
        for p_disc in P_DISC_GRID:
            for name, delta in deltas_for(tau_p).items():
                for n in N_GRID:
                    res = simulate_cell(rng, n, tau_p, p_disc, delta, iterations)
                    if res is not None:
                        cells.append({"tau_p": tau_p, "tau_m": round(TAU_M_RATIO * tau_p, 6), "p_disc": p_disc,
                                      "scenario": name, "delta": delta, "n": n, "rates": res})
    log(f"[rq3] grid: {len(cells)} feasible cells x {iterations} iterations in {time.perf_counter() - t0:.1f}s")
    return {"cells": cells}


GATE_MULTIPLIERS = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.75, 2.0]


def gate_calibration(iterations: int = 10_000, seed: int = 7, tau_p: float = 0.02) -> List[Dict]:
    """
    Does each sample-size formula deliver its 80% power (delta = 0)?
      power_ci_*        P(PATCH) of the interval rule alone at that n: tests the formula itself.
      power_gated_*     P(PATCH) of the full certifier at that n: the gate re-estimates p_disc from
                        the same sample, so exactly at n_needed about half the runs block themselves.
      n80_gated_ratio   smallest multiple of the corrected n at which the full certifier reaches 0.80.
    """
    rng = np.random.default_rng(seed)
    tau_m = round(TAU_M_RATIO * tau_p, 6)
    rows = []
    for p_disc in [0.02, 0.05, 0.10, 0.104, 0.15, 0.25]:
        probs = cell_probs(p_disc, 0.0)
        row = {"p_disc": p_disc, "tau_p": tau_p}
        for label, n_fn, policy in (("paper", required_n, "draft_rules"),
                                    ("corrected", required_n_equivalence, "promptsemver")):
            n = n_fn(tau_p, p_disc)
            counts = rng.multinomial(n, probs, size=iterations)
            row[f"n_{label}"] = n
            row[f"power_ci_{label}"] = float(np.mean(verdicts(counts, tau_p, tau_m, "ci_only") == PATCH))
            row[f"power_gated_{label}"] = float(np.mean(verdicts(counts, tau_p, tau_m, policy) == PATCH))
        row["n80_gated_ratio"] = None
        for mult in GATE_MULTIPLIERS:
            counts = rng.multinomial(int(np.ceil(row["n_corrected"] * mult)), probs, size=iterations)
            if np.mean(verdicts(counts, tau_p, tau_m, "promptsemver") == PATCH) >= 0.80:
                row["n80_gated_ratio"] = mult
                break
        counts = rng.multinomial(100, probs, size=iterations)
        row["power_n100"] = float(np.mean(verdicts(counts, tau_p, tau_m, "promptsemver") == PATCH))
        rows.append(row)
    return rows


def lookup(cells: List[Dict], **where) -> Dict:
    for cell in cells:
        if all(cell[k] == v for k, v in where.items()):
            return cell
    raise KeyError(where)


def paper_claims(grid: Dict, calibration: List[Dict]) -> Dict:
    cells = grid["cells"]
    cal = {round(r["p_disc"], 4): r for r in calibration}
    naive100 = lookup(cells, tau_p=0.02, p_disc=0.10, scenario="double_margin", n=100)["rates"]
    return {
        "power_at_n100_pfloor_0104": {
            "claim": "Evaluations at n=100 operate with statistical power below 8% (Section 5)",
            "simulated_power": cal[0.104]["power_n100"]},
        "power_at_paper_n_needed_2041": {
            "claim": "n_needed = 2,041 gives 80% power at p_eff = 0.104, tau_p = 0.02 (Table 3)",
            "n": cal[0.104]["n_paper"], "simulated_power_ci_rule": cal[0.104]["power_ci_paper"],
            "simulated_power_with_gate": cal[0.104]["power_gated_paper"],
            "corrected_n": cal[0.104]["n_corrected"],
            "corrected_simulated_power_ci_rule": cal[0.104]["power_ci_corrected"],
            "corrected_n_for_80pct_with_gate": round(cal[0.104]["n_corrected"] * (cal[0.104]["n80_gated_ratio"] or 0))},
        "neutral_edit_labelled_minor_n100": {
            "claim": "MINOR = CI_lo >= -tau_m and CI_hi > tau_p (Section 4.4) signals an enhancement",
            "scenario": "no true change, p_disc 0.0023 (measured), n 100, tau_p 0.02",
            "draft_rule_minor_rate": lookup(cells, tau_p=0.02, p_disc=0.0023, scenario="zero", n=100)
            ["rates"]["draft_rules"]["MINOR"],
            "final_rule_minor_rate": lookup(cells, tau_p=0.02, p_disc=0.0023, scenario="zero", n=100)
            ["rates"]["promptsemver"]["MINOR"]},
        "naive_unsafe_ship_rate_n100": {
            "claim": "Uncalibrated n=100 versioning is equivalent to noise (Section 5)",
            "scenario": "true regression of -0.06 (2 x tau_m), p_disc 0.10, n 100",
            "naive_ships": naive100["naive"]["PATCH"] + naive100["naive"]["MINOR"],
            "promptsemver_ships": naive100["promptsemver"]["PATCH"] + naive100["promptsemver"]["MINOR"]},
    }


# -------------------------------------------------------------------- exports
def render_calibration_table(calibration: List[Dict]) -> str:
    rows = []
    for r in calibration:
        ratio = r["n80_gated_ratio"]
        n80 = f"{int(np.ceil(r['n_corrected'] * ratio)):,}" if ratio else "---"
        rows.append(rf"{r['p_disc']:.3f} & {r['n_paper']:,} & {r['power_ci_paper']:.2f} & {r['n_corrected']:,} & "
                    rf"{r['power_ci_corrected']:.2f} & {r['power_gated_corrected']:.2f} & {n80} \\")
    return "\n".join([
        r"% Auto-generated by promptsemver_experimentation/simulation.py. Do not edit by hand.",
        r"\begin{table}[!htbp]",
        r"\centering",
        r"\small",
        (r"\caption{\textsc{Simulated Power of the Sample-Size Formulas} "
         r"($\delta_{\text{true}}=0$, $\tau_p=0.02$, 10,000 runs per cell; target power 0.80). "
         r"``CI'': interval rule alone at that $n$; ``gated'': full certifier, whose gate re-estimates "
         r"$p_{\text{disc}}$ from the same sample.}"),
        r"\label{tab:rq3_gate_calibration}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\begin{tabularx}{\columnwidth}{lCCCCCC}",
        r"\toprule",
        (r"\textbf{$p_{\text{disc}}$} & \textbf{$n$ eq.~14} & \textbf{CI} & "
         r"\textbf{$n$ $z_{1-\beta/2}$} & \textbf{CI} & \textbf{Gated} & \textbf{$n$ for 80\% gated} \\"),
        r"\midrule",
        *rows,
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
        "",
    ])


def render_unsafe_table(grid: Dict, tau_p: float = 0.02, p_disc: float = 0.10) -> str:
    cells = grid["cells"]
    names = {"naive": "Point estimate", "ci_only": "Wald CI only",
             "draft_rules": "PromptSemVer (draft)", "promptsemver": "PromptSemVer (final)"}
    ns = [100, 500, 3000]
    lines = [
        r"% Auto-generated by promptsemver_experimentation/simulation.py. Do not edit by hand.",
        r"\begin{table}[!htbp]",
        r"\centering",
        r"\small",
        (r"\caption{\textsc{Simulated Certification Error Rates by Policy} "
         rf"($\tau_p={tau_p}$, $\tau_m={TAU_M_RATIO * tau_p:.2f}$, $p_{{\text{{disc}}}}={p_disc}$, 1,000 runs per cell). "
         r"Columns give the suite size $n$. Left: share of runs that ship an edit whose true difference sits at "
         r"the margin $-\tau_m$. Right: share of runs that certify a neutral edit as PATCH.}"),
        r"\label{tab:rq3_policies}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{2.5pt}",
        r"\begin{tabularx}{\columnwidth}{>{\raggedright\arraybackslash}p{2.05cm}" + "C" * (2 * len(ns)) + "}",
        r"\toprule",
        (r" & \multicolumn{" + str(len(ns)) + r"}{c}{\textbf{Ships, $\delta=-\tau_m$}} & "
         r"\multicolumn{" + str(len(ns)) + r"}{c}{\textbf{PATCH, $\delta=0$}} \\"),
        r"\textbf{Policy} & " + " & ".join(f"{n:,}" for n in ns) + " & "
        + " & ".join(f"{n:,}" for n in ns) + r" \\",
        r"\midrule",
    ]
    for policy in POLICIES:
        ship = [lookup(cells, tau_p=tau_p, p_disc=p_disc, scenario="margin", n=n)["rates"][policy] for n in ns]
        patch = [lookup(cells, tau_p=tau_p, p_disc=p_disc, scenario="zero", n=n)["rates"][policy] for n in ns]
        lines.append(names[policy] + " & " + " & ".join(f"{r['PATCH'] + r['MINOR']:.3f}" for r in ship)
                     + " & " + " & ".join(f"{r['PATCH']:.3f}" for r in patch) + r" \\")
    lines += [r"\bottomrule", r"\end{tabularx}", r"\end{table}", ""]
    return "\n".join(lines)


INK, INK_2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
RAMP = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#0d366b"]  # validated ordinal ramp (light)
CATEGORICAL = {"naive": "#eb6834", "ci_only": "#1baf7a", "promptsemver": "#2a78d6"}  # validated slots 1-3
MARKERS = ["o", "s", "^", "D", "v"]


def _style_axes(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelcolor=INK_2, labelsize=7, length=3)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def plot_figures(grid: Dict, fig_dir: Path = FIG_DIR) -> List[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from matplotlib.ticker import NullLocator, PercentFormatter

    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                         "mathtext.fontset": "stix", "font.size": 8, "axes.labelcolor": INK_2, "text.color": INK})
    cells = grid["cells"]
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    # Figure A: P(PATCH | delta = 0) vs n per discordance level (PromptSemVer certifier, tau_p = 0.02)
    fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=300)
    levels = [0.0023, 0.02, 0.05, 0.10, 0.25]
    for i, p in enumerate(levels):
        ys = [lookup(cells, tau_p=0.02, p_disc=p, scenario="zero", n=n)["rates"]["promptsemver"]["PATCH"]
              for n in N_GRID]
        ax.plot(N_GRID, ys, color=RAMP[i], linewidth=1.6, marker=MARKERS[i], markersize=3.5,
                markeredgecolor="white", markeredgewidth=0.6, label=rf"$p_{{\mathrm{{disc}}}}={p:g}$", zorder=3)
    ax.axhline(0.80, color=MUTED, linewidth=0.8, linestyle=(0, (4, 3)), zorder=2)
    ax.text(N_GRID[0], 0.82, "80% target", color=INK_2, fontsize=6.5, va="bottom")
    ax.set_xscale("log")
    ticks = [50, 100, 200, 500, 1000, 2000, 5000]
    ax.set_xticks(ticks, [f"{n:,}" for n in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.tick_params(axis="x", labelsize=6.5)
    ax.set_ylim(-0.02, 1.02)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Paired evaluation suite size $n$ (log scale)")
    ax.set_ylabel("Neutral edits certified PATCH")
    _style_axes(ax)
    ax.legend(loc="center left", bbox_to_anchor=(0.0, 0.47), fontsize=6.5, frameon=False, handlelength=1.6)
    fig.tight_layout()
    path_a = fig_dir / "fig5-rq3-power-curves.png"
    fig.savefig(path_a, facecolor="white")
    plt.close(fig)
    paths.append(path_a)

    # Figure B: share of runs that ship a real regression (delta = -2 tau_m) vs n, by policy
    fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=300)
    names = {"naive": "Point estimate", "ci_only": "Wald CI, no gate", "promptsemver": "PromptSemVer"}
    ns = [n for n in N_GRID if n <= 1000]
    for i, policy in enumerate(names):
        ys = []
        for n in ns:
            r = lookup(cells, tau_p=0.02, p_disc=0.10, scenario="double_margin", n=n)["rates"][policy]
            ys.append(r["PATCH"] + r["MINOR"])
        ax.plot(ns, ys, color=CATEGORICAL[policy], linewidth=1.6, marker=MARKERS[i], markersize=3.5,
                markeredgecolor="white", markeredgewidth=0.6, label=names[policy], zorder=3)
    ax.set_xscale("log")
    ax.set_xticks(ns, [f"{n:,}" for n in ns])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.tick_params(axis="x", labelsize=6.5)
    ax.set_ylim(-0.01, None)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Paired evaluation suite size $n$ (log scale)")
    ax.set_ylabel("Runs that ship a real 6-point regression")
    _style_axes(ax)
    ax.legend(loc="upper right", fontsize=6.5, frameon=False, handlelength=1.6)
    fig.tight_layout()
    path_b = fig_dir / "fig6-rq3-unsafe-shipping.png"
    fig.savefig(path_b, facecolor="white")
    plt.close(fig)
    paths.append(path_b)
    return paths


def _num(n: int) -> str:
    return f"{n:,}".replace(",", "{,}")


def _pct(x: float, digits: int = 0) -> str:
    return rf"{100 * x:.{digits}f}\%"


def render_requirements_table() -> str:
    """Paper Table 3 recomputed with the final (two-sided) power gate."""
    taus = [0.01, 0.02, 0.03, 0.05]
    rows = [(0.0023, "(measured)"), (0.05, ""), (0.10, ""), (0.15, ""), (0.20, "")]
    body = []
    for p, note in rows:
        cells = " & ".join(_num(required_n_equivalence(t, p)) for t in taus)
        body.append(rf"\textbf{{{p:g}}}{(' ' + note) if note else ''} & {cells} \\")
    return "\n".join([
        r"% Auto-generated by promptsemver_experimentation/simulation.py. Do not edit by hand.",
        r"\begin{table}[!htbp]",
        r"\centering",
        r"\small",
        (r"\caption{\textsc{Minimum Suite Sizes ($n_{\text{needed}}$, eq.~14 with $z_{1-\beta/2}$) "
         r"Across Discordance and Margins (80\% Power)}}"),
        r"\label{tab:power_gate_requirements}",
        r"\begin{tabularx}{\columnwidth}{lCCCC}",
        r"\toprule",
        r"\textbf{Discordance $p_{\text{eff}}$} & \textbf{$\tau = 1\%$} & \textbf{$\tau = 2\%$} & "
        r"\textbf{$\tau = 3\%$} & \textbf{$\tau = 5\%$} \\",
        r"\midrule",
        *body,
        r"\bottomrule",
        r"\end{tabularx}",
        r"\end{table}",
        "",
    ])


def render_macros(results: Dict, iterations: int) -> str:
    """LaTeX macros carrying every simulated number the manuscript text quotes."""
    claims, cells = results["paper_claims"], results["cells"]
    cal = {round(r["p_disc"], 4): r for r in results["gate_calibration"]}
    wald_small = lookup(cells, tau_p=0.02, p_disc=0.05, scenario="margin", n=50)["rates"]
    ship = claims["naive_unsafe_ship_rate_n100"]
    minor = claims["neutral_edit_labelled_minor_n100"]
    gate = claims["power_at_paper_n_needed_2041"]
    ratios = [r["n80_gated_ratio"] for r in results["gate_calibration"] if r["n80_gated_ratio"]]
    values = {
        "Cells": _num(len(cells)),
        "Iter": _num(iterations),
        "CalIter": _num(10_000),
        "NaiveShip": _pct(ship["naive_ships"]),
        "PsvShip": _pct(ship["promptsemver_ships"]),
        "DraftMinor": _pct(minor["draft_rule_minor_rate"]),
        "FinalMinor": _pct(minor["final_rule_minor_rate"]),
        "PowerDraft": f"{gate['simulated_power_ci_rule']:.2f}",
        "PowerFinal": f"{gate['corrected_simulated_power_ci_rule']:.2f}",
        "PowerGatedAtNeed": f"{cal[0.104]['power_gated_corrected']:.2f}",
        "NPaper": _num(gate["n"]),
        "NFinal": _num(gate["corrected_n"]),
        "NGated": _num(gate["corrected_n_for_80pct_with_gate"]),
        "HeadroomMin": _pct(min(ratios) - 1),
        "HeadroomMax": _pct(max(ratios) - 1),
        "PowerHundred": _pct(claims["power_at_n100_pfloor_0104"]["simulated_power"]),
        "WaldTypeI": _pct(wald_small["ci_only"]["PATCH"] + wald_small["ci_only"]["MINOR"], 1),
        "PsvTypeI": _pct(wald_small["promptsemver"]["PATCH"] + wald_small["promptsemver"]["MINOR"], 1),
    }
    lines = [r"% Auto-generated by promptsemver_experimentation/simulation.py. Do not edit by hand."]
    lines += [rf"\newcommand{{\psvSim{k}}}{{{v}}}" for k, v in values.items()]
    return "\n".join(lines) + "\n"


def run(iterations: int = 1000, out_dir: Path = OUT_DIR, fig_dir: Path = FIG_DIR, log=print) -> Dict:
    t0 = time.perf_counter()
    grid = run_grid(iterations, log=log)
    calibration = gate_calibration()
    claims = paper_claims(grid, calibration)
    results = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "settings": {"iterations": iterations, "acc_old": ACC_OLD, "p_floor": P_FLOOR, "tau_m_ratio": TAU_M_RATIO,
                     "n_grid": N_GRID, "tau_grid": TAU_GRID, "p_disc_grid": P_DISC_GRID, "policies": POLICIES},
        "paper_claims": claims,
        "gate_calibration": calibration,
        **grid,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rq3_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (out_dir / "table_rq3_gate_calibration.tex").write_text(render_calibration_table(calibration), encoding="utf-8")
    (out_dir / "table_rq3_policies.tex").write_text(render_unsafe_table(grid), encoding="utf-8")
    (out_dir / "table_power_gate_requirements.tex").write_text(render_requirements_table(), encoding="utf-8")
    (out_dir / "macros_rq3.tex").write_text(render_macros(results, iterations), encoding="utf-8")
    figures = plot_figures(grid, fig_dir)
    log(f"[rq3] wrote {out_dir} (json + 2 tables) and figures {[p.name for p in figures]} "
        f"in {time.perf_counter() - t0:.1f}s")
    for key, claim in claims.items():
        log(f"[rq3] {key}: {json.dumps({k: v for k, v in claim.items() if k != 'claim'})}")
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="RQ3 Monte Carlo study of the PromptSemVer power gate")
    parser.add_argument("--iterations", type=int, default=1000)
    args = parser.parse_args(argv)
    run(args.iterations)
    return 0


if __name__ == "__main__":
    sys.exit(main())
