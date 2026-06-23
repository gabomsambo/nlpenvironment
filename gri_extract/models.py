"""Dataclasses for the parse -> tree -> row pipeline."""
from __future__ import annotations
from dataclasses import dataclass, field

from .config import COLUMNS


@dataclass
class DocMeta:
    """Per-document metadata, auto-detected (with optional overrides)."""
    framework: str       # column A, e.g. "GRI"
    standard: str        # columns B & C, e.g. "GRI-303"
    source_date: str     # column P, e.g. "JUNE, 2018" (or the year from the title)
    sector: str          # column F, e.g. "All Sectors"


@dataclass
class TextLine:
    """A single rendered text line with geometry (from PyMuPDF)."""
    text: str
    x0: float
    x1: float
    y0: float
    size: float
    bold: bool
    pdf_index: int
    source_page: str


@dataclass
class ParsedItem:
    """A logical clause recovered from the PDF: a marker + its text at one indent level."""
    disclosure: str           # "303-1"
    band: str                 # one of config band names
    marker: str | None        # "a.", "i.", "2.1", "2.2.1", or None for band intros
    marker_x: float           # left-x of the marker (drives stack-based nesting)
    text: str                 # clause text (marker stripped)
    source_page: str
    y0: float                 # for ordering / parent lookup
    pdf_index: int
    is_intro: bool = False    # True for the band lead-in ("...shall report the following:")


@dataclass
class Node:
    """An obligation node in the disclosure tree (built from ParsedItem)."""
    item: ParsedItem
    code: str                 # column E, e.g. "GRI-303-2-a.-i."
    ref_paragraph: str        # column D, e.g. "GRI-303-2"
    parent: "Node | None" = None
    children: list = field(default_factory=list)

    @property
    def text(self) -> str:
        return self.item.text

    @property
    def band(self) -> str:
        return self.item.band


@dataclass
class ObligationRow:
    """One output row = the 19 columns A..S, in order."""
    framework: str
    standard: str
    reg_ref: str
    ref_paragraph: str
    code: str
    sector: str
    metric_1: str
    metric_2: str
    metric_3: str
    metric_4: str
    disclosure_type: str
    metric_category: str
    allowed_values: str
    unit: str
    guidance: str
    source_date: str
    source_page: str
    source_link: str
    sr_no: int

    def as_cells(self) -> list:
        """Return the 19 values in column order A..S."""
        return [
            self.framework, self.standard, self.reg_ref, self.ref_paragraph,
            self.code, self.sector, self.metric_1, self.metric_2, self.metric_3,
            self.metric_4, self.disclosure_type, self.metric_category,
            self.allowed_values, self.unit, self.guidance, self.source_date,
            self.source_page, self.source_link, self.sr_no,
        ]


assert len(COLUMNS) == 19  # schema sanity
