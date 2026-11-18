"""
Offline tests for the PromptSemVer experimentation package. No API calls: the
chain test uses a fake Claude client.
"""
import json
import random
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace

from promptsemver_experimentation.abi import PromptABI, abi_compatible, labels_expanded
from promptsemver_experimentation.chain import render_latex_table, run_chain
from promptsemver_experimentation.config import Settings, parse_env_file
from promptsemver_experimentation.dataset import HARD_TECHNIQUES, LABEL_SHARES, build_specs, is_correct
from promptsemver_experimentation.prompts_loader import load_chain
from promptsemver_experimentation.stats import (
    PairedTable, certify, newcombe_ci, promotion_gate, replicate_discordance, required_n, wald_ci)


def _abi(labels, inputs=None, window=8000, modalities=("text",)):
    return PromptABI.from_dict({
        "inputs": inputs or {"ticket_text": {"type": "str", "required": True}},
        "output_labels": labels,
        "constraints": {"min_context_window": window, "modalities": list(modalities)},
    })


class TestPromptABI(unittest.TestCase):
    def test_chain_edits(self):
        chain = load_chain()
        base = chain["baseline"]
        verdicts = {e.id: abi_compatible(base.abi, e.abi)[0] for e in chain["edits"]}
        self.assertEqual(verdicts, {"E1": False, "E2": True, "E3": True, "E4": True})
        e1 = next(e for e in chain["edits"] if e.id == "E1")
        self.assertIn("Rule 2", abi_compatible(base.abi, e1.abi)[1][0])
        e3 = next(e for e in chain["edits"] if e.id == "E3")
        self.assertTrue(labels_expanded(base.abi, e3.abi))

    def test_rules_1_and_4(self):
        old = _abi(["a", "b"])
        new_required = _abi(["a", "b"], inputs={"ticket_text": {"type": "str", "required": True},
                                                 "lang": {"type": "str", "required": True}})
        self.assertFalse(abi_compatible(old, new_required)[0])
        new_optional = _abi(["a", "b"], inputs={"ticket_text": {"type": "str", "required": True},
                                                 "lang": {"type": "str", "required": False}})
        self.assertTrue(abi_compatible(old, new_optional)[0])
        self.assertFalse(abi_compatible(old, _abi(["a", "b"], window=16000))[0])
        self.assertFalse(abi_compatible(_abi(["a"], modalities=("text", "image")), _abi(["a"]))[0])

    def test_digest_is_canonical(self):
        base = load_chain()["baseline"]
        crlf = base.__class__(**{**base.__dict__, "system": base.system.replace("\n", "\r\n")})
        self.assertEqual(base.digest, crlf.digest)
        digests = {e.digest for e in load_chain()["edits"]} | {base.digest}
        self.assertEqual(len(digests), 5)


class TestStatistics(unittest.TestCase):
    def test_power_gate_matches_paper_table(self):
        self.assertEqual(required_n(0.02, 0.104), 2041)
        self.assertEqual(required_n(0.02, 0.10), 1963)
        self.assertEqual(required_n(0.01, 0.05), 3925)
        self.assertEqual(required_n(0.05, 0.20), 628)

    def test_wald_and_newcombe(self):
        t = PairedTable(a=2300, b=150, c=160, d=390)
        lo, hi = wald_ci(t)
        self.assertAlmostEqual((lo + hi) / 2, t.diff, places=9)
        nlo, nhi = newcombe_ci(t)
        self.assertLess(nlo, t.diff)
        self.assertGreater(nhi, t.diff)
        self.assertAlmostEqual(nlo, lo, delta=0.003)

    def test_verdicts(self):
        tp, tm, floor = 0.02, 0.03, 0.10
        major = certify(PairedTable(2000, 50, 330, 620), floor, tp, tm, False)
        self.assertEqual(major.verdict, "MAJOR")
        under = certify(PairedTable(75, 6, 5, 14), floor, tp, tm, False)
        self.assertEqual(under.verdict, "NOT CERTIFIED")
        patch = certify(PairedTable(2400, 150, 152, 298), floor, tp, tm, False)
        self.assertEqual(patch.verdict, "PATCH")
        minor = certify(PairedTable(2400, 150, 152, 298), floor, tp, tm, True)
        self.assertEqual(minor.verdict, "MINOR")
        gain = certify(PairedTable(3800, 430, 200, 570), floor, tp, tm, False)
        self.assertEqual(gain.verdict, "MINOR")
        self.assertGreater(gain.ci_lo, 0)
        gap2 = certify(PairedTable(2400, 140, 180, 280), floor, tp, tm, False)
        self.assertTrue(-tm <= gap2.ci_lo < -tp and gap2.ci_hi <= tp)
        self.assertEqual(gap2.verdict, "NOT CERTIFIED")
        self.assertIn("neither", gap2.basis)

    def test_final_rules(self):
        from promptsemver_experimentation.stats import required_n_equivalence
        # Neutral edit, no disagreements, n=100: the draft rule (CI_hi > tau_p) called this MINOR.
        neutral = certify(PairedTable(85, 0, 0, 15), 0.0023, 0.02, 0.03, False)
        self.assertTrue(neutral.ci_hi > 0.02 and neutral.ci_lo >= -0.03)
        self.assertEqual(neutral.verdict, "NOT CERTIFIED")
        # Label expansion still certifies MINOR without a demonstrated gain.
        self.assertEqual(certify(PairedTable(2400, 150, 152, 298), 0.10, 0.02, 0.03, True).verdict, "MINOR")
        # The gate uses the two-sided z.
        self.assertEqual(certify(PairedTable(2400, 150, 152, 298), 0.10, 0.02, 0.03, False).n_needed,
                         required_n_equivalence(0.02, 302 / 3000))

    def test_small_discordance_uses_newcombe(self):
        c = certify(PairedTable(90, 3, 2, 5), 0.0, 0.02, 0.03, False)
        self.assertEqual(c.ci_method, "newcombe")

    def test_gate_and_replicates(self):
        self.assertFalse(promotion_gate("patch", "MAJOR")["allowed"])
        self.assertFalse(promotion_gate("minor", "NOT CERTIFIED")["allowed"])
        self.assertTrue(promotion_gate("minor", "PATCH")["allowed"])
        self.assertAlmostEqual(replicate_discordance(["a", "b", "c", "a"], ["a", "c", "c", "a"]), 0.25)


