"""
PromptSemVer proof of concept (self-contained, standard library only).

What it demonstrates:
  Part A  - PromptABI compatibility check (decidable, no model calls)
  Part B  - behavioural certification: paired non-inferiority test + power gate
  Model   - a SIMULATED model so the pipeline runs offline. Swap `run_model`
            for a real LLM call to use it on real prompts.
The simulation shows the MACHINERY works. It is not evidence about real LLMs.
"""
from __future__ import annotations
import math, random, zlib
from dataclasses import dataclass, field

# ---------------------------------------------------------------- Part A: ABI
@dataclass(frozen=True)
class ABI:
    inputs: dict            # name -> (type, required)
    output_labels: frozenset
    tools: frozenset = frozenset()

def abi_compatible(old: ABI, new: ABI):
    """Return (ok, reasons). Contravariant on inputs, covariant on outputs."""
    why = []
    for name, (typ, req) in old.inputs.items():          # old callers must still work
        if name not in new.inputs:
            why.append(f"input '{name}' removed")
        elif new.inputs[name][0] != typ:
            why.append(f"input '{name}' type {typ} -> {new.inputs[name][0]}")
    for name, (typ, req) in new.inputs.items():          # new required inputs break old callers
        if name not in old.inputs and req:
            why.append(f"new required input '{name}'")
    lost = old.output_labels - new.output_labels          # outputs old consumers expect
    if lost:
        why.append(f"output labels removed/renamed: {sorted(lost)}")
    if not old.tools <= new.tools:
        why.append(f"tools removed: {sorted(old.tools - new.tools)}")
    return (len(why) == 0, why)

# --------------------------------------------------- simulated model (swap me)
@dataclass
class PromptVersion:
    name: str
    abi: ABI
    skill: float            # latent quality under the simulated model
    rewrite_noise: float    # how much the edit reshuffles WHICH cases succeed

def run_model(pv: PromptVersion, case_difficulty: list, seed: int):
    """Return list[0/1] pass per case. Same seed = same run (replicable)."""
    rng = random.Random(seed)
    out = []
    for i, d in enumerate(case_difficulty):
        # version-specific, case-specific shuffle (fixed per version) + run noise
        gamma = random.Random(zlib.crc32(f'{pv.name}:{i}'.encode())).gauss(0, pv.rewrite_noise)
        eps = rng.gauss(0, 0.35)
        out.append(1 if (pv.skill + gamma + eps - d) > 0 else 0)
    return out

# ------------------------------------------------------------ Part B: statistics
Z975 = 1.959964

def paired_diff_ci(old, new):
    n = len(old)
    b = sum(1 for o, w in zip(old, new) if w == 1 and o == 0)   # new right, old wrong
    c = sum(1 for o, w in zip(old, new) if w == 0 and o == 1)   # old right, new wrong
    d = (b - c) / n
    var = ((b + c) - (b - c) ** 2 / n) / n ** 2
    se = math.sqrt(max(var, 1e-12))
    return d, d - Z975 * se, d + Z975 * se, (b + c) / n          # diff, lo, hi, discordance

def required_n(tau, p_disc, power=0.80):
    """n so a true difference of 0 yields a CI inside +/-tau with given power."""
    z_b = {0.80: 0.8416, 0.90: 1.2816}[power]
    return math.ceil(((Z975 + z_b) ** 2) * p_disc / tau ** 2)

def certify(old: PromptVersion, new: PromptVersion, difficulty, tau_p=0.02, tau_m=0.03,
            noise_floor_disc=None, seed=11):
    ok, why = abi_compatible(old.abi, new.abi)
    if not ok:
        return dict(verdict="MAJOR", basis="ABI incompatible", detail=why, n=0)
    a = run_model(old, difficulty, seed)
    b = run_model(new, difficulty, seed + 1)
    d, lo, hi, disc = paired_diff_ci(a, b)
    n = len(difficulty)
    need = required_n(tau_p, max(disc, noise_floor_disc or 0))
    res = dict(n=n, diff=d, ci=(lo, hi), disc=disc, n_needed_for_patch=need)
    if hi < -tau_m:
        res.update(verdict="MAJOR", basis="regression demonstrated (CI entirely below -tau_m)")
    elif lo < -tau_m:
        res.update(verdict="NOT CERTIFIED",
                   basis=f"CI too wide to rule out a regression; need n>={need}")
    elif -tau_p <= lo and hi <= tau_p:
        res.update(verdict="PATCH", basis="CI inside +/- tau_p, no regression")
    else:
        res.update(verdict="MINOR", basis="non-inferior at tau_m; improvement allowed")
    return res

# ------------------------------------------------------------------- demo
def main():
    rng = random.Random(7)
    difficulty = [rng.gauss(0, 1) for _ in range(3000)]
    base_abi = ABI({"ticket_text": ("str", True)}, frozenset({"refund", "escalate", "ignore"}))
    v1 = PromptVersion("v1.0.0", base_abi, skill=0.9, rewrite_noise=0.0)

    # noise floor: same prompt, two runs
    r1, r2 = run_model(v1, difficulty[:1000], 101), run_model(v1, difficulty[:1000], 202)
    _, _, _, floor = paired_diff_ci(r1, r2)
    print(f"same-version replicate discordance (noise floor): {floor:.3f}\n")

    edits = {
      "E1 rename label escalate->escalation":
         PromptVersion("e1", ABI(base_abi.inputs, frozenset({"refund","escalation","ignore"})), 0.9, 0.2),
      "E2 reword one sentence":
         PromptVersion("e2", base_abi, 0.9, 0.25),
      "E3 add billing label + better examples":
         PromptVersion("e3", ABI(base_abi.inputs, base_abi.output_labels | {"billing"}), 1.05, 0.25),
      "E4 reword that hurts quality":
         PromptVersion("e4", base_abi, 0.62, 0.25),
    }
    print(f"{'edit':42s} {'n':>5s} {'verdict':>9s}  detail")
    for name, nv in edits.items():
        for n in (100, 3000):
            r = certify(v1, nv, difficulty[:n], noise_floor_disc=floor)
            if r["basis"] == "ABI incompatible":
                detail = r["detail"][0]
            elif "diff" in r:
                detail = (f"diff {r['diff']:+.3f} CI [{r['ci'][0]:+.3f},{r['ci'][1]:+.3f}] "
                          f"| {r['basis']}")
            else:
                detail = r["basis"]
            print(f"{name:42s} {n:5d} {r['verdict']:>9s}  {detail}")
            if r["basis"] == "ABI incompatible":
                break
    print("\nrequired suite size to certify a PATCH (tau=0.02, power 0.80):")
    for disc in (0.05, 0.10, 0.20):
        print(f"  discordance {disc:.2f} -> n >= {required_n(0.02, disc)}")
if __name__ == "__main__":
    main()
