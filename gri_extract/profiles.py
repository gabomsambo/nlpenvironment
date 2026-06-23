"""RegulationProfile — the thin per-regulation config.

All the knobs that vary between regulations live here, so adding a new regulation means
writing a new RegulationProfile, not editing the parser/classifier. Today we ship one
profile (GRI); it holds the exact values previously hardcoded across the modules, so
behaviour is unchanged.

Three buckets of knobs (see RESULTS.md / PROJECT_BRIEF.md):
  1. vocabulary / regexes  — easy to generalize
  2. gazetteers + unit rules — easy to generalize
  3. geometry / typography thresholds — centralized here, but a brand-new document layout
     will still need calibration (static coordinates do not transfer for free).
"""
from __future__ import annotations
import re
from dataclasses import dataclass

from .config import ADVISORY_CUES, CONDITION_CUES, SOURCE_LINK, SECTOR


@dataclass(frozen=True)
class UnitRule:
    """One L/M/N classification rule. `kind` selects how `pattern` is tested:
       startswith / regex / contains  -> tested against the clause's own text
       contains_with_parent           -> tested against clause text + its parent's text
    First matching rule wins; if none match, the profile's default_lmn is used.
    """
    kind: str
    pattern: str
    category: str   # column L
    allowed: str    # column M
    unit: str       # column N


@dataclass(frozen=True)
class RegulationProfile:
    key: str
    framework: str
    # --- bucket 1: vocabulary / regexes (compiled) ---
    marker_re: re.Pattern
    report_intro_re: re.Pattern
    disclosure_re: re.Pattern
    guidance_for_re: re.Pattern
    band_label_re: re.Pattern
    title_re: re.Pattern
    specific_cond_re: re.Pattern
    compilation_label: str        # matched case-insensitively at line start
    background_label: str         # matched exactly
    running_header_prefix: str    # lines starting with this are the repeated page header
    # --- bucket 3: geometry / typography thresholds ---
    disclosure_min_size: float    # a disclosure heading is larger than this
    band_label_x_max: float       # sidebar band labels sit left of this x
    band_label_size_max: float    # ...and are smaller than this
    page_number_x_max: float      # the printed page number sits left of this x
    row_tol: float                # y tolerance grouping spans into a visual row
    band_tol: float               # reserved: vertical slack for band assignment
    # --- bucket 2: classification ---
    advisory_cues: tuple
    condition_cues: tuple
    unit_rules: tuple             # ordered UnitRule[]
    default_lmn: tuple            # (category, allowed, unit) when no unit rule matches
    # --- constants ---
    source_link: str
    default_sector: str
    default_date_fallback: str | None


# ---------------------------------------------------------------------------
# GRI profile — exact values previously hardcoded in pdf_parse.py / classify.py.
# ---------------------------------------------------------------------------
GRI = RegulationProfile(
    key="gri",
    framework="GRI",
    marker_re=re.compile(
        r"^(?:[a-z][.)]|[ivxlcdm]+[.)]|\d+(?:\.\d+)+\.?|\d+\.)$", re.IGNORECASE),
    report_intro_re=re.compile(r"report the following(?: additional)? information", re.I),
    disclosure_re=re.compile(r"\bDisclosure\s+(\d+-\d+)\b"),
    guidance_for_re=re.compile(r"Guidance for (?:Disclosure|clause)\s+([0-9a-z.\-]+)", re.I),
    band_label_re=re.compile(r"^(REQUIREMENTS|RECOMMENDATIONS|GUIDANCE)$"),
    title_re=re.compile(r"\b([A-Z]{2,5})\s+(\d+)\s*:\s*(.+?)\s+((?:19|20)\d{2})\b"),
    specific_cond_re=re.compile(r"\b(if|unless|provided that|in the event)\b", re.I),
    compilation_label="compilation requirements",
    background_label="Background",
    running_header_prefix="GRI",
    disclosure_min_size=12.0,
    band_label_x_max=70.0,
    band_label_size_max=8.5,
    page_number_x_max=57.0,
    row_tol=3.0,
    band_tol=8.0,
    advisory_cues=ADVISORY_CUES,
    condition_cues=CONDITION_CUES,
    unit_rules=(
        UnitRule("startswith", "whether", "Qualitative", "Yes/ No - Text", "-"),
        UnitRule("regex", r"\bnumber of\b", "Quantitative", "Number", "Number"),
        UnitRule("startswith", "number", "Quantitative", "Number", "Number"),
        UnitRule("contains", "percentage", "Quantitative", "Percentage", "Percentage"),
        UnitRule("contains_with_parent", "megaliter", "Quantitative", "Amount", "m3"),
        UnitRule("contains_with_parent", "megalitre", "Quantitative", "Amount", "m3"),
        UnitRule("contains_with_parent", "in cubic", "Quantitative", "Amount", "m3"),
    ),
    default_lmn=("Qualitative", "Text", "-"),
    source_link=SOURCE_LINK,
    default_sector=SECTOR,
    default_date_fallback=None,
)

PROFILES = {GRI.key: GRI}
