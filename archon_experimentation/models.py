"""
Archon Core Domain Models: Enums, Schemas, Manifests, and Cryptographic Ledger Primitives.
Directly implements Section II-A and Section IV of the PromptOps Survey.
"""
from __future__ import annotations

import enum
import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Set, Tuple


class LifecycleState(str, enum.Enum):
    DRAFT = "Draft"
    REVIEW = "Review"
    STAGED = "Staged"
    PRODUCTION = "Production"
    DEPRECATED = "Deprecated"
    ARCHIVED = "Archived"


# Active operational sets defined in Section II-A:
# S_serve \subseteq S (in standard prod: {Production}; during canary: {Production, Staged})
# S_retrieve \subseteq S (typically {Production})
SERVABLE_STATES: Set[LifecycleState] = {LifecycleState.PRODUCTION}
RETRIEVABLE_STATES: Set[LifecycleState] = {LifecycleState.PRODUCTION}


@dataclass(frozen=True)
class PromptABI:
    """
    Static Interface Contract (PromptABI = <Sigma_in, Sigma_out, tools, Theta_model>)
    Statically decidable at commit time with zero LLM model calls.
    """
    system_instruction: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    tools: Tuple[str, ...] = ()
    model_bounds: Dict[str, Any] = field(default_factory=dict)
    retrieval_binding: Dict[str, Any] = field(default_factory=dict)

    def canonical_dict(self) -> Dict[str, Any]:
        return {
            "system_instruction": self.system_instruction,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "tools": sorted(list(self.tools)),
            "model_bounds": self.model_bounds,
            "retrieval_binding": self.retrieval_binding,
        }


@dataclass(frozen=True)
class PBOMDependency:
    """Prompt Bill of Materials (PBOM) Dependency Node."""
    artifact_id: str
    version: str
    digest: str
    state: str

    def canonical_dict(self) -> Dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "version": self.version,
            "digest": self.digest,
            "state": self.state,
        }


@dataclass(frozen=True)
class PBOM:
    """Transitive closure manifest for multi-agent graph integrity (Invariant I7)."""
    composition_type: str
    dependencies: Tuple[PBOMDependency, ...] = ()

    def canonical_dict(self) -> Dict[str, Any]:
        return {
            "composition_type": self.composition_type,
            "dependencies": [d.canonical_dict() for d in self.dependencies],
        }


@dataclass
class GovernedPromptArtifact:
    """
    Static Prompt Artifact Version (A_p = <S_sys, T_usr_schema, K_retrieval_config, Theta_param>)
    Bound permanently to an immutable SHA-256 content digest (Invariant I1).
    """
    name: str
    version: str
    prompt_abi: PromptABI
    pbom: PBOM
    lifecycle_state: LifecycleState = LifecycleState.DRAFT
    declared_digest: Optional[str] = None
    api_version: str = "archon.promptops.dev/v1alpha1"
    created_at: float = field(default_factory=time.time)

    def compute_digest(self) -> str:
        """Computes deterministic canonical SHA-256 digest: digest(A_p) = H(canonical(A_p))."""
        canonical_payload = {
            "apiVersion": self.api_version,
            "kind": "GovernedPromptArtifact",
            "metadata": {
                "name": self.name,
                "version": self.version,
            },
            "promptABI": self.prompt_abi.canonical_dict(),
            "pbom": self.pbom.canonical_dict(),
        }
        encoded = json.dumps(canonical_payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
        return f"sha256:{hashlib.sha256(encoded).hexdigest()}"

    def verify_digest_integrity(self) -> bool:
        """Verifies Invariant I1 (Content Immutability): digest permanently binds content."""
        actual = self.compute_digest()
        if self.declared_digest:
            return actual == self.declared_digest
        return True


@dataclass
class EvaluationScorecard:
    """Quantitative scorecard submitted to the Policy Decision Point (PDP)."""
    task_accuracy: float
    behavioral_drift: float
    sample_size: int
    safety_score: float
    pii_leakage_rate: float


@dataclass
class ApprovalSignature:
    """Dual-person approval quorum signature (4-eyes principle / separation of duties)."""
    approver_id: str
    role: str
    timestamp: float = field(default_factory=time.time)
    signature: str = ""

    def __post_init__(self):
        if not self.signature:
            sig_material = f"{self.approver_id}:{self.role}:{self.timestamp}".encode('utf-8')
            self.signature = hashlib.sha256(sig_material).hexdigest()[:16]


@dataclass
class TransitionRequest:
    """Structured promotion payload submitted to the Control & Policy Plane."""
    action: str
    target_state: str
    current_state: str
    author: str
    eval_scorecard: EvaluationScorecard
    approvals: List[ApprovalSignature]
    pbom: PBOM


@dataclass
class LedgerEntry:
    """
    Cryptographic Provenance Trace (T_k = Hash(T_{k-1} || ID_A || Actor || Delta A_p || Timestamp || ...))
    Monotonic and append-only (Invariant I2).
    """
    index: int
    previous_hash: str
    timestamp: float
    artifact_id: str
    from_state: str
    to_state: str
    artifact_digest: str
    policy_digest: str
    trigger_actor: str
    reason: str
    entry_hash: str = ""

    def calculate_hash(self) -> str:
        payload = f"{self.index}|{self.previous_hash}|{self.timestamp}|{self.artifact_id}|{self.from_state}|{self.to_state}|{self.artifact_digest}|{self.policy_digest}|{self.trigger_actor}|{self.reason}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    def seal(self) -> None:
        self.entry_hash = self.calculate_hash()


@dataclass
class ExecutionInstance:
    """
    Dynamic Rendered Execution Instance (I_p)
    Captures runtime trace: <digest(A_p), T_usr_values, retrieved_chunks, timestamp, trace_id>
    """
    trace_id: str
    artifact_digest: str
    input_values: Dict[str, Any]
    output_raw: str
    is_schema_valid: bool
    latency_ms: float
    timestamp: float = field(default_factory=time.time)
    retrieved_chunk_digests: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
