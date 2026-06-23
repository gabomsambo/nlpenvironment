"""Assemble ObligationRows from the parsed tree and write the 19-column workbook."""
from __future__ import annotations

import openpyxl

from . import config
from .models import ObligationRow
from .pdf_parse import parse_document, detect_metadata
from .tree_build import build_tree
from .classify import classify_disclosure_type, classify_lmn, lookup_guidance
from .granularity import metrics_g_to_j
from .profiles import GRI, RegulationProfile


def build_rows(pdf_path: str, *, profile: RegulationProfile = GRI,
               source_date: str | None = None,
               sector: str | None = None) -> list[ObligationRow]:
    items, guidance = parse_document(pdf_path, profile)
    meta = detect_metadata(pdf_path, items, source_date=source_date,
                           sector=sector, profile=profile)
    _groups, row_nodes = build_tree(items)
    rows: list[ObligationRow] = []
    for sr, node in enumerate(row_nodes, start=1):
        g, h, i, j = metrics_g_to_j(node)
        k = classify_disclosure_type(node, profile)
        cat, allowed, unit = classify_lmn(node, profile)
        rows.append(ObligationRow(
            framework=meta.framework, standard=meta.standard, reg_ref=meta.standard,
            ref_paragraph=node.ref_paragraph, code=node.code, sector=meta.sector,
            metric_1=g, metric_2=h, metric_3=i, metric_4=j,
            disclosure_type=k, metric_category=cat, allowed_values=allowed, unit=unit,
            guidance=lookup_guidance(node, guidance),
            source_date=meta.source_date, source_page=node.source_page,
            source_link=config.SOURCE_LINK, sr_no=sr,
        ))
    return rows


def rows_to_workbook(rows: list[ObligationRow]) -> openpyxl.Workbook:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cleaned - GRI-303"
    ws.append(config.COLUMNS)
    for r in rows:
        ws.append(r.as_cells())
    return wb


def write_xlsx(pdf_path: str, out_path: str, *, profile: RegulationProfile = GRI,
               source_date: str | None = None, sector: str | None = None) -> int:
    rows = build_rows(pdf_path, profile=profile, source_date=source_date, sector=sector)
    rows_to_workbook(rows).save(out_path)
    return len(rows)
