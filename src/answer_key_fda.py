"""
Step 6a-2: FDA answer key from the SrLC drug pages.

How to get the data (by hand, once):
  1. On the SrLC site, use "Date Search", one year at a time (2016 to 2023), with the
     sections Boxed Warning, Contraindications, Warnings and Precautions, Adverse Reactions.
  2. Export each result as CSV into data/srlc/ (e.g. srlc_2016.csv).
  3. Run `python -m src.srlc_pages` to download each drug's page.

Each drug's page lists its safety label changes by date and section, with new text
underlined (we turn that into [NEW: ...]). The LLM reads the page and returns every
side effect that was newly added, with its date and section. We then keep only:
  - dates from 2016 to 2023
  - the four safety sections (Boxed Warning, Contraindications, Warnings and
    Precautions, Adverse Reactions)

Long pages are split into overlapping chunks. Chunks with no 2016-2023 date in them
are skipped, which saves API cost on drugs with long histories.

Output: a DataFrame, one row per (drug, date, new side effect):
    regulator, source_file, drug_text, section, label_date, side_effect_text,
    meddra_guess, is_new_risk, source_text
"""

import re

import pandas as pd

from src import config
from src.llm_extract import FDA_PAGE_PROMPT, LLM
from src.srlc_pages import load_page_texts, read_srlc_list

SAFETY_SECTIONS = ["BOXED WARNING", "CONTRAINDICATION", "WARNINGS AND PRECAUTIONS", "ADVERSE REACTION"]

CHUNK_CHARS = 12000
OVERLAP_CHARS = 1500
DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def is_safety_section(section: str) -> bool:
    s = str(section or "").upper()
    return any(k in s for k in SAFETY_SECTIONS)


def chunks(text: str) -> list[str]:
    step = CHUNK_CHARS - OVERLAP_CHARS
    return [text[i:i + CHUNK_CHARS] for i in range(0, max(len(text), 1), step)]


def chunk_in_range(chunk: str) -> bool:
    """Skip chunks whose dates are all outside our years. Chunks with no date are kept."""
    years = [int(y) for _, _, y in DATE_RE.findall(chunk)]
    return not years or any(config.LABEL_START_YEAR <= y <= config.LABEL_END_YEAR for y in years)


def extract_fda(llm: LLM | None = None, pages: pd.DataFrame | None = None) -> pd.DataFrame:
    """pages: drug_id, drug_name, active_ingredient, page_text. If not given, read the saved pages."""
    llm = llm or LLM()
    pages = load_page_texts(read_srlc_list()) if pages is None else pages

    rows = []
    for n, r in enumerate(pages.itertuples(index=False), 1):
        drug = r.active_ingredient or r.drug_name
        for chunk in chunks(r.page_text):
            if not chunk_in_range(chunk):
                continue
            prompt = FDA_PAGE_PROMPT.format(drug=f"{r.drug_name} ({drug})", text=chunk)
            for it in llm.ask_json_list(prompt):
                rows.append({
                    "regulator": "FDA",
                    "source_file": f"srlc_page_{r.drug_id}",
                    "drug_text": drug,
                    "section": str(it.get("section", "")).strip(),
                    "label_date": pd.to_datetime(it.get("date"), format="%m/%d/%Y", errors="coerce"),
                    "side_effect_text": str(it.get("side_effect", "")).strip(),
                    "meddra_guess": str(it.get("meddra_pt", "")).strip(),
                    "is_new_risk": bool(it.get("is_new_risk", True)),
                    "source_text": chunk[:1500],
                })
        if n % 100 == 0:
            print(f"    {n:,}/{len(pages):,} drug pages read")

    out = pd.DataFrame(rows)
    if len(out):
        out = out.dropna(subset=["label_date"])
        out = out[out["label_date"].dt.year.between(config.LABEL_START_YEAR, config.LABEL_END_YEAR)]
        out = out[out["section"].map(is_safety_section)]
        out = out[out["is_new_risk"] & (out["side_effect_text"] != "")]
        # Overlapping chunks can report the same change twice.
        out = out.drop_duplicates(subset=["drug_text", "label_date", "section", "side_effect_text"])
    print(f"  FDA: {len(out):,} new side effects extracted (2016-2023, safety sections)")
    return out

