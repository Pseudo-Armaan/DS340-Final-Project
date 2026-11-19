"""
Step 6a-2: FDA answer key from the SrLC drug pages.

How to get the data (by hand, once):
  1. On the SrLC site, use "Date Search", one year at a time (2016 to 2023), with the
     sections Boxed Warning, Contraindications, Warnings and Precautions, Adverse Reactions.
  2. Export each result as CSV into data/srlc/ (e.g. srlc_2016.csv).
  3. Run `python -m src.srlc_pages` to download each drug's page.

What happens here, for each drug page:
  1. srlc_pages.parse_changes() reads the page into rows: date, section, subheading, text.
  2. We keep only changes dated 2016-2023 in the safety sections (Boxed Warning, Warnings
     and Precautions, Adverse Reactions; Contraindications are skipped, see SAFETY_KEYWORDS). This is done in
     code, before any API call, so we never pay to read changes we would throw away.
  3. All subheadings of one (date, section) are joined, and the LLM is asked which side
     effects that change newly adds.

If a page can't be read that way (the FDA changes its layout), we fall back to sending
the whole page text in chunks and letting the LLM find the dates and sections.

Output: a DataFrame, one row per (drug, date, new side effect):
    regulator, source_file, drug_text, section, label_date, side_effect_text,
    meddra_guess, is_new_risk, source_text
"""

import re

import pandas as pd

from src import config
from src.llm_extract import FDA_PAGE_PROMPT, FDA_PROMPT, LLM, locate_evidence
from src.srlc_pages import html_to_text, load_pages, parse_changes, read_srlc_list

# Safety sections we read. Older (pre-2006 format) labels use "Warnings" and "Precautions"
# separately. Contraindications are left out on purpose: that section says who should NOT take
# a drug ("patients with known hypersensitivity to..."), not what harm it causes, and a real new
# risk listed there almost always appears in Warnings and Precautions too.
SAFETY_KEYWORDS = ["BOX", "WARNING", "PRECAUTION", "ADVERSE REACTION"]

MAX_CHANGE_CHARS = 8000      # one change's text is cut here (keeps very long changes affordable)
CHUNK_CHARS = 12000          # fallback only
OVERLAP_CHARS = 1500
DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def is_safety_section(section: str) -> bool:
    s = str(section or "").upper()
    return any(k in s for k in SAFETY_KEYWORDS)


def in_years(date_str: str) -> bool:
    m = DATE_RE.search(str(date_str or ""))
    return bool(m) and config.LABEL_START_YEAR <= int(m.group(3)) <= config.LABEL_END_YEAR


# ---------------------------------------------------------------------------
# Normal path: one LLM call per (date, safety section) on a page
# ---------------------------------------------------------------------------
def changes_to_read(html: str) -> pd.DataFrame:
    """The in-range safety changes on one page, one row per (date, section)."""
    rows = pd.DataFrame(parse_changes(html))
    if rows.empty:
        return rows
    rows = rows[rows["date"].map(in_years) & rows["section"].map(is_safety_section)]
    if rows.empty:
        return rows
    rows = rows.assign(block=[f"{s}:\n{t}" if s else t
                              for s, t in zip(rows["subheading"], rows["text"])])
    return (rows.groupby(["date", "section"], as_index=False, sort=False)["block"]
                .agg("\n\n".join).rename(columns={"block": "text"}))


def _row(r, drug, section, date, it, text):
    evidence = str(it.get("evidence", "")).strip()
    passage, found = locate_evidence(evidence, text)
    return {"regulator": "FDA", "source_file": f"srlc_page_{r.drug_id}", "drug_text": drug,
            "section": section,
            "label_date": pd.to_datetime(date, format="%m/%d/%Y", errors="coerce"),
            "side_effect_text": str(it.get("side_effect", "")).strip(),
            "meddra_guess": str(it.get("meddra_pt", "")).strip(),
            "is_new_risk": bool(it.get("is_new_risk", True)),
            "evidence": evidence,
            "evidence_found": found,            # False -> the quote isn't in the text: check it
            "source_text": passage}             # the text around the quote


