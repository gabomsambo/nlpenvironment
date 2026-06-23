# GRI Obligation Extractor

Turns a GRI standards **PDF** into the structured **"Obligation Data Sheet" Excel** — automatically.

👉 **New here?** Read `GUIDE.md` for a plain-language explanation of what this does and how.

## What's in this folder
- `gri_extract/` — the program
- `diff_harness.py` — compares the program's output to a hand-made sheet and scores it
- `tests/` — automated checks
- `GRI 303_ Water and Effluents 2018 1.pdf` — example input PDF
- `GRI 303 Obligations 1.xlsx` — example hand-made "correct answer" sheet
- `GUIDE.md` — how it works
- `RESULTS.md` — how accurate it is + open questions

---

## How to run it

You need **Python 3.10 or newer**. Open a terminal **in this folder**.

### 1. One-time setup (install the libraries)
```bash
pip install -r requirements.txt
```

### 2. Generate the Excel from the PDF
```bash
python -m gri_extract "GRI 303_ Water and Effluents 2018 1.pdf" -o out.xlsx -d "JUNE, 2018"
```
➡️ This creates **`out.xlsx`** — the filled-in obligation sheet. That's the main thing.

The `-d "JUNE, 2018"` sets the publication date column. It's optional — the PDF only
contains the *year*, not the month, so if you leave it off the tool uses the year from the
title (e.g. `2018`). Pass `-d` when you want the exact date.

### 3. (Optional) Score it against the hand-made sheet
```bash
python diff_harness.py out.xlsx "GRI 303 Obligations 1.xlsx"
```
Prints a per-column accuracy table.

### 4. (Optional) Run the tests
```bash
python -m pytest tests/ -q
```

### 5. (Optional) QA review of the output — `--judge`
Add `--judge` to also run a quality check that flags suspicious rows for human review
(it never edits the sheet):
```bash
python -m gri_extract "GRI 303_ Water and Effluents 2018 1.pdf" -o out.xlsx --judge
```
- **Static checks** (missing units, duplicate codes, odd classifications) always run — free, no key.
- An optional **LLM review** runs *only if* you provide a key. It works with **any** provider
  (OpenAI-compatible), so you just set three env vars — no extra packages to install:
  ```bash
  export LLM_API_KEY=...        # any provider's key
  export LLM_BASE_URL=...       # optional; default https://api.openai.com/v1
                                # (OpenRouter: https://openrouter.ai/api/v1 ; local Ollama: http://localhost:11434/v1)
  export LLM_MODEL=...          # optional; default gpt-4o-mini
  python -m gri_extract "<pdf>" -o out.xlsx --judge
  ```
  With no key set, `--judge` just runs the static checks and prints a note — it never fails.

---

## Using it on other GRI standards
Just swap the filename in step 2:
```bash
python -m gri_extract "GRI 207 Tax 2019.pdf" -o gri207.xlsx -d "DECEMBER, 2019"
```
The tool **auto-detects the standard** (GRI-303, GRI-207, …) and its reference codes from
the document, so any GRI standard that uses the same template works without code changes.

> ⚠️ This is built for the **GRI** family layout. A **different framework** (e.g. ESRS,
> PPWR) has a different document structure and would need a separate approach — see `RESULTS.md`.

## Options
| Flag | Meaning | Default |
|------|---------|---------|
| `-o`, `--out` | output Excel path | `out.xlsx` |
| `-d`, `--date` | publication date column | year from the title |
| `--sector` | "Asset Class or Sector" column | `All Sectors` |

## Troubleshooting
- **`No module named ...`** → run step 1 again (`pip install -r requirements.txt`).
- **`command not found: python`** → use `python3` instead of `python`.
- Run every command from inside this folder.
