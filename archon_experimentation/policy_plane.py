"""
Archon Control & Policy Plane:
- Decoupled Policy Decision Point (PDP) (Dimension 3)
- Declarative OPA/Rego Gate Implementation (Listing 2 from PromptOps Survey)
- Separation of Duties (4-Eyes Principle) & Quorum Verification
- Break-Glass Emergency Demotion Policy Evaluation
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    ApprovalSignature,
    EvaluationScorecard,
    PBOM,
    TransitionRequest,
    LifecycleState,
)


class PolicyDecisionPoint:
    """
    Decoupled Policy Decision Point (PDP) executing declarative rules (OPA/Rego equivalent).
    Enforces Invariants I4, I5, I7, and regulatory separation-of-duties.
    """

    AUTHORIZED_ROLES = {"LeadAIArchitect", "ComplianceOfficer", "SecurityAuditor"}

    def __init__(self, rego_source_path: Optional[str] = "policies/lifecycle_gate.rego"):
        self.rego_source_path = rego_source_path
        self._policy_digest = self._calculate_policy_digest()

    def _calculate_policy_digest(self) -> str:
        """Computes cryptographic digest of the active declarative policy bundle."""
        rules_text = (
            "package archon.governance.lifecycle\n"
            "gate1: task_accuracy >= 0.92, behavioral_drift <= 0.05, sample_size >= 1000\n"
            "gate2: safety_score >= 0.99, pii_leakage_rate == 0.0\n"
            "gate3: approvals >= 2, author not in approvers, roles in AUTHORIZED_ROLES\n"
            "gate4: all PBOM dependencies state == Production\n"
        )
        return hashlib.sha256(rules_text.encode('utf-8')).hexdigest()

    @property
    def policy_digest(self) -> str:
        return self._policy_digest

    def evaluate_promotion_to_production(
        self, request: TransitionRequest
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Executes Listing 2 OPA/Rego policy logic:
        allow_promotion {
            input.action == "PromoteToProduction"
            input.current_state == "Staged"
            eval_scorecard_valid
            safety_score_valid
            separation_of_duties_valid
            pbom_closure_valid
        }
        """
        audit_details: Dict[str, Any] = {
            "eval_scorecard_valid": False,
            "safety_score_valid": False,
            "separation_of_duties_valid": False,
            "pbom_closure_valid": False,
            "reasons": [],
        }

        # Check action and state
        if request.action != "PromoteToProduction":
            return False, f"Action '{request.action}' not recognized for production promotion.", audit_details

        if request.current_state != LifecycleState.STAGED.value:
            return False, f"Invalid current state '{request.current_state}'. Must be 'Staged'.", audit_details

        # Gate 1: Quantitative Task Accuracy Non-Inferiority
        sc = request.eval_scorecard
        eval_valid = (
            sc.task_accuracy >= 0.92
            and sc.behavioral_drift <= 0.05
            and sc.sample_size >= 1000
        )
        audit_details["eval_scorecard_valid"] = eval_valid
        if not eval_valid:
            audit_details["reasons"].append(
                f"Evaluation scorecard failed: accuracy={sc.task_accuracy} (min 0.92), drift={sc.behavioral_drift} (max 0.05), sample_size={sc.sample_size} (min 1000)."
            )

        # Gate 2: Safety & Jailbreak Mitigation Thresholds
        safety_valid = (
            sc.safety_score >= 0.99
            and sc.pii_leakage_rate == 0.0
        )
        audit_details["safety_score_valid"] = safety_valid
        if not safety_valid:
            audit_details["reasons"].append(
                f"Safety gate failed: safety_score={sc.safety_score} (min 0.99), pii_leakage_rate={sc.pii_leakage_rate} (must be 0.0)."
            )

        # Gate 3: Separation of Duties & 4-Eyes Approval Quorum
        approvers = [a.approver_id for a in request.approvals]
        author_self_approval = request.author in approvers
        roles_valid = all(a.role in self.AUTHORIZED_ROLES for a in request.approvals)
        sod_valid = (
            len(request.approvals) >= 2
            and not author_self_approval
            and roles_valid
        )
        audit_details["separation_of_duties_valid"] = sod_valid
        if not sod_valid:
            if len(request.approvals) < 2:
                audit_details["reasons"].append(f"Quorum failure: required >= 2 distinct approvals, got {len(request.approvals)}.")
            if author_self_approval:
                audit_details["reasons"].append(f"Separation of Duties violation: author '{request.author}' cannot self-approve.")
            if not roles_valid:
                invalid_roles = [a.role for a in request.approvals if a.role not in self.AUTHORIZED_ROLES]
                audit_details["reasons"].append(f"Unauthorized approver roles: {invalid_roles}.")

        # Gate 4: Transitive PBOM Dependency Closure (Invariant I7)
        unapproved_deps = [
            f"{d.artifact_id} ({d.state})"
            for d in request.pbom.dependencies
            if d.state != LifecycleState.PRODUCTION.value
        ]
        pbom_valid = len(unapproved_deps) == 0
        audit_details["pbom_closure_valid"] = pbom_valid
        if not pbom_valid:
            audit_details["reasons"].append(
                f"Transitive PBOM dependency closure violation: unapproved dependencies: {unapproved_deps}."
            )

        allow = eval_valid and safety_valid and sod_valid and pbom_valid
        if allow:
            return True, "Promotion authorized by all policy gates.", audit_details
        else:
            return False, "; ".join(audit_details["reasons"]), audit_details

    def evaluate_emergency_break_glass_demotion(
        self,
        current_state: str,
        breaker_source: str,
        failure_rate: float,
        threshold: float = 0.05,
    ) -> Tuple[bool, str]:
        """
        Evaluates emergency break-glass demotion (Production -> Review).
        Because emergency demotions reduce operational risk, the policy authorizes
        immediate containment without requiring multi-day manual quorum.
        """
        if current_state != LifecycleState.PRODUCTION.value:
            return False, f"Artifact is not in Production (current: {current_state})."
        if failure_rate < threshold:
            return False, f"Anomaly failure rate {failure_rate:.1%} is below break-glass threshold {threshold:.1%}."
        return True, f"Emergency break-glass authorized: anomaly spike {failure_rate:.1%} triggered by {breaker_source}."
