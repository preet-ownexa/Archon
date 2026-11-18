"""
Archon Artifact & Dependency Plane:
- Content Canonicalization and SHA-256 Digest Addressability (Invariant I1)
- Static PromptABI Contract Analysis and Breaking Change Detection (Dimension 1)
- Prompt Bill of Materials (PBOM) Transitive Dependency Closure Validation (Invariant I7)
"""
from __future__ import annotations

import re
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .models import (
    GovernedPromptArtifact,
    PromptABI,
    PBOM,
    PBOMDependency,
    LifecycleState,
)


class ArtifactPlane:
    """Artifact and Dependency Plane Service (ARS / CDG / AUT)."""

    @staticmethod
    def load_manifest_from_yaml(path_or_str: str) -> GovernedPromptArtifact:
        """Parses an Archon GovernedPromptArtifact YAML manifest."""
        path = Path(path_or_str)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
        else:
            data = yaml.safe_load(path_or_str)

        meta = data.get("metadata", {})
        abi_data = data.get("promptABI", {})
        pbom_data = data.get("pbom", {})

        deps = []
        for d in pbom_data.get("dependencies", []):
            deps.append(
                PBOMDependency(
                    artifact_id=d["artifact_id"],
                    version=d["version"],
                    digest=d["digest"],
                    state=d["state"],
                )
            )

        prompt_abi = PromptABI(
            system_instruction=abi_data.get("system_instruction", ""),
            input_schema=abi_data.get("input_schema", {}),
            output_schema=abi_data.get("output_schema", {}),
            tools=tuple(abi_data.get("tools", ())),
            model_bounds=abi_data.get("model_bounds", {}),
            retrieval_binding=abi_data.get("retrieval_binding", {}),
        )

        pbom = PBOM(
            composition_type=pbom_data.get("composition_type", "SingleAgent"),
            dependencies=tuple(deps),
        )

        state_str = meta.get("lifecycle_state", "Draft")
        state_enum = LifecycleState(state_str)

        artifact = GovernedPromptArtifact(
            name=meta.get("name", "unknown"),
            version=meta.get("version", "0.1.0"),
            prompt_abi=prompt_abi,
            pbom=pbom,
            lifecycle_state=state_enum,
            declared_digest=meta.get("digest"),
            api_version=data.get("apiVersion", "archon.promptops.dev/v1alpha1"),
        )
        return artifact

    @staticmethod
    def check_static_abi_compatibility(
        old_abi: PromptABI, new_abi: PromptABI
    ) -> Tuple[bool, List[str]]:
        """
        Static PromptABI Subtyping Contract (PromptABI = <Sigma_in, Sigma_out, tools, Theta_model>).
        Decidable at commit time with 0 model calls:
          - Contravariant on inputs: New version must accept at least all inputs old accepted,
            and cannot introduce new mandatory inputs.
          - Covariant on outputs: New version must produce at least all required output fields
            expected by existing consumers.
          - Monotonic on tools: Authorized tool signatures cannot be silently removed.
        """
        reasons = []

        # 1. Inputs Check
        old_inputs = old_abi.input_schema.get("properties", {})
        old_required = set(old_abi.input_schema.get("required", []))
        new_inputs = new_abi.input_schema.get("properties", {})
        new_required = set(new_abi.input_schema.get("required", []))

        # Old required inputs cannot be removed from new schema
        for req in old_required:
            if req not in new_inputs:
                reasons.append(f"Required input '{req}' removed in new schema.")

        # New required inputs cannot be added unless old callers already had them
        for req in new_required:
            if req not in old_inputs and req not in old_required:
                reasons.append(f"New mandatory input '{req}' breaks backward compatibility.")

        # 2. Outputs Check
        old_out_req = set(old_abi.output_schema.get("required", []))
        new_out_req = set(new_abi.output_schema.get("required", []))
        missing_outs = old_out_req - new_out_req
        if missing_outs:
            reasons.append(f"Output schema dropped required fields: {sorted(list(missing_outs))}")

        # Check enum compatibility if present in output schema
        old_props = old_abi.output_schema.get("properties", {})
        new_props = new_abi.output_schema.get("properties", {})
        for prop_name, old_prop in old_props.items():
            if "enum" in old_prop and prop_name in new_props:
                old_enums = set(old_prop["enum"])
                new_enums = set(new_props[prop_name].get("enum", []))
                dropped_enums = old_enums - new_enums
                if dropped_enums:
                    reasons.append(
                        f"Output field '{prop_name}' narrowed enum values, dropping: {sorted(list(dropped_enums))}"
                    )

        # 3. Tools Check
        old_tools = set(old_abi.tools)
        new_tools = set(new_abi.tools)
        if not old_tools.issubset(new_tools):
            reasons.append(f"Tools removed: {sorted(list(old_tools - new_tools))}")

        is_compatible = len(reasons) == 0
        return is_compatible, reasons

    @staticmethod
    def validate_pbom_transitive_closure(pbom: PBOM) -> Tuple[bool, List[str]]:
        """
        Verifies Invariant I7 (Dependency Closure):
        Every active composite artifact version depends exclusively on sub-agent,
        tool, and knowledge base versions that reside in S_serve (Production).
        """
        violations = []
        for dep in pbom.dependencies:
            if dep.state != LifecycleState.PRODUCTION.value:
                violations.append(
                    f"Dependency '{dep.artifact_id}' (v{dep.version}) has unapproved state '{dep.state}'. Must be 'Production'."
                )
        return len(violations) == 0, violations

    @staticmethod
    def validate_input_data(abi: PromptABI, input_dict: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validates incoming client variables against PromptABI input_schema."""
        required = abi.input_schema.get("required", [])
        for req in required:
            if req not in input_dict:
                return False, f"Missing required input variable: '{req}'"

        props = abi.input_schema.get("properties", {})
        for key, val in input_dict.items():
            if key in props:
                spec = props[key]
                expected_type = spec.get("type")
                if expected_type == "string":
                    if not isinstance(val, str):
                        return False, f"Input '{key}' expected string, got {type(val).__name__}"
                    pattern = spec.get("pattern")
                    if pattern and not re.match(pattern, val):
                        return False, f"Input '{key}' string value '{val}' violates pattern '{pattern}'"
                elif expected_type == "number":
                    if not isinstance(val, (int, float)):
                        return False, f"Input '{key}' expected number, got {type(val).__name__}"
                    if "minimum" in spec and val < spec["minimum"]:
                        return False, f"Input '{key}' value {val} is below minimum {spec['minimum']}"
                    if "maximum" in spec and val > spec["maximum"]:
                        return False, f"Input '{key}' value {val} exceeds maximum {spec['maximum']}"
                elif expected_type == "integer":
                    if not isinstance(val, int) or isinstance(val, bool):
                        return False, f"Input '{key}' expected integer, got {type(val).__name__}"
                    if "minimum" in spec and val < spec["minimum"]:
                        return False, f"Input '{key}' value {val} is below minimum {spec['minimum']}"
                    if "maximum" in spec and val > spec["maximum"]:
                        return False, f"Input '{key}' value {val} exceeds maximum {spec['maximum']}"
        return True, None
