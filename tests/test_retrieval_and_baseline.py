import unittest
from archon_experimentation.retrieval_and_baseline import (
    run_retrieval_soundness_benchmark,
    run_baseline_comparison,
    run_delta_semver_certification_check,
    run_multimodal_governance_check,
)


class TestRetrievalAndBaseline(unittest.TestCase):
    def test_mixed_state_retrieval_soundness(self):
        res = run_retrieval_soundness_benchmark(num_queries=100, num_chunks=200)
        self.assertEqual(res["archon_leak_rate_pct"], 0.0)
        self.assertGreater(res["ungated_leak_rate_pct"], 0.0)

    def test_baseline_comparison_structure(self):
        comp = run_baseline_comparison(ttl_seconds=30.0)
        self.assertFalse(comp["baseline_tag_registry"]["egress_circuit_breaker"])
        self.assertTrue(comp["archon"]["egress_circuit_breaker"])
        self.assertEqual(comp["baseline_tag_registry"]["drifted_requests_served"], 900)
        self.assertEqual(comp["archon"]["drifted_requests_served"], 4)

    def test_delta_semver_certification(self):
        res = run_delta_semver_certification_check()
        self.assertEqual(res["valid_minor"]["verdict"], "MINOR")
        self.assertTrue(res["valid_minor"]["gate_allowed"])
        self.assertEqual(res["regressive_candidate"]["verdict"], "MAJOR")
        self.assertFalse(res["regressive_candidate"]["gate_allowed"])

    def test_multimodal_governance(self):
        res = run_multimodal_governance_check()
        self.assertTrue(res["digest_changed_on_multimodal_mutation"])
        self.assertTrue(res["abi_blocked_dropped_multimodal_field"])


if __name__ == "__main__":
    unittest.main()
