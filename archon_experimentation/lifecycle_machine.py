"""
Archon Lifecycle Orchestration Service (LOS):
- Guarded Transition System (GTS: L = <S, Sigma_trans, G, s_0, S_term>)
- Discrete State Management (Draft, Review, Staged, Production, Deprecated, Archived)
- Pointer Uniqueness (Invariant I5) and Serving Soundness (Invariant I4)
- Atomic Saga Pointer Updates & Rollback Coordination
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple

from .models import (
    GovernedPromptArtifact,
    LifecycleState,
    SERVABLE_STATES,
)
from .policy_plane import PolicyDecisionPoint


class LifecycleStateMachine:
    """Guarded Transition System managing state evolutions and active pointers."""

    def __init__(self, pdp: PolicyDecisionPoint):
        self.pdp = pdp
        self.artifacts_by_digest: Dict[str, GovernedPromptArtifact] = {}
        # Environment pointers: (artifact_name, environment) -> artifact_digest
        # Invariant I5: <= 1 Production pointer per (artifact, environment)
        self.active_pointers: Dict[Tuple[str, str], str] = {}
        # History of pointers for rollback: (artifact_name, environment) -> list[digest]
        self.pointer_history: Dict[Tuple[str, str], List[str]] = {}

    def register_artifact(self, artifact: GovernedPromptArtifact) -> str:
        """Registers an artifact into the authoritative registry."""
        digest = artifact.compute_digest()
        artifact.declared_digest = digest
        self.artifacts_by_digest[digest] = artifact
        return digest

    def get_artifact_by_digest(self, digest: str) -> Optional[GovernedPromptArtifact]:
        return self.artifacts_by_digest.get(digest)

    def get_production_pointer(self, artifact_name: str, environment: str = "prod") -> Optional[str]:
        """Resolves the current @production logical pointer (Invariant I5)."""
        return self.active_pointers.get((artifact_name, environment))

    def set_production_pointer(
        self, artifact_name: str, target_digest: str, environment: str = "prod"
    ) -> Tuple[bool, str]:
        """
        Atomically updates the @production pointer, enforcing Invariant I4 & Invariant I5:
        1. Pointer Uniqueness: Exactly <= 1 pointer per (artifact, environment).
        2. Serving Soundness: Target artifact MUST reside in S_serve (Production).
        """
        artifact = self.artifacts_by_digest.get(target_digest)
        if not artifact:
            return False, f"Artifact digest '{target_digest}' not found in registry."

        # Invariant I4: Serving Soundness
        if artifact.lifecycle_state not in SERVABLE_STATES:
            return False, (
                f"Invariant I4 Violation: Artifact '{artifact.name}' (v{artifact.version}) "
                f"state is '{artifact.lifecycle_state.value}', not in servable set S_serve {SERVABLE_STATES}."
            )

        key = (artifact_name, environment)
        current = self.active_pointers.get(key)
        if current and current != target_digest:
            self.pointer_history.setdefault(key, []).append(current)

        # Atomic pointer update (Invariant I5)
        self.active_pointers[key] = target_digest
        return True, f"Pointer @{environment} atomically routed to {target_digest}."

    def transition_state(
        self,
        artifact_digest: str,
        target_state: LifecycleState,
        trigger_actor: str,
        reason: str,
    ) -> Tuple[bool, str, LifecycleState]:
        """Executes a guarded state transition."""
        artifact = self.artifacts_by_digest.get(artifact_digest)
        if not artifact:
            return False, f"Artifact digest '{artifact_digest}' not found.", LifecycleState.DRAFT

        old_state = artifact.lifecycle_state

        # State transition validation table
        valid_transitions = {
            LifecycleState.DRAFT: {LifecycleState.REVIEW, LifecycleState.ARCHIVED},
            LifecycleState.REVIEW: {LifecycleState.STAGED, LifecycleState.DRAFT, LifecycleState.ARCHIVED},
            LifecycleState.STAGED: {LifecycleState.PRODUCTION, LifecycleState.REVIEW, LifecycleState.ARCHIVED},
            LifecycleState.PRODUCTION: {LifecycleState.REVIEW, LifecycleState.DEPRECATED},  # Emergency demotion to Review
            LifecycleState.DEPRECATED: {LifecycleState.ARCHIVED, LifecycleState.REVIEW},
            LifecycleState.ARCHIVED: set(),  # Terminal state
        }

        if target_state not in valid_transitions.get(old_state, set()):
            return False, f"Illegal transition from '{old_state.value}' to '{target_state.value}'.", old_state

        artifact.lifecycle_state = target_state
        return True, f"Transitioned from {old_state.value} to {target_state.value}.", old_state

    def execute_atomic_rollback(
        self, artifact_name: str, environment: str = "prod"
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Rolls back the active @production pointer to the known-good predecessor.
        Enforces Invariant I4 and Invariant I5.
        """
        key = (artifact_name, environment)
        history = self.pointer_history.get(key, [])
        if not history:
            return False, f"No previous known-good version in rollback history for {key}.", None

        fallback_digest = history.pop()
        fallback_art = self.artifacts_by_digest.get(fallback_digest)
        if not fallback_art or fallback_art.lifecycle_state not in SERVABLE_STATES:
            return False, f"Fallback artifact '{fallback_digest}' not in S_serve.", None

        self.active_pointers[key] = fallback_digest
        return True, f"Atomic rollback successful. Pointer @{environment} restored to {fallback_digest}.", fallback_digest
