"""
Part B: paired non-inferiority statistics, the power gate and the four-way verdict
(paper Sections 4.3-5).
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence

Z_975 = 1.959964
Z_POWER = {0.80: 0.841621, 0.90: 1.281552}
WALD_MIN_DISCORDANT = 20  # below this, Wald undercovers (Fagerland et al. 2014)


@dataclass(frozen=True)
class PairedTable:
    """2x2 paired contingency table, new prompt vs old prompt on identical cases."""

    a: int  # both correct
    b: int  # new correct, old wrong (gain)
    c: int  # old correct, new wrong (regression)
    d: int  # both wrong

    @property
    def n(self) -> int:
        return self.a + self.b + self.c + self.d

    @property
    def diff(self) -> float:
        return (self.b - self.c) / self.n

    @property
    def p_disc(self) -> float:
        return (self.b + self.c) / self.n

    @property
    def acc_old(self) -> float:
        return (self.a + self.c) / self.n

    @property
    def acc_new(self) -> float:
        return (self.a + self.b) / self.n


def paired_table(old_correct: Sequence[int], new_correct: Sequence[int]) -> PairedTable:
    if len(old_correct) != len(new_correct) or not old_correct:
        raise ValueError("paired outcomes must be non-empty and the same length")
    a = b = c = d = 0
    for o, w in zip(old_correct, new_correct):
        if o and w:
            a += 1
        elif w:
            b += 1
        elif o:
            c += 1
        else:
            d += 1
    return PairedTable(a, b, c, d)


def wald_ci(t: PairedTable, z: float = Z_975) -> tuple:
    """Paper eq. (9): SE = sqrt((b+c) - (b-c)^2/n) / n."""
    var = max((t.b + t.c) - (t.b - t.c) ** 2 / t.n, 0.0)
    se = math.sqrt(var) / t.n
    return (t.diff - z * se, t.diff + z * se)


def _wilson(x: int, n: int, z: float) -> tuple:
    denom = n + z * z
    centre = (x + z * z / 2) / denom
    half = z * math.sqrt(x * (n - x) / n + z * z / 4) / denom
    return (centre - half, centre + half)


def newcombe_ci(t: PairedTable, z: float = Z_975) -> tuple:
    """Newcombe (1998) hybrid score interval, method 10, for p_new - p_old."""
    n = t.n
    p_new, p_old = t.acc_new, t.acc_old
    l_new, u_new = _wilson(t.a + t.b, n, z)
    l_old, u_old = _wilson(t.a + t.c, n, z)
    denom = (t.a + t.b) * (t.c + t.d) * (t.a + t.c) * (t.b + t.d)
    phi = (t.a * t.d - t.b * t.c) / math.sqrt(denom) if denom > 0 else 0.0
    delta = p_new - p_old
    lower = delta - math.sqrt(max(
        (p_new - l_new) ** 2 - 2 * phi * (p_new - l_new) * (u_old - p_old) + (u_old - p_old) ** 2, 0.0))
    upper = delta + math.sqrt(max(
        (u_new - p_new) ** 2 - 2 * phi * (u_new - p_new) * (p_old - l_old) + (p_old - l_old) ** 2, 0.0))
    return (lower, upper)


def required_n(tau_p: float, p_eff: float, power: float = 0.80) -> int:
    """Power gate, paper eq. (14): n = ceil((z_{1-a/2} + z_{1-b})^2 * p_eff / tau_p^2)."""
    return math.ceil(((Z_975 + Z_POWER[power]) ** 2) * p_eff / tau_p ** 2)


# z_{1-b/2}: certifying PATCH needs the CI inside BOTH margins, so at a true difference
# of 0 the power is P(|Z| <= tau_p/SE - z_{1-a/2}); hitting 1-b needs z_{1-b/2}, not z_{1-b}.
Z_POWER_TWO_SIDED = {0.80: 1.281552, 0.90: 1.644854}


def required_n_equivalence(tau_p: float, p_eff: float, power: float = 0.80) -> int:
    """Corrected power gate for two-sided equivalence (validated by the RQ3 simulation)."""
    return math.ceil(((Z_975 + Z_POWER_TWO_SIDED[power]) ** 2) * p_eff / tau_p ** 2)


def replicate_discordance(run1: Sequence[Optional[str]], run2: Sequence[Optional[str]]) -> float:
    """Paper eq. (1): share of cases whose predicted label differs between two runs."""
    if len(run1) != len(run2) or not run1:
        raise ValueError("replicate runs must be non-empty and the same length")
    return sum(1 for x, y in zip(run1, run2) if x != y) / len(run1)


@dataclass
class Certification:
    verdict: str
    basis: str
    n: int
    diff: Optional[float] = None
    ci_lo: Optional[float] = None
    ci_hi: Optional[float] = None
    ci_method: Optional[str] = None
    wald_ci: Optional[List[float]] = None
    newcombe_ci: Optional[List[float]] = None
    p_disc: Optional[float] = None
    p_eff: Optional[float] = None
    n_needed: Optional[int] = None
    powered: Optional[bool] = None
    acc_old: Optional[float] = None
    acc_new: Optional[float] = None
    table: Optional[Dict[str, int]] = None

    def to_dict(self) -> Dict:
        return asdict(self)


def certify_abi_break(reasons: List[str]) -> Certification:
    return Certification(verdict="MAJOR", basis="Part A: " + "; ".join(reasons), n=0, n_needed=0)


def certify(t: PairedTable, p_floor: float, tau_p: float, tau_m: float,
            labels_expanded: bool, power: float = 0.80) -> Certification:
    """
    Four-way decision function (paper Section 4.4) on an ABI-compatible pair.

    Final rules, adopted after the RQ3 simulation (draft rules kept in simulation.py
    as policy "draft_rules" for comparison):
      * Power gate uses z_{1-b/2} (required_n_equivalence): PATCH needs the CI inside
        both margins, and the draft's z_{1-b} delivered ~60% power instead of 80%.
      * A behavioural MINOR needs a demonstrated gain (CI_lo > 0). The draft's
        CI_hi > tau_p labelled wide-interval neutral edits MINOR (75% at n=100).
        A label-set expansion with CI_lo >= -tau_m is still MINOR.
      * PATCH/MINOR need n >= n_needed; MAJOR may exit early (Tier 1), since a
        demonstrated regression needs no more evidence.
      * Anything left (non-inferior, but neither equivalent nor a demonstrated gain)
        is NOT CERTIFIED; the draft's four conditions did not cover it.
    """
    wald = wald_ci(t)
    newcombe = newcombe_ci(t)
    use_newcombe = (t.b + t.c) < WALD_MIN_DISCORDANT
    lo, hi = newcombe if use_newcombe else wald
    p_eff = max(t.p_disc, p_floor)
    need = required_n_equivalence(tau_p, p_eff, power)
    powered = t.n >= need

    if hi < -tau_m:
        verdict, basis = "MAJOR", f"regression demonstrated: CI_hi={hi:+.3f} < -tau_m"
    elif lo < -tau_m:
        verdict, basis = "NOT CERTIFIED", (
            f"CI_lo={lo:+.3f} < -tau_m: cannot rule out a regression"
            + ("" if powered else f"; underpowered (n={t.n} < n_needed={need})"))
    elif not powered:
        verdict, basis = "NOT CERTIFIED", f"power gate: n={t.n} < n_needed={need}"
    elif labels_expanded:
        verdict, basis = "MINOR", f"non-inferior (CI_lo={lo:+.3f} >= -tau_m) and label set expanded"
    elif -tau_p <= lo and hi <= tau_p:
        verdict, basis = "PATCH", f"CI [{lo:+.3f}, {hi:+.3f}] inside +/-tau_p"
    elif lo > 0:
        verdict, basis = "MINOR", f"demonstrated gain: CI_lo={lo:+.3f} > 0"
    else:
        verdict, basis = "NOT CERTIFIED", (
            f"non-inferior, but neither equivalence (CI [{lo:+.3f}, {hi:+.3f}] not inside +/-tau_p) "
            f"nor a gain (CI_lo <= 0) is shown")

    return Certification(
        verdict=verdict, basis=basis, n=t.n, diff=t.diff, ci_lo=lo, ci_hi=hi,
        ci_method="newcombe" if use_newcombe else "wald",
        wald_ci=list(wald), newcombe_ci=list(newcombe),
        p_disc=t.p_disc, p_eff=p_eff, n_needed=need, powered=powered,
        acc_old=t.acc_old, acc_new=t.acc_new,
        table={"a": t.a, "b": t.b, "c": t.c, "d": t.d},
    )


SEVERITY = {"PATCH": 0, "MINOR": 1, "MAJOR": 2}


def promotion_gate(declared_bump: str, verdict: str) -> Dict[str, object]:
    """Policy gate: block NOT CERTIFIED, and block a declared bump smaller than the verdict."""
    declared = declared_bump.upper()
    if verdict == "NOT CERTIFIED":
        return {"allowed": False, "reason": "verdict NOT CERTIFIED: run a powered suite first"}
    if SEVERITY[declared] < SEVERITY[verdict]:
        return {"allowed": False, "reason": f"declared {declared} understates certified {verdict}"}
    return {"allowed": True, "reason": f"declared {declared} covers certified {verdict}"}