class TestDatasetAndConfig(unittest.TestCase):
    def test_scoring_fallback(self):
        v1 = ["escalate", "ignore", "refund"]
        self.assertEqual(is_correct("escalate", "billing", v1), 1)
        self.assertEqual(is_correct("billing", "billing", v1 + ["billing"]), 1)
        self.assertEqual(is_correct("escalate", "billing", v1 + ["billing"]), 0)
        self.assertEqual(is_correct(None, "refund", v1), 0)

    def test_specs_quotas(self):
        specs = build_specs(3000, seed=11)
        counts = {k: sum(1 for s in specs if s["label"] == k) for k in LABEL_SHARES}
        self.assertEqual(counts, {k: round(3000 * v) for k, v in LABEL_SHARES.items()})
        self.assertEqual(specs, build_specs(3000, seed=11))
        self.assertTrue(all(s["technique"] is None for s in specs))

    def test_hard_specs(self):
        hard = build_specs(3000, seed=11, variant="hard")
        counts = {k: sum(1 for s in hard if s["label"] == k) for k in LABEL_SHARES}
        self.assertEqual(counts, {k: round(3000 * v) for k, v in LABEL_SHARES.items()})
        self.assertTrue(all(s["difficulty"] == "hard" and s["technique"] in HARD_TECHNIQUES and s["near"]
                            for s in hard))
        self.assertEqual({s["technique"] for s in hard}, set(HARD_TECHNIQUES))
        self.assertNotEqual([s["label"] for s in hard], [s["label"] for s in build_specs(3000, seed=11)])

    def test_env_parser(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text('A="x y"\nB=2  # note\n# C=3\nexport D=4\n', encoding="utf-8")
            self.assertEqual(parse_env_file(p), {"A": "x y", "B": "2", "D": "4"})


class FakeClaude:
    """Deterministic stand-in for anthropic.Anthropic: accuracy depends on the prompt."""

    def __init__(self, gold_by_text):
        self.gold_by_text = gold_by_text
        self.calls = 0
        self.messages = self
        self._seen = {}

    def create(self, **params):
        self.calls += 1
        system, text = params["system"], params["messages"][0]["content"].split("\n", 1)[1].strip()
        labels = params["output_config"]["format"]["schema"]["properties"]["label"]["enum"]
        gold = self.gold_by_text[text]
        key = (system, text)
        rep = self._seen[key] = self._seen.get(key, 0) + 1
        rng = random.Random(zlib.crc32(f"{system}|{text}|{rep}".encode()))
        if "silently" in system or "general questions" in system:  # E4: billing falls to ignore
            pred = "ignore" if gold == "billing" else gold
        elif gold in labels:
            pred = gold
        else:
            pred = "escalate"
        if rng.random() < 0.08:
            pred = rng.choice(labels)
        body = json.dumps({"label": pred})
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=body)],
                               usage=SimpleNamespace(input_tokens=500, output_tokens=40))


