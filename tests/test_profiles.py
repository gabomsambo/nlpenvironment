"""The RegulationProfile must preserve GRI behavior (it holds the old hardcoded values)."""
import os
import pytest

from gri_extract.profiles import GRI, PROFILES, RegulationProfile
from gri_extract.pdf_parse import parse_document
from gri_extract.classify import classify_lmn
from gri_extract.tree_build import Node
from gri_extract.config import BAND_REQUIREMENTS

PDF = os.path.join(os.path.dirname(__file__), "..", "GRI 303_ Water and Effluents 2018 1.pdf")


def test_gri_registered():
    assert PROFILES["gri"] is GRI
    assert GRI.framework == "GRI"


@pytest.mark.skipif(not os.path.exists(PDF), reason="GRI 303 PDF not present")
def test_parse_default_equals_explicit_profile():
    a_items, a_g = parse_document(PDF)
    b_items, b_g = parse_document(PDF, profile=GRI)
    assert len(a_items) == len(b_items)
    assert [(i.disclosure, i.marker, i.is_intro) for i in a_items] == \
           [(i.disclosure, i.marker, i.is_intro) for i in b_items]
    assert a_g == b_g


def _node(text, marker="a.", parent=None):
    return Node("303-3", BAND_REQUIREMENTS, marker, text, f"GRI-303-3-{marker}",
                "GRI-303-3", "11", parent=parent)


def test_unit_rules_via_profile_match_documented_cases():
    assert classify_lmn(_node("Total water withdrawal from all areas in megaliters.")) == \
        ("Quantitative", "Amount", "m3")
    assert classify_lmn(_node("whether the profile of the receiving waterbody was considered.")) == \
        ("Qualitative", "Yes/ No - Text", "-")
    assert classify_lmn(_node("number of incidents of non-compliance.")) == \
        ("Quantitative", "Number", "Number")
    assert classify_lmn(_node("Percentage of suppliers ...")) == \
        ("Quantitative", "Percentage", "Percentage")
    assert classify_lmn(_node("Any contextual information.")) == ("Qualitative", "Text", "-")


def test_profile_is_frozen():
    with pytest.raises(Exception):
        GRI.framework = "X"   # frozen dataclass
