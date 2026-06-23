"""Layout-aware extraction of a GRI standards PDF into ordered ParsedItems + guidance.

All regulation-specific knobs (regexes, geometry thresholds, vocabulary) come from a
RegulationProfile (default: GRI). The functions are profile-driven so a new regulation is
a new profile, not new parser code.

Key geometry facts for this document (verified on GRI 303):
  * Band labels (REQUIREMENTS/RECOMMENDATIONS/GUIDANCE) live in a left sidebar at
    x0 ~= 57, size ~= 7.5pt, uppercase. Their y marks where the band starts.
  * A list marker ("a.", "i.", "2.2.1") and the FIRST line of its text share the same
    y; the marker is at a smaller x. So we group lines into y-rows and split.
  * Deeper nesting => larger marker x (used for stack-based tree building downstream).
  * The printed page number is a standalone integer near the top-left (x0 ~= 26).
"""
from __future__ import annotations
import re
from collections import Counter

import pymupdf

from . import config
from .config import (
    BAND_REQUIREMENTS, BAND_RECOMMENDATIONS, BAND_GUIDANCE,
    BAND_COMPILATION, BAND_BACKGROUND,
)
from .models import TextLine, ParsedItem, DocMeta
from .profiles import GRI, RegulationProfile

RE_INT = re.compile(r"^\d{1,4}$")     # generic page-number matcher (not regulation-specific)
RE_MARKER = GRI.marker_re             # back-compat alias for tests


def _is_bold(span) -> bool:
    return bool(span["flags"] & 16) or "bold" in span["font"].lower()


def _page_lines(page, pdf_index: int, source_page: str) -> list[TextLine]:
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            txt = "".join(s["text"] for s in line["spans"]).strip()
            if not txt:
                continue
            s0 = line["spans"][0]
            x0, y0, x1, _ = line["bbox"]
            out.append(TextLine(txt, x0, x1, y0, s0["size"], _is_bold(s0),
                                pdf_index, source_page))
    return out


def _printed_page_number(page, pdf_index: int, profile: RegulationProfile) -> str:
    """Standalone integer near the top/bottom margin (x far left). Fallback: index+1."""
    cands = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for line in b["lines"]:
            t = "".join(s["text"] for s in line["spans"]).strip()
            x0 = line["bbox"][0]
            if RE_INT.fullmatch(t) and x0 < profile.page_number_x_max:
                cands.append(t)
    return cands[0] if cands else str(pdf_index + 1)


def _group_rows(body: list[TextLine], profile: RegulationProfile) -> list[dict]:
    """Group body lines into visual y-rows; split the leading marker from its text."""
    tol = profile.row_tol
    body = sorted(body, key=lambda l: (round(l.y0 / tol), l.x0))
    rows: list[dict] = []
    i = 0
    while i < len(body):
        ln = body[i]
        row_lines = [ln]
        j = i + 1
        while j < len(body) and abs(body[j].y0 - ln.y0) <= tol:
            row_lines.append(body[j])
            j += 1
        row_lines.sort(key=lambda l: l.x0)
        marker = marker_x = None
        text_parts = []
        for k, rl in enumerate(row_lines):
            if marker is None and k == 0 and profile.marker_re.match(rl.text) and (rl.x1 - rl.x0) < 30:
                marker, marker_x = rl.text, rl.x0
            else:
                text_parts.append(rl.text)
        text = " ".join(text_parts).strip()
        text_x = row_lines[0].x0 if marker is None else (
            row_lines[1].x0 if len(row_lines) > 1 else marker_x)
        rows.append({"y": ln.y0, "src_page": ln.source_page, "pdf_index": ln.pdf_index,
                     "marker": marker, "marker_x": marker_x, "text_x": text_x, "text": text})
        i = j
    return rows


# Event kinds for the y-ordered timeline
_DISCLOSURE, _BAND, _GHEAD, _ROW = "DISC", "BAND", "GHEAD", "ROW"


