#!/usr/bin/env python3
"""Gold-diff harness: score a generated Obligation sheet against the hand-made gold.

Usage:
    python diff_harness.py <generated.xlsx> <gold.xlsx>

Alignment: rows are matched by their Metric/Reporting Code (column E). Where a code
appears multiple times, occurrences are paired in order. Unmatched codes on either
side are reported (this surfaces the row-multiplicity question).

Per-column accuracy uses whitespace-normalized exact match. For the fuzzy granularity
columns (G..J) and Guidance (O) a softer token-overlap score is also shown, since the
gold there is partly hand-made, so exact match is not expected.
"""
from __future__ import annotations
import sys
import re
from collections import defaultdict, Counter

import openpyxl

CODE_HEADER = "Metric/ Reporting Code"
FUZZY = {"Reporting Metric - 1", "Reporting Metric - 2", "Reporting Metric - 3",
         "Reporting Metric - 4", "Guidance"}


def _norm(v) -> str:
    if v is None:
        return ""
    return re.sub(r"\s+", " ", str(v)).strip()


def _find_header_row(ws, expected="Reporting Framework", max_scan=15):
    for r in range(1, max_scan + 1):
        if _norm(ws.cell(r, 1).value) == expected:
            return r
    return 1


def load_sheet(path: str) -> tuple[list[str], list[dict]]:
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = next((wb[s] for s in wb.sheetnames if "303" in s), wb.active)
    hr = _find_header_row(ws)
    headers = [_norm(ws.cell(hr, c).value) for c in range(1, ws.max_column + 1)]
    rows = []
    for r in range(hr + 1, ws.max_row + 1):
        vals = {headers[c - 1]: ws.cell(r, c).value for c in range(1, len(headers) + 1)}
        if any(_norm(v) for v in vals.values()):
            rows.append(vals)
    return headers, rows


def _index_by_code(rows: list[dict]) -> dict[str, list[dict]]:
    idx = defaultdict(list)
    for row in rows:
        idx[_norm(row.get(CODE_HEADER))].append(row)
    return idx


def _token_overlap(a: str, b: str) -> float:
    ta, tb = set(_norm(a).lower().split()), set(_norm(b).lower().split())
    if not ta and not tb:
        return 1.0
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    if len(argv) != 2:
        print(__doc__)
        return 2
    gen_path, gold_path = argv
    _, gen_rows = load_sheet(gen_path)
    gold_headers, gold_rows = load_sheet(gold_path)

    gen_idx, gold_idx = _index_by_code(gen_rows), _index_by_code(gold_rows)
    all_codes = sorted(set(gen_idx) | set(gold_idx))

    columns = [h for h in gold_headers if h]
    exact = Counter(); total = Counter(); overlap = defaultdict(float); overlap_n = Counter()
    mismatches = defaultdict(list)
    paired = 0
    gold_only, gen_only, multiplicity = [], [], []

    for code in all_codes:
        g_list, x_list = gold_idx.get(code, []), gen_idx.get(code, [])
        if not x_list:
            gold_only.append((code, len(g_list))); continue
        if not g_list:
            gen_only.append((code, len(x_list))); continue
        if len(g_list) != len(x_list):
            multiplicity.append((code, len(g_list), len(x_list)))
        for gold_row, gen_row in zip(g_list, x_list):
            paired += 1
            for col in columns:
                gv, xv = _norm(gold_row.get(col)), _norm(gen_row.get(col))
                total[col] += 1
                if gv == xv:
                    exact[col] += 1
                else:
                    if len(mismatches[col]) < 4:
                        mismatches[col].append((code, gv, xv))
                if col in FUZZY:
                    overlap[col] += _token_overlap(gv, xv); overlap_n[col] += 1

    print("=" * 78)
    print(f"GOLD rows: {len(gold_rows)}   GENERATED rows: {len(gen_rows)}   "
          f"paired (by code): {paired}")
    print("=" * 78)
    print(f"{'Column':32} {'exact%':>8} {'overlap%':>9}")
    print("-" * 78)
    det_scores = []
    for col in columns:
        if not total[col]:
            continue
        ex = 100 * exact[col] / total[col]
        ov = f"{100*overlap[col]/overlap_n[col]:8.0f}" if overlap_n[col] else "       -"
        print(f"{col:32} {ex:7.0f}% {ov:>9}")
        if col not in FUZZY and col != "Sr No":
            det_scores.append(ex)
    print("-" * 78)
    if det_scores:
        print(f"Mean exact% over deterministic+surface columns: "
              f"{sum(det_scores)/len(det_scores):.1f}%")

    print(f"\nUnmatched: gold-only codes={len(gold_only)}, generated-only codes={len(gen_only)}, "
          f"multiplicity diffs={len(multiplicity)}")
    if gold_only:
        print("  gold-only (in gold, not generated):",
              ", ".join(f"{c}(x{n})" for c, n in gold_only[:12]))
    if gen_only:
        print("  generated-only (extra rows we emit):",
              ", ".join(f"{c}(x{n})" for c, n in gen_only[:12]))
    if multiplicity:
        print("  multiplicity (code: gold#/gen#):",
              ", ".join(f"{c}:{g}/{x}" for c, g, x in multiplicity[:12]))

    print("\nSample mismatches (deterministic/surface columns):")
    for col in columns:
        if col in FUZZY or col == "Sr No" or not mismatches[col]:
            continue
        c, gv, xv = mismatches[col][0]
        print(f"  [{col}] {c}: gold={gv[:38]!r} got={xv[:38]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
