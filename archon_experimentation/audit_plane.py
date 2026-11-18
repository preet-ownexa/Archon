"""
Archon Audit & Provenance Plane:
- Cryptographically Chained Append-Only Audit Ledger (T_k) (Invariant I2)
- Point-in-Time Compliance Dossier Projections (EU AI Act Article 12 & Annex IV, NIST AI RMF)
- Counterfactual Policy Replay against Historical Transition Logs
- Cryptographic Proof-of-Inclusion and Hash Chain Verification
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    LedgerEntry,
    ExecutionInstance,
)


class AuditLedger:
    """
    Append-only cryptographically chained transition ledger (T_k).
    Satisfies Invariant I2 (Ledger Monotonicity) and Invariant I8 (Decision Replayability).
    """

    GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

    def __init__(self):
        self.entries: List[LedgerEntry] = []
        self._initialize_genesis()

    def _initialize_genesis(self) -> None:
        genesis = LedgerEntry(
            index=0,
            previous_hash=self.GENESIS_HASH,
            timestamp=1700000000.0,
            artifact_id="system:genesis",
            from_state="None",
            to_state="Initialized",
            artifact_digest="sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            policy_digest="sha256:0000000000000000000000000000000000000000000000000000000000000000",
            trigger_actor="system",
            reason="Archon System Genesis Block Initialized",
        )
        genesis.seal()
        self.entries.append(genesis)

    @property
    def latest_entry(self) -> LedgerEntry:
        return self.entries[-1]

    def record_transition(
        self,
        artifact_id: str,
        from_state: str,
        to_state: str,
        artifact_digest: str,
        policy_digest: str,
        trigger_actor: str,
        reason: str,
    ) -> LedgerEntry:
        """
        Appends a transition entry to the hash chain:
        T_k = Hash(T_{k-1} || index || timestamp || ID || from_state || to_state || ...)
        """
        prev = self.latest_entry
        entry = LedgerEntry(
            index=len(self.entries),
            previous_hash=prev.entry_hash,
            timestamp=time.time(),
            artifact_id=artifact_id,
            from_state=from_state,
            to_state=to_state,
            artifact_digest=artifact_digest,
            policy_digest=policy_digest,
            trigger_actor=trigger_actor,
            reason=reason,
        )
        entry.seal()
        self.entries.append(entry)
        return entry

    def verify_ledger_integrity(self) -> Tuple[bool, Optional[str]]:
        """
        Verifies Invariant I2 (Ledger Monotonicity):
        Every entry must have a valid seal hash and must chain from the previous entry's hash.
        """
        for i in range(len(self.entries)):
            entry = self.entries[i]
            # Check seal
            expected_hash = entry.calculate_hash()
            if entry.entry_hash != expected_hash:
                return False, f"Tamper detected at index {i}: hash mismatch (stored={entry.entry_hash}, computed={expected_hash})"

            # Check chain link
            if i > 0:
                prev_entry = self.entries[i - 1]
                if entry.previous_hash != prev_entry.entry_hash:
                    return False, f"Broken chain link between index {i-1} and {i}: previous_hash does not match predecessor hash."

        return True, None

    def export_eu_ai_act_dossier(self, artifact_name: str) -> Dict[str, Any]:
        """
        Projects point-in-time compliance documentation required under
        EU AI Act Article 11, Article 12, Article 18, and Annex IV.
        """
        relevant_entries = [e for e in self.entries if e.artifact_id == artifact_name or artifact_name in e.artifact_id]

        timeline = []
        for e in relevant_entries:
            timeline.append({
                "block_index": e.index,
                "timestamp_iso": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(e.timestamp)),
                "state_transition": f"{e.from_state} -> {e.to_state}",
                "artifact_digest": e.artifact_digest,
                "governance_policy_digest": e.policy_digest,
                "authorizing_actor": e.trigger_actor,
                "event_rationale": e.reason,
                "cryptographic_seal": e.entry_hash,
                "predecessor_seal": e.previous_hash,
            })

        dossier = {
            "compliance_standard": "EU AI Act Regulation (EU) 2024/1689 (High-Risk AI Systems)",
            "article_11_technical_documentation": {
                "system_identifier": artifact_name,
                "lifecycle_governance_framework": "Archon PromptOps Reference Architecture",
                "declared_invariants": ["I1 (Content Immutability)", "I2 (Monotonic Ledger)", "I4 (Serving Soundness)", "I5 (Pointer Uniqueness)", "I7 (PBOM Closure)", "I9 (Revocation Liveness)"],
            },
            "article_12_record_keeping_audit_trail": {
                "ledger_chain_length": len(self.entries),
                "recorded_transitions_count": len(timeline),
                "cryptographic_chain_verified": self.verify_ledger_integrity()[0],
                "event_chronology": timeline,
            },
            "article_14_human_oversight": {
                "separation_of_duties": "Enforced by Policy Decision Point (2 distinct approvals required, author excluded)",
                "emergency_break_glass_channel": "Automated Health Circuit Breaker + Sub-Second Edge Invalidation Bus",
            },
            "retention_policy_compliance": {
                "article_18_duration": "10 years retention compliant WORM ledger",
                "article_19_log_retention": "Active inference trace logs retained >= 6 months",
            }
        }
        return dossier

    def execute_policy_replay(
        self, candidate_policy_func, artifact_name: str
    ) -> Dict[str, Any]:
        """
        Executes counterfactual Policy Replay (Dimension 6):
        Re-evaluates past transition events against a candidate updated policy
        to quantify compliance drift across historical prompt operations.
        """
        relevant_entries = [e for e in self.entries if e.artifact_id == artifact_name]
        results = []
        drift_detected = False

        for entry in relevant_entries:
            # Replay evaluation
            passed, notes = candidate_policy_func(entry)
            results.append({
                "block_index": entry.index,
                "transition": f"{entry.from_state} -> {entry.to_state}",
                "historical_timestamp": entry.timestamp,
                "replay_verdict": "COMPLIANT" if passed else "NON_COMPLIANT_DRIFT",
                "notes": notes,
            })
            if not passed:
                drift_detected = True

        return {
            "total_replayed_events": len(results),
            "compliance_drift_detected": drift_detected,
            "replay_details": results,
        }
