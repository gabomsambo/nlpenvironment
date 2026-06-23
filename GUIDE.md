# Guide — How this works

A plain-language walkthrough so you understand what the tool does and why.

## The goal

Take a regulatory standard as a **PDF** (here, *GRI 303: Water and Effluents 2018*) and
turn it into a structured **Excel sheet** where:

- **each row = one individual rule** ("obligation") from the document, and
- **each column = a fact about that rule** — its reference code, whether it's mandatory or
  optional, whether the answer is a number or text, what unit, which page it's on, etc.

Doing this by hand is slow and error-prone. This tool does it automatically.

## How it thinks about the document

A standards PDF looks like free-flowing text, but it actually has a strict structure:

```
Disclosure 303-3  (a topic)
   REQUIREMENTS   ← things you MUST report  ("shall")
       a. Total water withdrawal ... in megaliters
            i.  Surface water
            ii. Groundwater
       b. ...
   RECOMMENDATIONS  ← things you're encouraged to report  ("should")  = optional
   GUIDANCE         ← explanations (not rules themselves)
```

The tool rebuilds this outline from the PDF and then writes one Excel row per rule, copying
the text and filling in the facts.

## The steps (what happens when you run it)

1. **Read the PDF** — pull out every line of text *with its position on the page* (this
   matters, see the trick below).
2. **Rebuild the outline** — figure out which disclosure / section / item / sub-item each
   line belongs to, and build the reference code (e.g. `GRI-303-3-a.-i.`).
3. **Classify each rule** using simple language cues:
   - "shall" / under REQUIREMENTS → **Mandatory**; "should" / under RECOMMENDATIONS → **Voluntary**;
     a rule that only applies "if …" → **Conditional Mandatory**.
   - asks for "megaliters" → a **number / amount / m³**; "percentage" → **percentage**;
     "number of …" → **number**; "whether …" → **yes/no**; otherwise → **text**.
4. **Attach the guidance** text and fill in the constant facts (framework, date, source link, page).
5. **Write the Excel** in the exact column layout.

### The one clever trick
In this PDF the little list labels ("a.", "i.") are actually stored *after* the paragraph
they belong to — so reading top-to-bottom would attach every label to the wrong paragraph.
The tool avoids this by using each label's **position on the page**: a label and the first
line of its paragraph sit at the same height, so they get matched up correctly regardless of
the stored order. This is the main reason a naive copy-paste or simple script fails here.

## How we know it's accurate

We had one sheet already filled in by hand (the "correct answer"). The tool includes a
**scorecard** (`diff_harness.py`) that compares its output to that sheet, column by column,
and reports the match percentage. That's how we measure progress objectively instead of
eyeballing it. See `RESULTS.md` for the latest scores.

## What each file is

| File | What it is |
|------|-----------|
| `gri_extract/` | the program (split into small parts: read PDF, build outline, classify, write Excel) |
| `gri_extract/profiles.py` | the per-regulation **config** — all GRI-specific settings live in one object (see "other standards" below) |
| `gri_extract/judge.py` | the optional **quality review** (see below) — flags suspect rows; never edits the sheet |
| `diff_harness.py` | the scorecard — compares output to a hand-made sheet |
| `tests/` | automated checks that the pieces work |
| `requirements.txt` | the libraries to install |
| `README.md` | how to run it |
| `RESULTS.md` | how accurate it is + the few open questions |
| `GRI 303_ Water and Effluents 2018 1.pdf` | example input |
| `GRI 303 Obligations 1.xlsx` | example hand-made "correct answer" |

## Optional quality review (`--judge`)

Add `--judge` to run a QA pass over the output. It has two layers and **only flags rows for a
human to look at — it never changes the sheet**:

- **Static checks** (always on, free, no setup): catches things like a quantitative metric with no
  unit, a duplicate code, or a classification that's out of step with its siblings.
- **LLM review** (optional): a second opinion from a language model. It is **not tied to any one
  vendor** — it works with *any* provider's API key (OpenAI, OpenRouter, Groq, a local model, …).
  You set `LLM_API_KEY` (and optionally `LLM_BASE_URL` / `LLM_MODEL`). With no key set, `--judge`
  simply runs the static checks and prints a note — it never fails.

This matches the intended design: the extraction stays **deterministic** (rules), and the LLM rides
along **only at the end as a reviewer** — not in the core loop.

## Does it work on other standards?

- **Any GRI standard** (303, 207, 305, …): **yes.** They all share the same template, and
  the tool auto-detects which standard it is (and its reference codes) from the document — so
  no code changes are needed. (You just supply the publication date, since the month isn't
  printed in the PDF.)
- **A different framework** (e.g. ESRS, PPWR): **not directly.** Those are laid out completely
  differently, so the structural rules here don't transfer. That's a separate, larger piece of
  work — the natural place for an AI-based reader that adapts across layouts.

## What still needs a human decision

A computer can't guess choices that were made by hand. Three things need your call (details
in `RESULTS.md`):

1. **The 4 "Reporting Metric" columns** restate each rule from broad to specific. The exact
   way each of the 4 should be cut isn't fully consistent in the example, so the precise rule
   needs confirming.
2. **Why some rules become several rows** in the example sheet (the PDF doesn't say).
3. The tool also **found a few inconsistencies in the hand-made sheet** — worth a quick review.

Everything else (codes, mandatory/optional, number-vs-text, units, pages, links) is filled
in automatically and matches the hand-made sheet almost perfectly.
