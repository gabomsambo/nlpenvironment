"""Parser-level tests against the real GRI 303 PDF."""
import os
import pytest

from gri_extract.pdf_parse import parse_document, detect_metadata, RE_MARKER

PDF = os.path.join(os.path.dirname(__file__), "..", "GRI 303_ Water and Effluents 2018 1.pdf")
pytestmark = pytest.mark.skipif(not os.path.exists(PDF), reason="GRI 303 PDF not present")


@pytest.fixture(scope="module")
def parsed():
    return parse_document(PDF)


def test_marker_regex_lettered_and_numbered():
    assert RE_MARKER.match("a.")
    assert RE_MARKER.match("iv.")
    assert RE_MARKER.match("2.1")
    assert RE_MARKER.match("1.2.1")
    assert RE_MARKER.match("1.")
    # not markers
    assert not RE_MARKER.match("a")          # bare letter (prose)
    assert not RE_MARKER.match("water.")


def test_disclosures_and_pages(parsed):
    items, _ = parsed
    discs = {it.disclosure for it in items}
    assert {"303-1", "303-2", "303-3", "303-4", "303-5"} <= discs
    # 303-1 lives on printed page 8 (PDF index 7 -> offset +1)
    p1 = [it for it in items if it.disclosure == "303-1"]
    assert p1[0].source_page == "8"


def test_lettered_items_extracted(parsed):
    items, _ = parsed
    markers_303_2 = [it.marker for it in items
                     if it.disclosure == "303-2" and not it.is_intro]
    assert markers_303_2 == ["a.", "i.", "ii.", "iii.", "iv."]


def test_guidance_collected(parsed):
    _, guidance = parsed
    assert any(k.startswith("303-1") for k in guidance)
    assert all(v.strip() for v in guidance.values())


def test_metadata_autodetect(parsed):
    items, _ = parsed
    meta = detect_metadata(PDF, items)
    assert meta.framework == "GRI"
    assert meta.standard == "GRI-303"          # auto-detected, not hardcoded
    assert meta.source_date == "2018"          # year from title (no override given)
    assert meta.sector == "All Sectors"


def test_metadata_date_override(parsed):
    items, _ = parsed
    meta = detect_metadata(PDF, items, source_date="JUNE, 2018")
    assert meta.source_date == "JUNE, 2018"
    assert meta.standard == "GRI-303"