def parse_document(pdf_path: str, profile: RegulationProfile = GRI):
    """Return (items, guidance):
       items    : ordered list[ParsedItem] (obligation bands only),
       guidance : dict[target_code] -> guidance text (target like '303-1', '303-1-b').

    Band & disclosure state persist across page boundaries (guidance sections spill
    onto pages with no band label of their own).
    """
    doc = pymupdf.open(pdf_path)
    items: list[ParsedItem] = []
    guidance: dict[str, list[str]] = {}

    current_disclosure: str | None = None
    current_band = BAND_BACKGROUND
    current_gtarget: str | None = None
    cur: ParsedItem | None = None   # clause being accumulated

    for idx, page in enumerate(doc):
        src_page = _printed_page_number(page, idx, profile)
        events: list[tuple[float, str, object]] = []
        body: list[TextLine] = []
        for ln in _page_lines(page, idx, src_page):
            t = ln.text
            if t.startswith(profile.running_header_prefix) or (
                    RE_INT.fullmatch(t) and ln.x0 < profile.page_number_x_max):
                continue
            m = profile.disclosure_re.search(t)
            if m and ln.size > profile.disclosure_min_size:
                events.append((ln.y0, _DISCLOSURE, m.group(1)))
                continue
            if ln.x0 < profile.band_label_x_max and ln.size < profile.band_label_size_max \
                    and profile.band_label_re.match(t):
                events.append((ln.y0, _BAND, t))
                continue
            if t.lower().startswith(profile.compilation_label):
                events.append((ln.y0, _BAND, BAND_COMPILATION))
                continue
            if t == profile.background_label:
                events.append((ln.y0, _BAND, BAND_BACKGROUND))
                continue
            gm = profile.guidance_for_re.search(t)
            if gm and ln.bold:
                events.append((ln.y0, _GHEAD, gm.group(1)))
                continue
            body.append(ln)

        for r in _group_rows(body, profile):
            events.append((r["y"], _ROW, r))
        # stable y-order; control events slightly before rows at the same y
        events.sort(key=lambda e: (e[0], 0 if e[1] != _ROW else 1))

        for y, kind, payload in events:
            if kind == _DISCLOSURE:
                current_disclosure = payload
                current_band = BAND_REQUIREMENTS
                current_gtarget = None
                cur = None
            elif kind == _BAND:
                current_band = payload
                cur = None
            elif kind == _GHEAD:
                current_gtarget = _normalize_target(payload, current_disclosure or "")
            else:  # _ROW
                r = payload
                marker, mtext = r["marker"], r["text"]
                if current_band in (BAND_GUIDANCE, BAND_BACKGROUND):
                    cur = None
                    if current_band == BAND_GUIDANCE and current_disclosure and mtext:
                        target = current_gtarget or current_disclosure
                        guidance.setdefault(target, []).append(mtext)
                    continue
                if not current_disclosure:
                    continue
                if marker is None:
                    if cur is not None and r["text_x"] >= cur.marker_x - 2:
                        cur.text = (cur.text + " " + mtext).strip()
                        continue
                    items.append(ParsedItem(current_disclosure, current_band, None,
                                            r["text_x"], mtext, r["src_page"], y,
                                            r["pdf_index"], is_intro=True))
                    cur = None
                    continue
                intro = bool(profile.report_intro_re.search(mtext))
                cur = ParsedItem(current_disclosure, current_band, marker, r["marker_x"],
                                 mtext, r["src_page"], y, r["pdf_index"], is_intro=intro)
                items.append(cur)
                if intro:
                    cur = None   # don't fold following clauses into an intro

    return items, {k: "\n".join(v) for k, v in guidance.items()}


def detect_metadata(pdf_path: str, items: list[ParsedItem], *,
                    source_date: str | None = None, framework: str | None = None,
                    sector: str | None = None, profile: RegulationProfile = GRI) -> DocMeta:
    """Auto-detect framework/standard/date from the document.

    Standard number is taken from the disclosure codes (most robust), cross-checked
    against the title line. The publication *month* is not present in the PDF, so the
    'Source as of Date' falls back to the title year unless an override is supplied.
    """
    doc = pymupdf.open(pdf_path)
    title_fw = title_num = title_year = None
    for idx in range(min(4, doc.page_count)):
        m = profile.title_re.search(doc[idx].get_text())
        if m:
            title_fw, title_num, _, title_year = m.group(1), m.group(2), m.group(3), m.group(4)
            break

    nums = [it.disclosure.split("-")[0] for it in items if it.disclosure]
    std_num = Counter(nums).most_common(1)[0][0] if nums else title_num

    fw = framework or title_fw or profile.framework
    standard = f"{fw}-{std_num}" if std_num else config.STANDARD
    date = source_date or title_year or profile.default_date_fallback or config.SOURCE_DATE
    return DocMeta(framework=fw, standard=standard, source_date=date,
                   sector=sector or profile.default_sector)


def _normalize_target(raw: str, disclosure: str) -> str:
    """Map a guidance-heading target to a code like '303-1' or '303-1-b'.
    Inputs look like '303-1', '303-1-b', '303-3-b', '2.5.1' (clause-only)."""
    raw = raw.strip().rstrip(".")
    if raw and raw[0].isdigit() and "-" in raw:
        return raw                      # already disclosure-qualified
    return f"{disclosure}-{raw}" if raw else disclosure
