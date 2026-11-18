"""
Step 6a: FDA answer key from SrLC (Drug Safety-related Labeling Changes).

How to get the data (by hand, once):
  1. Go to https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/
  2. Use "Search Labeling by Date Range", one year at a time, 2016 to 2023.
  3. Export / save each result as .csv or .xlsx into data/srlc/.

SrLC export columns have changed over time, so this loader finds columns by
keywords (drug name, active ingredient, date, section, change text). If it
can't find a text column it stops and prints the columns it saw, so you can
add the right name to COLUMN_HINTS.

Output: a DataFrame, one row per (label change, new side effect):
    regulator, source_file, drug_text, section, label_date, side_effect_text,
    meddra_guess, is_new_risk, source_text
"""

import pandas as pd

from src import config
from src.llm_extract import FDA_PROMPT, LLM

# Keywords used to find each column (first match wins, case-insensitive).
COLUMN_HINTS = {
    "drug": ["drug name", "trade name", "brand", "drug"],
    "active": ["active ingredient", "ingredient", "active"],
    "date": ["approval date", "date"],
    "section": ["section", "labeling section"],
    "text": ["change", "text", "labeling", "description", "summary"],
}

# The sections that describe safety risks (others, like "Use in Specific Populations", are skipped).
SAFETY_SECTIONS = ["BOXED WARNING", "WARNING", "PRECAUTION", "ADVERSE REACTION", "CONTRAINDICATION"]


def _find(cols: list[str], hints: list[str], taken: set[str]) -> str | None:
    for h in hints:
        for c in cols:
            if c not in taken and h in c.lower():
                return c
    return None


def read_srlc_files() -> pd.DataFrame:
    """Read every export in data/srlc/ into one table with standard column names."""
    files = sorted(list(config.SRLC_DIR.glob("*.csv")) + list(config.SRLC_DIR.glob("*.xlsx")))
    if not files:
        raise FileNotFoundError(f"No SrLC exports in {config.SRLC_DIR}. See the top of this file.")

    frames = []
    for f in files:
        df = pd.read_excel(f, dtype=str) if f.suffix == ".xlsx" else pd.read_csv(f, dtype=str)
        cols, taken, found = list(df.columns), set(), {}
        for std, hints in COLUMN_HINTS.items():
            c = _find(cols, hints, taken)
            if c:
                found[std] = c
                taken.add(c)
        if "text" not in found or "date" not in found:
            raise ValueError(f"{f.name}: can't find text/date columns. Columns are: {cols}. "
                             f"Add the right names to COLUMN_HINTS.")
        out = pd.DataFrame({
            "drug_text": df[found["active"]] if "active" in found else df.get(found.get("drug")),
            "brand_text": df[found["drug"]] if "drug" in found else None,
            "label_date": pd.to_datetime(df[found["date"]], errors="coerce"),
            "section": df[found["section"]] if "section" in found else "",
            "source_text": df[found["text"]].fillna(""),
        })
        out["source_file"] = f.name
        frames.append(out)

    srlc = pd.concat(frames, ignore_index=True)
    srlc = srlc.dropna(subset=["label_date"])
    srlc = srlc[srlc["label_date"].dt.year.between(config.LABEL_START_YEAR, config.LABEL_END_YEAR)]
    srlc["drug_text"] = srlc["drug_text"].fillna(srlc["brand_text"])
    srlc = srlc.drop_duplicates(subset=["drug_text", "label_date", "section", "source_text"])
    print(f"  SrLC: {len(srlc):,} label change entries from {len(files)} files")
    return srlc


def is_safety_section(section: str) -> bool:
    s = str(section or "").upper()
    return (not s) or any(k in s for k in SAFETY_SECTIONS)   # no section given -> keep it


def extract_fda(llm: LLM | None = None, srlc: pd.DataFrame | None = None) -> pd.DataFrame:
    """Ask the LLM which side effects each label change newly adds."""
    llm = llm or LLM()
    srlc = read_srlc_files() if srlc is None else srlc
    srlc = srlc[srlc["section"].map(is_safety_section)]

    rows = []
    for i, r in enumerate(srlc.itertuples(index=False), 1):
        text = str(r.source_text)[:6000]          # very long entries are cut to keep cost down
        if not text.strip():
            continue
        items = llm.ask_json_list(FDA_PROMPT.format(drug=r.drug_text, section=r.section, text=text))
        for it in items:
            rows.append({
                "regulator": "FDA",
                "source_file": r.source_file,
                "drug_text": r.drug_text,
                "section": r.section,
                "label_date": r.label_date,
                "side_effect_text": str(it.get("side_effect", "")).strip(),
                "meddra_guess": str(it.get("meddra_pt", "")).strip(),
                "is_new_risk": bool(it.get("is_new_risk", True)),
                "source_text": text,
            })
        if i % 200 == 0:
            print(f"    {i:,}/{len(srlc):,} entries read")

    out = pd.DataFrame(rows)
    if len(out):
        out = out[out["is_new_risk"] & (out["side_effect_text"] != "")]
    print(f"  FDA: {len(out):,} new side effects extracted")
    return out
