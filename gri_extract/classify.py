"""Surface-cue classification of obligation nodes into columns K, L, M, N, and Guidance (O).

Gazetteers, the specific-condition pattern, and the unit rules all come from the
RegulationProfile (default: GRI), so a new regulation tunes them in its profile.
"""
from __future__ import annotations
import re

from .config import MANDATORY_BANDS, BAND_RECOMMENDATIONS
from .profiles import GRI, RegulationProfile
from .tree_build import Node


def _has_specific_condition(text: str, profile: RegulationProfile) -> bool:
    s = text.lower()
    for gate in profile.condition_cues:        # drop the generic gates first
        s = s.replace(gate, " ")
    return bool(profile.specific_cond_re.search(s))


def classify_disclosure_type(node: Node, profile: RegulationProfile = GRI) -> str:
    """Column K: Mandatory / Voluntary / Conditional Mandatory.

    Rules (GRI / RFC 2119 / ISO drafting conventions):
      * RECOMMENDATIONS band / advisory wording -> Voluntary.
      * Mandatory-band sub-item whose parent or self carries a conditional gate
        ("if applicable" etc.) -> Conditional Mandatory.
      * Any mandatory-band item carrying a SPECIFIC condition in its own text -> Conditional.
    """
    if node.band == BAND_RECOMMENDATIONS:
        return "Voluntary"
    if node.band in MANDATORY_BANDS:
        own = node.text.lower()
        parent = (node.parent.text.lower() if node.parent else "")
        cues = profile.condition_cues
        gate = any(c in own for c in cues) or any(c in parent for c in cues)
        if node.parent is not None and gate:
            return "Conditional Mandatory"
        if _has_specific_condition(node.text, profile):
            return "Conditional Mandatory"
        return "Mandatory"
    if any(cue in node.text.lower() for cue in profile.advisory_cues):
        return "Voluntary"
    return "Mandatory"


def classify_lmn(node: Node, profile: RegulationProfile = GRI) -> tuple[str, str, str]:
    """Columns L (category), M (allowed values), N (unit). First matching unit rule wins."""
    own = node.text.lower().strip()
    parent = (node.parent.text.lower() if node.parent else "")
    combined = own + " " + parent
    for rule in profile.unit_rules:
        hit = (
            (rule.kind == "startswith" and own.startswith(rule.pattern)) or
            (rule.kind == "regex" and re.search(rule.pattern, own, re.I)) or
            (rule.kind == "contains" and rule.pattern in own) or
            (rule.kind == "contains_with_parent" and rule.pattern in combined)
        )
        if hit:
            return (rule.category, rule.allowed, rule.unit)
    return profile.default_lmn


def _norm_target(code: str) -> str:
    """'GRI-303-1-b.' -> '303-1-b' for matching guidance keys."""
    s = code
    if s.startswith("GRI-"):
        s = s[4:]
    return s.replace(".", "").rstrip("-").lower()


def lookup_guidance(node: Node, guidance: dict[str, str]) -> str:
    """Column O: most specific matching 'Guidance for Disclosure ...' block, else '-'."""
    norm = {_norm_target(k): v for k, v in guidance.items()}
    candidates = [node.code]
    p = node.parent
    while p is not None:
        candidates.append(p.code)
        p = p.parent
    candidates.append(node.ref_paragraph)
    for c in candidates:
        v = norm.get(_norm_target(c))
        if v:
            return v
    return "-"