class TestChainOffline(unittest.TestCase):
    def test_chain_with_fake_client(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            specs = build_specs(300, seed=3)
            tickets = [{"id": f"T{i:04d}", "text": f"ticket {i} about {s['domain']}", "label": s["label"]}
                       for i, s in enumerate(specs, 1)]
            data = d / "tickets.jsonl"
            data.write_text("\n".join(json.dumps(t) for t in tickets) + "\n", encoding="utf-8")
            settings = Settings(api_key="fake", base_url="https://api.anthropic.com", model="claude-haiku-5-5",
                                effort="low", suite_size=300, seed=11, use_batch=False, max_spend_usd=1.0)
            fake = FakeClaude({t["text"]: t["label"] for t in tickets})
            res = run_chain(settings, client=fake, dataset_path=data, out_dir=d / "out",
                            store_dir=d / "pred", log=lambda *_: None)
            self.assertEqual(fake.calls, 300 * 5)  # baseline x2 + E2, E3, E4; E1 needs no calls
            by_id = {e["id"]: e for e in res["edits"]}
            self.assertEqual(by_id["E1"]["final_verdict"], "MAJOR")
            self.assertEqual(by_id["E1"]["model_calls"], 0)
            self.assertFalse(by_id["E1"]["promotion_gate"]["allowed"])
            self.assertEqual([c["n"] for c in by_id["E2"]["certifications"]], [100, 300])
            self.assertLess(by_id["E4"]["certifications"][-1]["diff"], 0)
            self.assertGreater(res["baseline"]["p_floor"], 0)
            self.assertTrue((d / "out" / "chain_results.json").exists())
            tex = (d / "out" / "table_chain_results.tex").read_text(encoding="utf-8")
            self.assertIn(r"\label{tab:benchmark_poc_results}", tex)
            self.assertIn(r"\textbf{A/A}", tex)

            # Second run: everything comes from the cache, no new calls.
            run_chain(settings, client=fake, dataset_path=data, out_dir=d / "out",
                      store_dir=d / "pred", log=lambda *_: None)
            self.assertEqual(fake.calls, 300 * 5)

            dry = run_chain(settings, client=fake, dataset_path=data, out_dir=d / "out",
                            store_dir=d / "pred2", dry_run=True, log=lambda *_: None)
            self.assertEqual(dry["uncached_calls"], 300 * 5)
            self.assertEqual(fake.calls, 300 * 5)


class TestRQ3Simulation(unittest.TestCase):
    def test_vectorised_verdicts_match_certify(self):
        import numpy as np
        from promptsemver_experimentation.simulation import VERDICTS, cell_probs, verdicts
        rng = np.random.default_rng(5)
        for n, p, d, tp in [(60, 0.02, 0.0, 0.02), (400, 0.10, -0.03, 0.02), (3000, 0.0023, 0.0, 0.02),
                            (2000, 0.25, 0.04, 0.05), (150, 0.05, -0.05, 0.01)]:
            counts = rng.multinomial(n, cell_probs(p, d), size=40)
            tm = round(1.5 * tp, 6)
            got = verdicts(counts, tp, tm, "promptsemver", p_floor=0.0023)
            for row, code in zip(counts, got):
                ref = certify(PairedTable(*map(int, row)), 0.0023, tp, tm, False).verdict
                self.assertEqual(ref, VERDICTS[code])

    def test_formula_calibration(self):
        from promptsemver_experimentation.simulation import gate_calibration
        from promptsemver_experimentation.stats import required_n_equivalence
        self.assertEqual(required_n_equivalence(0.02, 0.104), 2732)
        rows = {round(r["p_disc"], 3): r for r in gate_calibration(iterations=3000)}
        self.assertAlmostEqual(rows[0.104]["power_ci_paper"], 0.60, delta=0.05)
        self.assertAlmostEqual(rows[0.104]["power_ci_corrected"], 0.80, delta=0.05)

    def test_grid_and_claims(self):
        from promptsemver_experimentation.simulation import gate_calibration, paper_claims, run_grid
        grid = run_grid(iterations=200, log=lambda *_: None)
        claims = paper_claims(grid, gate_calibration(iterations=500))
        unsafe = claims["naive_unsafe_ship_rate_n100"]
        self.assertGreater(unsafe["naive_ships"], 0.1)
        self.assertLess(unsafe["promptsemver_ships"], 0.02)
        self.assertGreater(claims["neutral_edit_labelled_minor_n100"]["draft_rule_minor_rate"], 0.5)
        self.assertEqual(claims["neutral_edit_labelled_minor_n100"]["final_rule_minor_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