# When one change adds the same risk to several sections, keep the most serious section.
SECTION_RANK = ["BOX", "CONTRAINDICATION", "WARNING", "PRECAUTION", "ADVERSE"]


def _section_rank(section: str) -> int:
    s = str(section or "").upper()
    return next((i for i, k in enumerate(SECTION_RANK) if k in s), len(SECTION_RANK))


# ---------------------------------------------------------------------------
# Fallback path: whole page text in chunks
# ---------------------------------------------------------------------------
def _chunks(text: str) -> list[str]:
    step = CHUNK_CHARS - OVERLAP_CHARS
    return [text[i:i + CHUNK_CHARS] for i in range(0, max(len(text), 1), step)]


def chunk_in_range(chunk: str) -> bool:
    """Skip chunks whose dates are all outside our years. Chunks with no date are kept."""
    years = [int(y) for _, _, y in DATE_RE.findall(chunk)]
    return not years or any(config.LABEL_START_YEAR <= y <= config.LABEL_END_YEAR for y in years)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def extract_fda(llm: LLM | None = None, pages: pd.DataFrame | None = None) -> pd.DataFrame:
    """pages: drug_id, drug_name, active_ingredient, html. If not given, read the saved pages."""
    llm = llm or LLM()
    pages = load_pages(read_srlc_list()) if pages is None else pages

    rows, n_calls, n_fallback = [], 0, 0
    for n, r in enumerate(pages.itertuples(index=False), 1):
        drug = r.active_ingredient or r.drug_name
        if parse_changes(r.html):
            # Normal path: the code has already picked out the in-range safety changes.
            for c in changes_to_read(r.html).itertuples(index=False):
                text = c.text[:MAX_CHANGE_CHARS]
                prompt = FDA_PROMPT.format(drug=f"{r.drug_name} ({drug})", date=c.date,
                                           section=c.section, text=text)
                n_calls += 1
                for it in llm.ask_json_list(prompt):
                    rows.append(_row(r, drug, c.section, c.date, it, text))
        else:
            # Fallback: layout not recognised, let the LLM find dates and sections.
            n_fallback += 1
            for chunk in _chunks(html_to_text(r.html)):
                if not chunk_in_range(chunk):
                    continue
                n_calls += 1
                prompt = FDA_PAGE_PROMPT.format(drug=f"{r.drug_name} ({drug})", text=chunk)
                for it in llm.ask_json_list(prompt):
                    rows.append(_row(r, drug, str(it.get("section", "")).strip(),
                                     it.get("date"), it, chunk))
        if n % 100 == 0:
            print(f"    {n:,}/{len(pages):,} drug pages read ({n_calls:,} LLM calls so far)")

    out = pd.DataFrame(rows)
    if len(out):
        # Filters again, mainly for the fallback path (the LLM chose date and section there).
        out = out.dropna(subset=["label_date"])
        out = out[out["label_date"].dt.year.between(config.LABEL_START_YEAR, config.LABEL_END_YEAR)]
        out = out[out["section"].map(is_safety_section)]
        out = out[out["is_new_risk"] & (out["side_effect_text"] != "")]
        # One row per (drug, date, risk): same risk in two sections -> keep the most serious one.
        out = (out.assign(_rank=out["section"].map(_section_rank),
                          _risk=out["meddra_guess"].where(out["meddra_guess"] != "",
                                                          out["side_effect_text"]).str.lower().str.strip())
                  .sort_values("_rank")
                  .drop_duplicates(subset=["drug_text", "label_date", "_risk"])
                  .drop(columns=["_rank", "_risk"]))
    print(f"  FDA: {len(out):,} new side effects extracted from {len(pages):,} pages "
          f"({n_calls:,} LLM calls; {n_fallback} pages used the fallback)")
    return out
