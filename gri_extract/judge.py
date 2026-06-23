"""Optional QA judge for a generated obligation sheet.

Two layers:
  * static_checks(rows)  — deterministic, free, always runs (no network, no key).
  * llm_review(rows)     — optional, PROVIDER-AGNOSTIC. Calls any OpenAI-compatible
                           /chat/completions endpoint, so the user supplies ANY provider's
                           key. Configured via env (CLI overrides):
                               LLM_API_KEY   (required to enable; any provider)
                               LLM_BASE_URL  (default https://api.openai.com/v1)
                               LLM_MODEL     (default gpt-4o-mini)
                           Uses only the Python standard library — no provider SDK.

The judge FLAGS rows for human review; it never edits the sheet.
"""
from __future__ import annotations
import json
import os
import urllib.request
from dataclasses import dataclass

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"


@dataclass
class Finding:
    sr_no: int
    code: str
    column: str
    issue: str
    severity: str          # "low" | "medium" | "high"
    source: str            # "static" | "llm"


# --------------------------------------------------------------------------- #
# Layer 1 — deterministic static checks (always available)
# --------------------------------------------------------------------------- #
def _parent_code(code: str) -> str | None:
    """Immediate parent of an E-code: 'GRI-303-3-a.-i.' -> 'GRI-303-3-a.'; a top-level
    item ('GRI-303-3-a.', 'GRI-303-3-2.2.1') -> its disclosure 'GRI-303-3'."""
    return code.rsplit("-", 1)[0] if code.count("-") > 2 else None


def static_checks(rows) -> list[Finding]:
    findings: list[Finding] = []
    seen_codes: dict[str, int] = {}
    present = {r.code for r in rows}

    for r in rows:
        # (1) quantitative row missing a unit
        if r.metric_category == "Quantitative" and str(r.unit).strip() in ("", "-"):
            findings.append(Finding(r.sr_no, r.code, "Unit of Measurement",
                                    "Quantitative metric has no unit of measurement.",
                                    "medium", "static"))
        # (2) duplicate reporting code
        if r.code in seen_codes:
            findings.append(Finding(r.sr_no, r.code, "Metric/ Reporting Code",
                                    f"Duplicate reporting code (first seen at Sr No {seen_codes[r.code]}).",
                                    "low", "static"))
        else:
            seen_codes[r.code] = r.sr_no
        # (3) sub-item whose parent stem is absent (e.g. '...-a.-i.' but no '...-a.')
        stem = r.code.rsplit("-", 1)[0]
        if r.code.count("-") > 3 and stem not in present:
            findings.append(Finding(r.sr_no, r.code, "Metric/ Reporting Code",
                                    f"Sub-item present but its parent stem '{stem}' is missing.",
                                    "low", "static"))

    # (4) deontic odd-one-out: among IMMEDIATE siblings (same parent code, group >=3),
    #     flag a lone Voluntary-vs-mandatory mismatch. Compare by FAMILY so a legitimately
    #     Conditional Mandatory sibling (still mandatory-family) is NOT flagged.
    def _family(t: str) -> str:
        return "voluntary" if t == "Voluntary" else "mandatory"
    groups: dict[str, list] = {}
    for r in rows:
        pc = _parent_code(r.code)
        if pc is not None:
            groups.setdefault(pc, []).append(r)
    for pc, group in groups.items():
        if len(group) < 3:
            continue
        from collections import Counter as _C
        counts = _C(_family(g.disclosure_type) for g in group)
        for g in group:
            if counts[_family(g.disclosure_type)] == 1:   # lone family outlier
                findings.append(Finding(g.sr_no, g.code, "Disclosure Type",
                                        f"'{g.disclosure_type}' is the lone outlier among siblings "
                                        f"under {pc}.", "low", "static"))
    return findings


# --------------------------------------------------------------------------- #
# Layer 2 — optional, provider-agnostic LLM review
# --------------------------------------------------------------------------- #
def judge_available(api_key: str | None = None) -> tuple[bool, str]:
    if api_key or os.environ.get("LLM_API_KEY"):
        return True, ""
    return False, "LLM_API_KEY not set (export any provider's key to enable --judge)"


_SYSTEM = (
    "You are a meticulous QA reviewer for a regulatory obligation register. "
    "You are given rows extracted from a standards PDF. Flag rows that look wrong or "
    "inconsistent (e.g. a 'should'/recommendation marked Mandatory, a quantitative metric "
    "with no unit, a misclassified data type, or text that doesn't match its code). "
    'Respond with ONLY a JSON object of this exact shape, no prose: '
    '{"findings":[{"sr_no":<int>,"code":"<str>","column":"<str>",'
    '"issue":"<short str>","severity":"low|medium|high"}]}'
)


def _extract_json(text: str) -> str:
    """Return the first balanced {...} object from text (tolerant of code fences/prose)."""
    start = text.find("{")
    if start == -1:
        return "{}"
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return text[start:]


def llm_review(rows, *, base_url: str, api_key: str, model: str) -> list[Finding]:
    payload = [{"sr_no": r.sr_no, "code": r.code, "disclosure_type": r.disclosure_type,
                "category": r.metric_category, "unit": r.unit, "text": r.metric_4}
               for r in rows]
    body = {
        "model": model,
        "temperature": 0,
        "max_tokens": 4000,
        "response_format": {"type": "json_object"},  # honored by most; harmless if ignored
        "messages": [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": "Review these rows:\n" + json.dumps(payload)},
        ],
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
        content = data["choices"][0]["message"]["content"]
        raw = json.loads(_extract_json(content)).get("findings", [])
    except Exception as e:   # HTTP, timeout, or parse — never crash the run
        print(f"[judge] LLM review failed ({type(e).__name__}); continuing with static checks only.")
        return []
    out: list[Finding] = []
    for f in raw:
        try:
            out.append(Finding(int(f["sr_no"]), str(f.get("code", "")),
                               str(f.get("column", "")), str(f.get("issue", "")),
                               str(f.get("severity", "low")), "llm"))
        except (KeyError, ValueError, TypeError):
            continue
    return out


def _print_report(findings: list[Finding]) -> None:
    if not findings:
        print("[judge] No issues flagged.")
        return
    print(f"\n[judge] {len(findings)} row(s) flagged for review:")
    for f in sorted(findings, key=lambda x: (x.source, x.sr_no)):
        print(f"  ({f.source:6}/{f.severity:6}) Sr {f.sr_no} {f.code} [{f.column}]: {f.issue}")


def run_judge(rows, *, use_llm: bool = False, base_url: str | None = None,
              api_key: str | None = None, model: str | None = None) -> list[Finding]:
    base_url = base_url or os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL)
    api_key = api_key or os.environ.get("LLM_API_KEY")
    model = model or os.environ.get("LLM_MODEL", DEFAULT_MODEL)
    findings = static_checks(rows)
    if use_llm:
        ok, reason = judge_available(api_key)
        if ok:
            findings += llm_review(rows, base_url=base_url, api_key=api_key, model=model)
        else:
            print(f"[judge] LLM review skipped: {reason}")
    _print_report(findings)
    return findings
