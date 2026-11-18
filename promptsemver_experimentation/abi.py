"""
Part A: PromptABI, the decidable interface contract (paper Section 4.2).

CompatibleABI(A_old, A_new) checks Rules 1-4 with set lookups only, so it runs in
time linear in the interface size and makes zero model calls (Theorem 1).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Tuple


@dataclass(frozen=True)
class InputParam:
    type: str
    required: bool


@dataclass(frozen=True)
class PromptABI:
    """A = <I, O, T_tools, C_model>."""

    inputs: Dict[str, InputParam]
    output_labels: FrozenSet[str]
    tools: Dict[str, str] = field(default_factory=dict)  # name -> signature string
    min_context_window: int = 0
    modalities: FrozenSet[str] = frozenset({"text"})

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptABI":
        inputs = {
            name: InputParam(type=spec["type"], required=bool(spec.get("required", True)))
            for name, spec in (data.get("inputs") or {}).items()
        }
        constraints = data.get("constraints") or {}
        return cls(
            inputs=inputs,
            output_labels=frozenset(data["output_labels"]),
            tools=dict(data.get("tools") or {}),
            min_context_window=int(constraints.get("min_context_window", 0)),
            modalities=frozenset(constraints.get("modalities", ["text"])),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "inputs": {k: {"type": v.type, "required": v.required} for k, v in sorted(self.inputs.items())},
            "output_labels": sorted(self.output_labels),
            "tools": dict(sorted(self.tools.items())),
            "constraints": {
                "min_context_window": self.min_context_window,
                "modalities": sorted(self.modalities),
            },
        }


def abi_compatible(old: PromptABI, new: PromptABI) -> Tuple[bool, List[str]]:
    """Return (compatible, reasons). Empty reasons means A_new is a subtype of A_old."""
    reasons: List[str] = []

    # Rule 1: input contravariance (precondition weakening)
    for name, param in old.inputs.items():
        if name not in new.inputs:
            reasons.append(f"Rule 1: input '{name}' removed")
        elif new.inputs[name].type != param.type:
            reasons.append(f"Rule 1: input '{name}' type {param.type} -> {new.inputs[name].type}")
    for name, param in new.inputs.items():
        if name not in old.inputs and param.required:
            reasons.append(f"Rule 1: new required input '{name}'")

    # Rule 2: output covariance (postcondition strengthening): L_old subset of L_new
    lost = old.output_labels - new.output_labels
    if lost:
        reasons.append(f"Rule 2: output labels removed or renamed: {sorted(lost)}")

    # Rule 3: tool manifest subset preservation (same name, same signature)
    for name, signature in old.tools.items():
        if name not in new.tools:
            reasons.append(f"Rule 3: tool '{name}' removed")
        elif new.tools[name] != signature:
            reasons.append(f"Rule 3: tool '{name}' signature changed")

    # Rule 4: execution constraint monotonicity
    if new.min_context_window > old.min_context_window:
        reasons.append(
            f"Rule 4: minimum context window raised {old.min_context_window} -> {new.min_context_window}"
        )
    if not old.modalities <= new.modalities:
        reasons.append(f"Rule 4: modalities dropped: {sorted(old.modalities - new.modalities)}")

    return (not reasons, reasons)


def labels_expanded(old: PromptABI, new: PromptABI) -> bool:
    """L_old is a strict subset of L_new (capability expansion, MINOR evidence)."""
    return old.output_labels < new.output_labels


def time_abi_check_us(old: PromptABI, new: PromptABI, repeats: int = 2000) -> float:
    """Median wall-clock time of one CompatibleABI evaluation, in microseconds."""
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        abi_compatible(old, new)
        samples.append((time.perf_counter() - t0) * 1e6)
    samples.sort()
    return samples[len(samples) // 2]
