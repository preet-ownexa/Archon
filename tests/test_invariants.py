"""
Automated Test Suite for Archon Safety Invariants (I1-I9).
"""
import unittest

from archon_experimentation.test_case_underwriting import UnderwritingTestCaseRunner
from archon_experimentation.verify_invariants import InvariantVerifier


class TestArchonInvariants(unittest.TestCase):

    def setUp(self):
        self.runner = UnderwritingTestCaseRunner()
        self.runner.run_complete_experiment()
        self.verifier = InvariantVerifier(self.runner)

    def test_all_nine_invariants_pass(self):
        results = self.verifier.run_all_invariant_verifications()
        self.assertEqual(len(results), 9)
        for res in results:
            self.assertTrue(
                res["passed"],
                f"Invariant {res['invariant_id']} ({res['name']}) FAILED: {res.get('evidence')}"
            )


if __name__ == "__main__":
    unittest.main()
