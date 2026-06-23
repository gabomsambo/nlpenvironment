"""Judge tests — all run with NO API key and NO network (LLM path is never exercised)."""
from gri_extract.judge import (
    judge_available, static_checks, run_judge, _extract_json, Finding,
)
from gri_extract.models import ObligationRow


def _row(sr, code, *, dtype="Mandatory", cat="Qualitative", unit="-", ref="GRI-303-3"):
    return ObligationRow(
        framework="GRI", standard="GRI-303", reg_ref="GRI-303", ref_paragraph=ref,
        code=code, sector="All Sectors", metric_1="", metric_2="", metric_3="", metric_4="x",
        disclosure_type=dtype, metric_category=cat, allowed_values="Text", unit=unit,
        guidance="-", source_date="JUNE, 2018", source_page="11",
        source_link="http://x", sr_no=sr,
    )


def test_judge_available_false_without_key(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    ok, reason = judge_available()
    assert ok is False and "LLM_API_KEY" in reason


def test_judge_available_true_with_key():
    ok, reason = judge_available(api_key="sk-test")
    assert ok is True and reason == ""


def test_static_flags_quant_without_unit():
    rows = [_row(1, "GRI-303-3-a.", cat="Quantitative", unit="-")]
    findings = static_checks(rows)
    assert any(f.column == "Unit of Measurement" and f.source == "static" for f in findings)


def test_static_flags_duplicate_code():
    rows = [_row(1, "GRI-303-3-a."), _row(2, "GRI-303-3-a.")]
    findings = static_checks(rows)
    assert any(f.column == "Metric/ Reporting Code" and "Duplicate" in f.issue for f in findings)


def test_static_flags_voluntary_outlier_among_mandatory_siblings():
    # 3+ immediate siblings, one lone Voluntary among mandatory-family -> flag
    rows = [_row(1, "GRI-303-3-a."), _row(2, "GRI-303-3-b."),
            _row(3, "GRI-303-3-c.", dtype="Mandatory"),
            _row(4, "GRI-303-3-d.", dtype="Voluntary")]
    findings = static_checks(rows)
    assert any(f.column == "Disclosure Type" and f.sr_no == 4 for f in findings)


def test_static_conditional_sibling_not_flagged():
    # Conditional Mandatory is mandatory-family -> must NOT be flagged among Mandatory siblings
    rows = [_row(1, "GRI-303-5-a."), _row(2, "GRI-303-5-b."),
            _row(3, "GRI-303-5-c.", dtype="Conditional Mandatory"),
            _row(4, "GRI-303-5-d.")]
    assert not any(f.column == "Disclosure Type" for f in static_checks(rows))


def test_clean_rows_no_static_findings():
    rows = [_row(1, "GRI-303-3-a.", cat="Quantitative", unit="m3"),
            _row(2, "GRI-303-3-b.", cat="Quantitative", unit="m3")]
    assert static_checks(rows) == []


def test_run_judge_without_llm_is_static_only(monkeypatch, capsys):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    rows = [_row(1, "GRI-303-3-a.", cat="Quantitative", unit="-")]
    findings = run_judge(rows, use_llm=False)          # use_llm False => never touches network
    assert all(f.source == "static" for f in findings)
    assert findings and isinstance(findings[0], Finding)


def test_run_judge_skips_llm_gracefully_without_key(monkeypatch, capsys):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    rows = [_row(1, "GRI-303-3-a.")]
    run_judge(rows, use_llm=True)                       # asked for LLM but no key
    out = capsys.readouterr().out
    assert "LLM review skipped" in out                 # graceful, no crash, no network


def test_extract_json_tolerant():
    assert _extract_json('```json\n{"findings": []}\n```') == '{"findings": []}'
    assert _extract_json('prefix {"a": {"b": 1}} suffix') == '{"a": {"b": 1}}'
