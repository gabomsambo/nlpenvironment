"""Unit tests for the surface-cue classifiers (K, L, M, N)."""
from gri_extract.tree_build import Node
from gri_extract.classify import classify_disclosure_type, classify_lmn
from gri_extract.config import (
    BAND_REQUIREMENTS, BAND_RECOMMENDATIONS, BAND_COMPILATION,
)


def mk(text, band=BAND_REQUIREMENTS, marker="a.", parent=None):
    return Node("303-3", band, marker, text, f"GRI-303-3-{marker}", "GRI-303-3",
                "11", parent=parent)


def test_mandatory_default():
    assert classify_disclosure_type(mk("A description of how ...")) == "Mandatory"


def test_voluntary_band():
    assert classify_disclosure_type(mk("An overview ...", band=BAND_RECOMMENDATIONS)) == "Voluntary"


def test_conditional_subitem_inherits_parent_gate():
    parent = mk("Total water withdrawal ... by the following sources, if applicable:")
    sub = mk("Surface water;", marker="i.", parent=parent)
    assert classify_disclosure_type(sub) == "Conditional Mandatory"


def test_conditional_specific_condition_top_level():
    n = mk("Change in water storage in megaliters, if water storage has been identified "
           "as having a significant water-related impact.", marker="c.")
    assert classify_disclosure_type(n) == "Conditional Mandatory"


def test_when_compiling_is_not_conditional():
    # Procedural "When compiling ..." (clause 2.1/2.3) must stay Mandatory, not Conditional.
    n = mk("When compiling the information specified in Disclosure 303-3, the reporting "
           "organization shall use publicly available and credible tools.",
           band=BAND_COMPILATION, marker="2.1")
    assert classify_disclosure_type(n) == "Mandatory"


def test_top_level_generic_gate_stays_mandatory():
    # 303-3-a. itself carries "if applicable" but the bare parent is Mandatory in gold.
    n = mk("Total water withdrawal from all areas in megaliters, and a breakdown of this "
           "total by the following sources, if applicable:", marker="a.")
    assert classify_disclosure_type(n) == "Mandatory"


def test_lmn_quantitative_volume():
    assert classify_lmn(mk("Total water withdrawal from all areas in megaliters.")) == \
        ("Quantitative", "Amount", "m3")


def test_lmn_yes_no():
    assert classify_lmn(mk("whether the profile of the receiving waterbody was considered.")) == \
        ("Qualitative", "Yes/ No - Text", "-")


def test_lmn_number():
    assert classify_lmn(mk("number of incidents of non-compliance with discharge limits.")) == \
        ("Quantitative", "Number", "Number")


def test_lmn_percentage():
    assert classify_lmn(mk("Percentage of suppliers with significant water-related impacts.")) == \
        ("Quantitative", "Percentage", "Percentage")


def test_lmn_qualitative_default():
    assert classify_lmn(mk("Any contextual information necessary to understand the data.")) == \
        ("Qualitative", "Text", "-")


def test_subitem_inherits_quant_from_parent():
    parent = mk("Total water withdrawal ... in megaliters ...")
    sub = mk("Surface water;", marker="i.", parent=parent)
    assert classify_lmn(sub) == ("Quantitative", "Amount", "m3")
