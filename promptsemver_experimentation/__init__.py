"""
PromptSemVer Experimentation Package.

Runs the paper's Baseline -> E1..E4 test case chain against a real Claude model:
PromptABI check (Part A), replicate noise floor, paired non-inferiority test and
power gate (Part B), the four-way SemVer verdict, and the promotion gate.
"""
from .abi import PromptABI, abi_compatible, labels_expanded
from .config import ConfigError, Settings, load_settings, make_client
from .stats import PairedTable, certify, paired_table, promotion_gate, required_n

__all__ = [
    "PromptABI", "abi_compatible", "labels_expanded",
    "ConfigError", "Settings", "load_settings", "make_client",
    "PairedTable", "certify", "paired_table", "promotion_gate", "required_n",
]
