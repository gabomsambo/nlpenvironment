"""Tests for the diff harness helpers + an end-to-end smoke test."""
import os
import openpyxl
import pytest

from diff_harness import _norm, _token_overlap, load_sheet, _index_by_code, CODE_HEADER

HERE = os.path.dirname(__file__)
PDF = os.path.join(HERE, "..", "GRI 303_ Water and Effluents 2018 1.pdf")
GOLD = os.path.join(HERE, "..", "GRI 303 Obligations 1.xlsx")


def test_norm_collapses_whitespace():
    assert _norm("a\n  b\t c ") == "a b c"
    assert _norm(None) == ""


def test_token_overlap():
    assert _token_overlap("a b c", "a b c") == 1.0
    assert _token_overlap("a b", "c d") == 0.0
    assert 0 < _token_overlap("a b c", "a b") < 1


@pytest.mark.skipif(not os.path.exists(GOLD), reason="gold xlsx not present")
def test_load_gold_finds_header_row_10():
    headers, rows = load_sheet(GOLD)
    assert "Reporting Framework" in headers
    assert CODE_HEADER in headers
    assert len(rows) > 50            # gold has ~78 data rows


@pytest.mark.skipif(not (os.path.exists(PDF) and os.path.exists(GOLD)), reason="inputs missing")
def test_end_to_end_deterministic_columns(tmp_path):
    from gri_extract.emit_xlsx import write_xlsx
    out = str(tmp_path / "out.xlsx")
    n = write_xlsx(PDF, out)
    assert n > 40

    _, gold = load_sheet(GOLD)
    _, gen = load_sheet(out)
    gi = _index_by_code(gold)
    gen_idx = _index_by_code(gen)

    # every gold code must be produced (no missing obligations)
    assert set(gi).issubset(set(gen_idx)), set(gi) - set(gen_idx)

    # deterministic columns are exact on paired rows
    det_cols = ["Reporting Framework", "Regulatory Standard", "Reference Paragraph",
                "Metric/ Reporting Code", "Reporting Metric Category", "Allowed Values",
                "Unit of Measurement", "Source Page"]
    bad = 0
    paired = 0
    for code, glist in gi.items():
        for gold_row, gen_row in zip(glist, gen_idx[code]):
            paired += 1
            for col in det_cols:
                if _norm(gold_row.get(col)) != _norm(gen_row.get(col)):
                    bad += 1
    assert paired > 40
    # allow a tiny slack; these columns should be essentially perfect
    assert bad == 0, f"{bad} deterministic-cell mismatches across {paired} rows"
