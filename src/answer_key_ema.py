"""
Step 6b: European answer key from EMA PRAC "recommendations on signals".

How to get the data (by hand, once):
  1. Go to the EMA page "PRAC recommendations on safety signals" (link in the proposal)
     and its monthly overviews archive.
  2. Download every monthly PDF from 2016 to 2023 into data/prac/.
     Keep EMA's file names: they contain the meeting dates, e.g.
     "prac-recommendations-signals-adopted-28-31-october-2024-prac_en.pdf".

We use the END of the meeting (e.g. 31 October 2024) as the date a signal led to
a label update. That is the date the decision became known, which is the fair
date to compare against.

Output: a DataFrame, one row per (signal, substance) where PRAC recommended a
label update:
    regulator, source_file, drug_text, label_date, side_effect_text,
    meddra_guess, is_new_risk, source_text
"""

import re

import pandas as pd

from src import config
from src.llm_extract import LLM, PRAC_PROMPT, locate_evidence

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}

CHUNK_CHARS = 12000      # text sent to the LLM at once
OVERLAP_CHARS = 2000     # overlap so a signal cut at a chunk edge appears whole in the next chunk


# ---------------------------------------------------------------------------
# Dates: read the meeting end date from the file name (or the first page)
# ---------------------------------------------------------------------------
def meeting_end_date(text: str) -> pd.Timestamp | None:
    """Find '28-31 October 2024' or '31 October - 3 November 2023' and return the last day."""
    t = text.lower().replace("_", "-")
    pattern = r"(\d{1,2})[\s\-]+(" + "|".join(MONTHS) + r")[\s\-]+(\d{4})"
    hits = re.findall(pattern, t)
    if not hits:
        return None
    # The first full date is the meeting ("Adopted at the 28-31 October 2024 PRAC meeting").
    # In "28-31 october 2024" the regex matches "31 october 2024": already the end date.
    day, month, year = hits[0]
    try:
        return pd.Timestamp(int(year), MONTHS[month], int(day))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# PDFs -> text chunks
# ---------------------------------------------------------------------------
def pdf_text(path) -> str:
    from pypdf import PdfReader
    return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)


def chunks(text: str) -> list[str]:
    step = CHUNK_CHARS - OVERLAP_CHARS
    return [text[i:i + CHUNK_CHARS] for i in range(0, max(len(text), 1), step)]


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------
def extract_ema(llm: LLM | None = None, docs: list[tuple[str, str]] | None = None) -> pd.DataFrame:
    """docs = [(file_name, full_text), ...]. If not given, read every PDF in data/prac/."""
    llm = llm or LLM()
    if docs is None:
        files = sorted(config.PRAC_DIR.glob("*.pdf"))
        if not files:
            raise FileNotFoundError(f"No PRAC PDFs in {config.PRAC_DIR}. See the top of this file.")
        docs = [(f.name, pdf_text(f)) for f in files]

    rows = []
    for name, text in docs:
        date = meeting_end_date(name) or meeting_end_date(text[:3000])
        if date is None or not (config.LABEL_START_YEAR <= date.year <= config.LABEL_END_YEAR):
            continue
        for chunk in chunks(text):
            for it in llm.ask_json_list(PRAC_PROMPT.format(text=chunk)):
                if not it.get("label_update"):
                    continue                       # only signals that changed the label
                if it.get("is_adverse_reaction") is False:
                    continue                       # e.g. lab test interference: not a side effect
                subs = it.get("substances") or []
                if isinstance(subs, str):
                    subs = [subs]
                evidence = str(it.get("evidence", "")).strip()
                # show a little before and 1,800 characters after, so the recommendation is visible
                passage, found = locate_evidence(evidence, chunk, after=1800)
                for s in subs:
                    rows.append({
                        "regulator": "EMA",
                        "source_file": name,
                        "drug_text": str(s).strip(),
                        "section": "",
                        "label_date": date,
                        "side_effect_text": str(it.get("signal", "")).strip(),
                        "meddra_guess": str(it.get("meddra_pt", "")).strip(),
                        "is_new_risk": True,
                        "evidence": evidence,
                        "evidence_found": found,
                        "source_text": passage,
                    })

    out = pd.DataFrame(rows)
    if len(out):
        # Overlapping chunks can report the same signal twice.
        out["_k"] = (out["drug_text"].str.upper() + "|" +
                     out["side_effect_text"].str.upper() + "|" + out["label_date"].astype(str))
        out = out.drop_duplicates("_k").drop(columns="_k")
        out = out[out["side_effect_text"] != ""]
    print(f"  EMA: {len(out):,} signal label updates extracted from {len(docs)} documents")
    return out
