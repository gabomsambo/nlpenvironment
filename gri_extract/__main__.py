"""CLI: python -m gri_extract <input.pdf> -o <output.xlsx> [--judge]"""
from __future__ import annotations
import argparse
import sys

from .emit_xlsx import build_rows, rows_to_workbook
from .judge import run_judge
from .profiles import PROFILES


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="GRI standards PDF -> Obligation Data Sheet.")
    ap.add_argument("pdf", help="input standards PDF")
    ap.add_argument("-o", "--out", default="out.xlsx", help="output .xlsx path")
    ap.add_argument("-d", "--date", default=None,
                    help="value for 'Source as of Date' (e.g. 'JUNE, 2018'); "
                         "if omitted, the publication year from the title is used")
    ap.add_argument("--sector", default=None,
                    help="value for 'Asset Class or Sector' (default: All Sectors)")
    ap.add_argument("--profile", default="gri", choices=sorted(PROFILES),
                    help="regulation profile (default: gri)")
    ap.add_argument("--judge", action="store_true",
                    help="run a QA pass (static checks always; LLM review if LLM_API_KEY is set)")
    ap.add_argument("--model", default=None,
                    help="LLM model for --judge (else $LLM_MODEL, else gpt-4o-mini)")
    ap.add_argument("--base-url", default=None,
                    help="OpenAI-compatible base URL for --judge (else $LLM_BASE_URL, else OpenAI)")
    args = ap.parse_args(argv)

    profile = PROFILES[args.profile]
    rows = build_rows(args.pdf, profile=profile, source_date=args.date, sector=args.sector)
    rows_to_workbook(rows).save(args.out)
    print(f"Wrote {len(rows)} obligation rows -> {args.out}")

    if args.judge:
        run_judge(rows, use_llm=True, base_url=args.base_url, model=args.model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
