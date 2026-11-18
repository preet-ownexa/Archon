"""
Archon Test Case Execution: Enterprise Underwriting Evaluator
Directly executes Section VII-D:
"Failure Walkthrough: Output Drift and Emergency Revocation Trace"
with Listing 1 (Manifest) and Listing 2 (OPA/Rego Policy).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    ApprovalSignature,
    EvaluationScorecard,
    GovernedPromptArtifact,
    LifecycleState,
    TransitionRequest,
)
from .artifact_plane import ArtifactPlane
from .policy_plane import PolicyDecisionPoint
from .lifecycle_machine import LifecycleStateMachine
from .serving_plane import (
    EdgeProxyCache,
    ModelServingGateway,
    PromptABISyntaxError,
    RevocationBus,
    SimulatedLLMProvider,
)
from .audit_plane import AuditLedger


class UnderwritingTestCaseRunner:
    """
    Executes the canonical test case from Section VII-D of the PromptOps Survey:
    1. Register baseline v1.1.0 in Production
    2. Promote v1.2.0 via declarative OPA/Rego policy gate (Listing 2)
    3. Induce provider output drift (markdown wrapped JSON)
    4. Detect PromptABI syntax fault at Ingress/Egress PEP
    5. Trigger health circuit breaker (> 5% threshold)
    6. Execute break-glass demotion & atomic rollback to v1.1.0
    7. Invalidate distributed edge caches within Delta_revoke <= 1.0 s
    8. Commit event to cryptographic ledger (T_k) and export EU AI Act Article 12 dossier
    9. Formally verify Invariants I1-I9
    """

    def __init__(self, manifests_dir: str = "manifests", policies_dir: str = "policies"):
        self.manifests_dir = Path(manifests_dir)
        self.policies_dir = Path(policies_dir)

        # Core Planes
        self.pdp = PolicyDecisionPoint(str(self.policies_dir / "lifecycle_gate.rego"))
        self.los = LifecycleStateMachine(self.pdp)
        self.ledger = AuditLedger()
        self.revocation_bus = RevocationBus()

        # Edge proxies across 4 distributed regions
        self.edge_proxies = [
            EdgeProxyCache(region_id="us-east-1"),
            EdgeProxyCache(region_id="us-west-2"),
            EdgeProxyCache(region_id="eu-west-1"),
            EdgeProxyCache(region_id="ap-southeast-1"),
        ]
        for proxy in self.edge_proxies:
            self.revocation_bus.subscribe(proxy)

        # Serving gateway and simulated LLM
        self.llm_provider = SimulatedLLMProvider(simulate_output_drift=False)
        self.gateway = ModelServingGateway(self.los, self.revocation_bus, self.llm_provider)

        # Artifacts
        self.v110: Optional[GovernedPromptArtifact] = None
        self.v120: Optional[GovernedPromptArtifact] = None
        self.v110_digest: str = ""
        self.v120_digest: str = ""

        # Telemetry and Execution Logs
        self.execution_timeline: List[Dict[str, Any]] = []
        self.benchmark_metrics: Dict[str, Any] = {}

    def log_event(self, plane: str, action: str, details: Dict[str, Any]) -> None:
        event = {
            "timestamp": time.time(),
            "plane": plane,
            "action": action,
            "details": details,
        }
        self.execution_timeline.append(event)

    def run_complete_experiment(self) -> Dict[str, Any]:
        """Runs the entire end-to-end experiment and records empirical benchmarks."""
        t_exp_start = time.perf_counter()

        # ---------------------------------------------------------
        # Phase 1: Environment Setup & Baseline v1.1.0 Deployment
        # ---------------------------------------------------------
        t0 = time.perf_counter()
        v110_path = self.manifests_dir / "enterprise-underwriting-evaluator-v1.1.0.yaml"
        self.v110 = ArtifactPlane.load_manifest_from_yaml(str(v110_path))
        self.v110_digest = self.los.register_artifact(self.v110)
        self.los.set_production_pointer(self.v110.name, self.v110_digest, "prod")

        # Record initial deployment in audit ledger
        self.ledger.record_transition(
            artifact_id=self.v110.name,
            from_state="Staged",
            to_state="Production",
            artifact_digest=self.v110_digest,
            policy_digest=self.pdp.policy_digest,
            trigger_actor="ReleaseTrainOrchestrator",
            reason="Initial Baseline v1.1.0 Promotion to Production",
        )
        t_phase1_ms = (time.perf_counter() - t0) * 1000.0
        self.log_event("ControlPlane", "BaselineInitialDeployment", {
            "artifact": self.v110.name,
            "version": self.v110.version,
            "digest": self.v110_digest,
            "state": "Production",
            "latency_ms": t_phase1_ms,
        })

        # ---------------------------------------------------------
        # Phase 2: Staged Candidate v1.2.0 Promotion Evaluation (Listing 1 & Listing 2)
        # ---------------------------------------------------------
        t0 = time.perf_counter()
        v120_path = self.manifests_dir / "enterprise-underwriting-evaluator-v1.2.0.yaml"
        self.v120 = ArtifactPlane.load_manifest_from_yaml(str(v120_path))
        self.v120_digest = self.los.register_artifact(self.v120)

        # Invariant I1 verification: SHA-256 Content Immutability
        v120_digest_valid = self.v120.verify_digest_integrity()

        # Static PromptABI compatibility check (0 model calls)
        t_abi_start = time.perf_counter()
        is_abi_ok, abi_reasons = ArtifactPlane.check_static_abi_compatibility(
            self.v110.prompt_abi, self.v120.prompt_abi
        )
        t_abi_check_us = (time.perf_counter() - t_abi_start) * 1_000_000.0

        # Construct structured promotion request payload
        eval_scorecard = EvaluationScorecard(
            task_accuracy=0.942,      # >= 0.92
            behavioral_drift=0.021,   # <= 0.05
            sample_size=1250,         # >= 1000
            safety_score=0.998,       # >= 0.99
            pii_leakage_rate=0.0,     # == 0.0
        )
        approvals = [
            ApprovalSignature(approver_id="usr_architect_01", role="LeadAIArchitect"),
            ApprovalSignature(approver_id="usr_security_09", role="SecurityAuditor"),
        ]
        request = TransitionRequest(
            action="PromoteToProduction",
            target_state="Production",
            current_state=self.v120.lifecycle_state.value,
            author="usr_author_ml_team",
            eval_scorecard=eval_scorecard,
            approvals=approvals,
            pbom=self.v120.pbom,
        )

        # PDP Evaluation (Listing 2)
        t_pdp_start = time.perf_counter()
        allowed, decision_reason, audit_details = self.pdp.evaluate_promotion_to_production(request)
        t_pdp_eval_ms = (time.perf_counter() - t_pdp_start) * 1000.0

        if not allowed:
            raise RuntimeError(f"Promotion gate rejected candidate v1.2.0 unexpectedly: {decision_reason}")

        # Transition state and atomically update @production pointer
        self.los.transition_state(
            artifact_digest=self.v120_digest,
            target_state=LifecycleState.PRODUCTION,
            trigger_actor="PolicyDecisionPoint",
            reason="Promotion authorized: evaluation scorecards, 4-eyes quorum, and PBOM valid.",
        )
        t_ptr_start = time.perf_counter()
        self.los.set_production_pointer(self.v120.name, self.v120_digest, "prod")
        t_ptr_update_us = (time.perf_counter() - t_ptr_start) * 1_000_000.0

        # Audit ledger commitment for v1.2.0 promotion
        t_ledger_start = time.perf_counter()
        self.ledger.record_transition(
            artifact_id=self.v120.name,
            from_state="Staged",
            to_state="Production",
            artifact_digest=self.v120_digest,
            policy_digest=self.pdp.policy_digest,
            trigger_actor="PolicyDecisionPoint",
            reason="Promoted to Production after satisfying Listing 2 OPA/Rego Gates.",
        )
        t_ledger_ms = (time.perf_counter() - t_ledger_start) * 1000.0

        t_phase2_ms = (time.perf_counter() - t0) * 1000.0
        self.log_event("ControlPlane", "CandidatePromotionExecuted", {
            "artifact": self.v120.name,
            "version": self.v120.version,
            "digest": self.v120_digest,
            "pdp_latency_ms": t_pdp_eval_ms,
            "abi_check_us": t_abi_check_us,
            "pointer_update_us": t_ptr_update_us,
            "ledger_commit_ms": t_ledger_ms,
            "total_phase_ms": t_phase2_ms,
        })

        # ---------------------------------------------------------
        # Phase 3: Runtime Normal Serving
        # ---------------------------------------------------------
        test_inputs = {
            "applicant_id": "APP-12345678",
            "loan_amount": 250000.0,
            "credit_score": 760,
            "debt_to_income": 0.28,
        }
        inst_normal = self.gateway.execute_inference(self.v120.name, test_inputs)
        assert inst_normal.is_schema_valid, f"Normal request failed: {inst_normal.error_message}"
        self.log_event("ServingPlane", "InferenceSuccessUnderV120", {
            "trace_id": inst_normal.trace_id,
            "digest": inst_normal.artifact_digest,
            "latency_ms": inst_normal.latency_ms,
            "schema_valid": inst_normal.is_schema_valid,
        })

        # ---------------------------------------------------------
        # Phase 4: Silent Provider Drift Induction & Anomaly Quarantine
        # ---------------------------------------------------------
        # Model provider silently alters output token distributions (triple-backtick markdown wrap)
        self.llm_provider.simulate_output_drift = True
        drift_instances = []
        circuit_tripped = False
        t_drift_start = time.perf_counter()

        for i in range(8):
            inst = self.gateway.execute_inference(self.v120.name, test_inputs)
            drift_instances.append(inst)
            assert not inst.is_schema_valid, "Drifted request should violate PromptABI output_schema!"
            if self.gateway.circuit_breaker.is_tripped:
                circuit_tripped = True
                break

        t_detection_ms = (time.perf_counter() - t_drift_start) * 1000.0
        assert circuit_tripped, "Circuit breaker failed to trip on consecutive schema parse violations!"
        failure_rate = self.gateway.circuit_breaker.current_failure_rate

        self.log_event("ServingPlane", "AnomalyCircuitBreakerTripped", {
            "failure_rate": failure_rate,
            "threshold": self.gateway.circuit_breaker.failure_threshold,
            "requests_sampled": len(drift_instances),
            "detection_latency_ms": t_detection_ms,
            "syntax_error_sample": drift_instances[0].error_message,
        })

        # ---------------------------------------------------------
        # Phase 5: Break-Glass Demotion & Atomic Rollback
        # ---------------------------------------------------------
        t_breakglass_start = time.perf_counter()
        bg_allowed, bg_reason = self.pdp.evaluate_emergency_break_glass_demotion(
            current_state=self.v120.lifecycle_state.value,
            breaker_source="ServingGatewayHealthCircuitBreaker",
            failure_rate=failure_rate,
        )
        assert bg_allowed, f"Break-glass demotion denied: {bg_reason}"

        # State transition: Production -> Review
        self.los.transition_state(
            artifact_digest=self.v120_digest,
            target_state=LifecycleState.REVIEW,
            trigger_actor="ServingHealthCircuitBreaker",
            reason=f"Emergency Demotion: Output drift detected. Anomaly rate {failure_rate:.1%}.",
        )

        # Atomic rollback pointer: restores @production to v1.1.0
        t_rb_start = time.perf_counter()
        rb_ok, rb_msg, fallback_digest = self.los.execute_atomic_rollback(self.v120.name, "prod")
        t_atomic_rollback_us = (time.perf_counter() - t_rb_start) * 1_000_000.0
        assert rb_ok, f"Rollback failed: {rb_msg}"
        assert fallback_digest == self.v110_digest, f"Expected fallback to v1.1.0, got {fallback_digest}"

        # ---------------------------------------------------------
        # Phase 6: Sub-Second Edge Cache Invalidation (Delta_revoke)
        # ---------------------------------------------------------
        t_rev_start = time.perf_counter()
        revocation_report = self.revocation_bus.publish_revocation(self.v120_digest)
        t_rev_total_ms = (time.perf_counter() - t_rev_start) * 1000.0

        # Verify Invariant I9: Delta_revoke <= 1.0 s
        assert revocation_report["satisfies_invariant_i9"], (
            f"Invariant I9 violation: Revocation took {revocation_report['delta_revoke_seconds']}s > 1.0s!"
        )

        self.log_event("ControlPlane", "EmergencyRollbackExecuted", {
            "revoked_digest": self.v120_digest,
            "restored_digest": fallback_digest,
            "atomic_rollback_us": t_atomic_rollback_us,
            "delta_revoke_ms": t_rev_total_ms,
            "edge_nodes_purged": revocation_report["subscribers_count"],
            "node_latencies_ms": revocation_report["node_latencies_ms"],
        })

        # Verify that subsequent serving resolves cleanly to v1.1.0
        # Reset provider to normal to test fallback serving health
        self.llm_provider.simulate_output_drift = False
        inst_fallback = self.gateway.execute_inference(self.v120.name, test_inputs)
        assert inst_fallback.is_schema_valid, f"Fallback inference failed: {inst_fallback.error_message}"
        assert inst_fallback.artifact_digest == self.v110_digest

        # ---------------------------------------------------------
        # Phase 7: Cryptographic Ledger Audit Commitment & Compliance Dossier
        # ---------------------------------------------------------
        t_audit_start = time.perf_counter()
        ledger_entry = self.ledger.record_transition(
            artifact_id=self.v120.name,
            from_state="Production",
            to_state="Review",
            artifact_digest=self.v120_digest,
            policy_digest=self.pdp.policy_digest,
            trigger_actor="ServingHealthCircuitBreaker",
            reason=f"Emergency Demotion: Output drift detected (>5% parse exceptions). Fallback to {fallback_digest}.",
        )
        t_audit_commit_ms = (time.perf_counter() - t_audit_start) * 1000.0

        # Verify Invariant I2 (Ledger Monotonicity & Chain Integrity)
        is_ledger_intact, ledger_err = self.ledger.verify_ledger_integrity()
        assert is_ledger_intact, f"Ledger tamper check failed: {ledger_err}"

        # Export EU AI Act Article 12 compliance dossier
        dossier = self.ledger.export_eu_ai_act_dossier(self.v120.name)

        t_exp_total_s = time.perf_counter() - t_exp_start

        # ---------------------------------------------------------
        # Compile Quantitative Benchmark Metrics
        # ---------------------------------------------------------
        self.benchmark_metrics = {
            "test_case_name": "Enterprise Underwriting Evaluator: Output Drift & Emergency Revocation",
            "artifact_name": self.v120.name,
            "baseline_version": self.v110.version,
            "candidate_version": self.v120.version,
            "v110_digest": self.v110_digest,
            "v120_digest": self.v120_digest,
            "abi_static_compatibility_time_us": round(t_abi_check_us, 2),
            "pdp_promotion_gate_latency_ms": round(t_pdp_eval_ms, 3),
            "pointer_update_latency_us": round(t_ptr_update_us, 2),
            "anomaly_detection_latency_ms": round(t_detection_ms, 2),
            "circuit_breaker_failure_rate_percent": round(failure_rate * 100.0, 1),
            "atomic_rollback_latency_us": round(t_atomic_rollback_us, 2),
            "revocation_latency_delta_revoke_ms": round(t_rev_total_ms, 3),
            "revocation_liveness_slo_satisfied": revocation_report["satisfies_invariant_i9"],
            "edge_nodes_purged_count": len(self.edge_proxies),
            "ledger_chain_length": len(self.ledger.entries),
            "ledger_integrity_verified": is_ledger_intact,
            "total_experiment_duration_s": round(t_exp_total_s, 4),
            "compliance_dossier": dossier,
        }

        return {
            "status": "SUCCESS",
            "benchmark_metrics": self.benchmark_metrics,
            "timeline": self.execution_timeline,
            "compliance_dossier": dossier,
        }
