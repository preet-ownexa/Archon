"""
Prompt artifacts P = <T_body, A, M_spec, K> loaded from prompts/*.yaml, with the
content digest H(P) = SHA-256(canonical(P)) from paper Section 4.1.
"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from .abi import PromptABI

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def _canonical_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in text.split("\n")).strip() + "\n"


@dataclass(frozen=True)
class PromptArtifact:
    id: str
    version: str
    parent: Optional[str]
    edit: str
    declared_bump: Optional[str]
    abi: PromptABI
    system: str
    user_template: str
    short: Optional[str] = None  # display name only; not part of the digest

    @property
    def digest(self) -> str:
        canonical = json.dumps(
            {
                "abi": self.abi.to_dict(),
                "system": _canonical_text(self.system),
                "user": _canonical_text(self.user_template),
            },
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def render_user(self, ticket_text: str) -> str:
        return self.user_template.replace("{ticket_text}", ticket_text).strip()

    def output_schema(self) -> Dict:
        """JSON schema that constrains decoding to exactly the ABI label set."""
        return {
            "type": "object",
            "properties": {"label": {"type": "string", "enum": sorted(self.abi.output_labels)}},
            "required": ["label"],
            "additionalProperties": False,
        }


def load_prompt(path: Path) -> PromptArtifact:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return PromptArtifact(
        id=data["id"],
        version=str(data["version"]),
        parent=data.get("parent"),
        edit=data["edit"],
        declared_bump=data.get("declared_bump"),
        abi=PromptABI.from_dict(data["abi"]),
        system=data["system"],
        user_template=data["user"],
        short=data.get("short"),
    )


def load_chain(prompts_dir: Path = PROMPTS_DIR) -> Dict[str, object]:
    """Return {'baseline': PromptArtifact, 'edits': [E1..E4]} sorted by id."""
    artifacts = [load_prompt(p) for p in sorted(prompts_dir.glob("*.yaml"))]
    baselines = [a for a in artifacts if a.parent is None]
    if len(baselines) != 1:
        raise ValueError(f"expected exactly one baseline prompt, found {len(baselines)}")
    edits: List[PromptArtifact] = sorted((a for a in artifacts if a.parent), key=lambda a: a.id)
    return {"baseline": baselines[0], "edits": edits}
