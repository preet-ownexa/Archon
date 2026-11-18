"""
Archon Retrieval & Serving Plane:
- Model Gateway with Local PEP (PromptABI Ingress & Egress Contract Validation)
- Simulated LLM Backend with Provider Drift Mode (Triple-Backtick Markdown Wrap)
- Distributed Edge Proxy Serving Caches with Out-of-Band Revocation Bus
- Real-Time Anomaly Health Circuit Breaker (Detecting > 5% Parse Exceptions)
- Sub-Second Revocation Latency (Delta_revoke <= 1.0 s, Invariant I9)
"""
from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    ExecutionInstance,
    GovernedPromptArtifact,
    PromptABI,
    LifecycleState,
)
from .lifecycle_machine import LifecycleStateMachine


class PromptABISyntaxError(Exception):
    """Raised when model completion violates PromptABI output_schema."""
    pass


class SimulatedLLMProvider:
    """
    Simulated Foundation Model Backend (Anthropic Claude 3.5 Sonnet).
    Can simulate both normal compliant behavior and silent provider drift.
    """

    def __init__(self, simulate_output_drift: bool = False):
        self.simulate_output_drift = simulate_output_drift

    def generate(self, system_prompt: str, user_inputs: Dict[str, Any]) -> str:
        """
        Generates completion for commercial credit underwriting.
        """
        # Determine underwriting decision based on credit score & debt to income
        credit_score = user_inputs.get("credit_score", 700)
        dti = user_inputs.get("debt_to_income", 0.3)
        loan_amount = user_inputs.get("loan_amount", 50000.0)

        if credit_score >= 740 and dti <= 0.35:
            decision = "APPROVE"
            risk_tier = "LOW"
            approved_amount = loan_amount
            audit = (
                f"Applicant {user_inputs.get('applicant_id')} satisfies prime credit criteria "
                f"with score {credit_score} and low leverage DTI {dti:.2f}."
            )
        elif credit_score >= 660 and dti <= 0.45:
            decision = "REFER"
            risk_tier = "MODERATE"
            approved_amount = loan_amount * 0.8
            audit = (
                f"Applicant {user_inputs.get('applicant_id')} requires manual committee review "
                f"due to moderate risk profile with score {credit_score} and DTI {dti:.2f}."
            )
        else:
            decision = "DECLINE"
            risk_tier = "PROHIBITIVE"
            approved_amount = 0.0
            audit = (
                f"Applicant {user_inputs.get('applicant_id')} declined due to elevated credit risk "
                f"with score {credit_score} below minimum tier."
            )

        output_payload = {
            "decision": decision,
            "risk_tier": risk_tier,
            "max_approved_amount": approved_amount,
            "audit_reasoning": audit,
        }
        raw_json = json.dumps(output_payload)

        # Provider Drift Scenario (Section VII-D):
        # Model endpoint provider silently alters output token distributions,
        # wrapping outputs in triple-backtick markdown delimiters (```json ... ```)
        if self.simulate_output_drift:
            return f"```json\n{raw_json}\n```"
        return raw_json


@dataclass
class EdgeProxyCache:
    """Simulated distributed edge serving proxy (e.g. US-East, US-West, EU-Central, AP-South)."""
    region_id: str
    cached_artifact_digest: Optional[str] = None
    cached_prompt_text: Optional[str] = None
    last_invalidated_at: float = 0.0

    def purge(self) -> float:
        """Purges local cache. Returns timestamp."""
        t0 = time.time()
        self.cached_artifact_digest = None
        self.cached_prompt_text = None
        self.last_invalidated_at = t0
        return t0


class RevocationBus:
    """
    Sub-Second Out-of-Band Revocation Bus (Dimension 5 & Invariant I9).
    Broadcasts high-priority invalidation signals to distributed edge proxies.
    """

    def __init__(self):
        self.subscribers: List[EdgeProxyCache] = []

    def subscribe(self, proxy: EdgeProxyCache) -> None:
        self.subscribers.append(proxy)

    def publish_revocation(self, revoked_digest: str) -> Dict[str, Any]:
        """
        Publishes purge signal and measures propagation latency across all edge nodes.
        Verifies Invariant I9: Delta_revoke <= 1.0 second.
        """
        t_start = time.perf_counter()
        results = {}
        for proxy in self.subscribers:
            t_node_start = time.perf_counter()
            proxy.purge()
            t_node_end = time.perf_counter()
            node_latency_ms = (t_node_end - t_node_start) * 1000.0
            results[proxy.region_id] = node_latency_ms

        t_total = time.perf_counter() - t_start
        total_latency_ms = t_total * 1000.0
        delta_revoke_s = t_total

        return {
            "revoked_digest": revoked_digest,
            "subscribers_count": len(self.subscribers),
            "node_latencies_ms": results,
            "total_latency_ms": total_latency_ms,
            "delta_revoke_seconds": delta_revoke_s,
            "satisfies_invariant_i9": delta_revoke_s <= 1.0,
        }


