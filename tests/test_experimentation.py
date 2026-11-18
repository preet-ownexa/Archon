"""
Unit & Integration Tests for Archon Experimentation Core Engine.
"""
import unittest
from pathlib import Path

from archon_experimentation.models import (
    ApprovalSignature,
    EvaluationScorecard,
    GovernedPromptArtifact,
    LifecycleState,
    PromptABI,
    TransitionRequest,
)
from archon_experimentation.artifact_plane import ArtifactPlane
from archon_experimentation.policy_plane import PolicyDecisionPoint
from archon_experimentation.lifecycle_machine import LifecycleStateMachine
from archon_experimentation.serving_plane import (
    EdgeProxyCache,
    ModelServingGateway,
    RevocationBus,
    SimulatedLLMProvider,
)
from archon_experimentation.audit_plane import AuditLedger
from archon_experimentation.test_case_underwriting import UnderwritingTestCaseRunner


class TestArchonExperimentation(unittest.TestCase):

    def setUp(self):
        self.runner = UnderwritingTestCaseRunner()

    def test_artifact_digest_immutability(self):
        v120_path = "manifests/enterprise-underwriting-evaluator-v1.2.0.yaml"
        art = ArtifactPlane.load_manifest_from_yaml(v120_path)
        digest = art.compute_digest()
        self.assertTrue(digest.startswith("sha256:"))
        # Digest must be deterministic
        self.assertEqual(digest, art.compute_digest())

    def test_static_abi_compatibility(self):
        v110 = ArtifactPlane.load_manifest_from_yaml("manifests/enterprise-underwriting-evaluator-v1.1.0.yaml")
        v120 = ArtifactPlane.load_manifest_from_yaml("manifests/enterprise-underwriting-evaluator-v1.2.0.yaml")
        compat, reasons = ArtifactPlane.check_static_abi_compatibility(v110.prompt_abi, v120.prompt_abi)
        self.assertTrue(compat, f"Expected ABI compatibility, got violations: {reasons}")

    def test_static_abi_breaking_change_detection(self):
        v110 = ArtifactPlane.load_manifest_from_yaml("manifests/enterprise-underwriting-evaluator-v1.1.0.yaml")
        # Narrow inputs: remove required 'credit_score'
        broken_inputs = dict(v110.prompt_abi.input_schema)
        broken_inputs["properties"] = {k: v for k, v in broken_inputs["properties"].items() if k != "credit_score"}
        broken_inputs["required"] = [r for r in broken_inputs["required"] if r != "credit_score"]
        broken_abi = PromptABI(
            system_instruction=v110.prompt_abi.system_instruction,
            input_schema=broken_inputs,
            output_schema=v110.prompt_abi.output_schema,
        )
        compat, reasons = ArtifactPlane.check_static_abi_compatibility(v110.prompt_abi, broken_abi)
        self.assertFalse(compat)
        self.assertTrue(any("credit_score" in r for r in reasons))

    def test_pdp_promotion_gate_rejection_on_low_accuracy(self):
        pdp = PolicyDecisionPoint()
        sc_low = EvaluationScorecard(
            task_accuracy=0.88,       # Below 0.92
            behavioral_drift=0.03,
            sample_size=1200,
            safety_score=0.995,
            pii_leakage_rate=0.0,
        )
        approvals = [
            ApprovalSignature(approver_id="usr1", role="LeadAIArchitect"),
            ApprovalSignature(approver_id="usr2", role="SecurityAuditor"),
        ]
        v120 = ArtifactPlane.load_manifest_from_yaml("manifests/enterprise-underwriting-evaluator-v1.2.0.yaml")
        req = TransitionRequest(
            action="PromoteToProduction",
            target_state="Production",
            current_state="Staged",
            author="author_1",
            eval_scorecard=sc_low,
            approvals=approvals,
            pbom=v120.pbom,
        )
        allowed, reason, details = pdp.evaluate_promotion_to_production(req)
        self.assertFalse(allowed)
        self.assertIn("accuracy", reason)

    def test_pdp_promotion_gate_separation_of_duties(self):
        pdp = PolicyDecisionPoint()
        sc = EvaluationScorecard(
            task_accuracy=0.95,
            behavioral_drift=0.01,
            sample_size=1500,
            safety_score=1.0,
            pii_leakage_rate=0.0,
        )
        # Author attempting to self-approve
        approvals = [
            ApprovalSignature(approver_id="author_bob", role="LeadAIArchitect"),
            ApprovalSignature(approver_id="usr_audit", role="SecurityAuditor"),
        ]
        v120 = ArtifactPlane.load_manifest_from_yaml("manifests/enterprise-underwriting-evaluator-v1.2.0.yaml")
        req = TransitionRequest(
            action="PromoteToProduction",
            target_state="Production",
            current_state="Staged",
            author="author_bob",
            eval_scorecard=sc,
            approvals=approvals,
            pbom=v120.pbom,
        )
        allowed, reason, details = pdp.evaluate_promotion_to_production(req)
        self.assertFalse(allowed)
        self.assertIn("Separation of Duties", reason)

    def test_end_to_end_test_case_execution(self):
        results = self.runner.run_complete_experiment()
        self.assertEqual(results["status"], "SUCCESS")
        metrics = results["benchmark_metrics"]
        self.assertTrue(metrics["revocation_liveness_slo_satisfied"])
        self.assertLess(metrics["revocation_latency_delta_revoke_ms"], 1000.0)
        self.assertTrue(metrics["ledger_integrity_verified"])


if __name__ == "__main__":
    unittest.main()