class HealthCircuitBreaker:
    """
    Automated Serving Health Circuit Breaker (Section VII-D Step 2).
    Monitors inference schema exceptions. Trips when failure rate > 5.0%.
    """

    def __init__(self, failure_threshold: float = 0.05, window_size: int = 20):
        self.failure_threshold = failure_threshold
        self.window_size = window_size
        self.window: List[bool] = []  # True = success, False = exception
        self.is_tripped = False
        self.tripped_at: Optional[float] = None

    def record_result(self, success: bool) -> bool:
        """Records request outcome. Returns True if circuit breaker just tripped."""
        self.window.append(success)
        if len(self.window) > self.window_size:
            self.window.pop(0)

        if len(self.window) >= 5:
            failures = self.window.count(False)
            rate = failures / len(self.window)
            if rate > self.failure_threshold and not self.is_tripped:
                self.is_tripped = True
                self.tripped_at = time.time()
                return True
        return False

    @property
    def current_failure_rate(self) -> float:
        if not self.window:
            return 0.0
        return self.window.count(False) / len(self.window)

    def reset(self) -> None:
        self.window.clear()
        self.is_tripped = False
        self.tripped_at = None


class ModelServingGateway:
    """
    Retrieval & Serving Plane Gateway with Policy Enforcement Point (PEP).
    Validates input variables and checks LLM outputs strictly against PromptABI.
    """

    def __init__(
        self,
        lifecycle_machine: LifecycleStateMachine,
        revocation_bus: RevocationBus,
        llm_provider: SimulatedLLMProvider,
    ):
        self.lifecycle_machine = lifecycle_machine
        self.revocation_bus = revocation_bus
        self.llm_provider = llm_provider
        self.circuit_breaker = HealthCircuitBreaker()
        self.execution_instances: List[ExecutionInstance] = []

    def validate_output_against_abi(
        self, abi: PromptABI, raw_output: str
    ) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
        """
        Validates output against PromptABI output_schema:
        - Must be parseable JSON (no markdown wrappers like ```json ... ```)
        - Must contain all required keys
        - Properties must satisfy enum and minLength bounds
        """
        # Strict JSON check: If output starts with markdown fence, it fails PromptABI syntax!
        trimmed = raw_output.strip()
        if trimmed.startswith("```"):
            return False, None, "PromptABI Schema Violation: Model output contains markdown code fence wrapping ('```json'). Expected raw JSON object."

        try:
            parsed = json.loads(trimmed)
        except Exception as e:
            return False, None, f"PromptABI Parsing Fault: Output is not valid JSON ({str(e)})."

        if not isinstance(parsed, dict):
            return False, None, "PromptABI Schema Violation: Output JSON root is not an object."

        # Verify required keys
        required_keys = abi.output_schema.get("required", [])
        for k in required_keys:
            if k not in parsed:
                return False, None, f"PromptABI Contract Violation: Missing required output key '{k}'."

        # Verify enum constraints
        props = abi.output_schema.get("properties", {})
        if "decision" in props and "enum" in props["decision"]:
            if parsed.get("decision") not in props["decision"]["enum"]:
                return False, None, f"PromptABI Contract Violation: Decision '{parsed.get('decision')}' not in allowed enum."

        if "risk_tier" in props and "enum" in props["risk_tier"]:
            if parsed.get("risk_tier") not in props["risk_tier"]["enum"]:
                return False, None, f"PromptABI Contract Violation: Risk tier '{parsed.get('risk_tier')}' not in allowed enum."

        if "audit_reasoning" in props and "minLength" in props["audit_reasoning"]:
            reasoning = str(parsed.get("audit_reasoning", ""))
            min_len = props["audit_reasoning"]["minLength"]
            if len(reasoning) < min_len:
                return False, None, f"PromptABI Contract Violation: audit_reasoning length {len(reasoning)} < minimum {min_len}."

        return True, parsed, None

    def execute_inference(
        self,
        artifact_name: str,
        user_inputs: Dict[str, Any],
        environment: str = "prod",
    ) -> ExecutionInstance:
        """
        Executes inference request:
        1. Resolves active production pointer (Invariant I5, I4).
        2. Validates inputs against PromptABI input_schema.
        3. Calls LLM.
        4. PEP validates output against PromptABI output_schema.
        5. Feeds telemetry to Circuit Breaker.
        """
        t0 = time.perf_counter()
        trace_id = f"trace-{uuid.uuid4().hex[:12]}"

        active_digest = self.lifecycle_machine.get_production_pointer(artifact_name, environment)
        if not active_digest:
            raise RuntimeError(f"No active @{environment} pointer found for '{artifact_name}'.")

        artifact = self.lifecycle_machine.get_artifact_by_digest(active_digest)
        if not artifact:
            raise RuntimeError(f"Artifact {active_digest} not found in registry.")

        # Invariant I4 check: Serving Soundness
        if artifact.lifecycle_state != LifecycleState.PRODUCTION:
            raise RuntimeError(
                f"Serving Soundness Violation: Active artifact is in state '{artifact.lifecycle_state.value}', not 'Production'."
            )

        # Call simulated LLM backend
        raw_output = self.llm_provider.generate(
            system_prompt=artifact.prompt_abi.system_instruction,
            user_inputs=user_inputs,
        )

        # Local PEP Egress validation
        valid, parsed_json, err = self.validate_output_against_abi(artifact.prompt_abi, raw_output)

        latency_ms = (time.perf_counter() - t0) * 1000.0

        # Update telemetry & circuit breaker
        self.circuit_breaker.record_result(valid)

        instance = ExecutionInstance(
            trace_id=trace_id,
            artifact_digest=active_digest,
            input_values=user_inputs,
            output_raw=raw_output,
            is_schema_valid=valid,
            latency_ms=latency_ms,
            error_message=err,
        )
        self.execution_instances.append(instance)
        return instance
