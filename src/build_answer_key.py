"""
Step 6: build the full answer key (FDA + EMA) and the hand-check sample.

Runs the FDA and EMA extraction, matches names to RxNorm and MedDRA, and saves:
    data/answer_key.csv          one row per extracted label change (all details)
    data/answer_key_levels.csv   one row per (regulator, ingredient, level, event, label_month)
    data/handcheck_sample.csv    200 random rows for you to check by hand

Usage (needs internet + ANTHROPIC_API_KEY):
    python -m src.build_answer_key
"""

import duckdb
import pandas as pd

from src import config
from src.answer_key_ema import extract_ema
from src.answer_key_fda import extract_fda
from src.handcheck import make_sample
from src.llm_extract import LLM
from src.meddra import event_levels, load_meddra
from src.term_matching import TermMatcher, add_matches, to_level_rows

LEVELS_FILE = config.DATA / "answer_key_levels.csv"


def faers_pt_terms() -> pd.DataFrame:
    """PT names that appear in FAERS (used for matching when MedDRA files are missing)."""
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    pts = con.execute("SELECT DISTINCT event FROM case_event_level WHERE level = 'PT'").df()
    con.close()
    return pd.DataFrame({"term_name": pts["event"], "pt_name": pts["event"]})


def summarize(key: pd.DataFrame, levels_df: pd.DataFrame) -> pd.DataFrame:
    """Counts to show the TA: how many label changes, and how many matched."""
    rows = []
    for reg, g in key.groupby("regulator"):
        rows.append({
            "regulator": reg,
            "extracted": len(g),
            "drug_matched": (g["ingredient"] != "").mean(),
            "side_effect_matched": (g["pt"] != "").mean(),
            "fuzzy_matches": (g["pt_match"] == "fuzzy").sum(),
            **{f"positives_{lv}": int((levels_df["regulator"].eq(reg) & levels_df["level"].eq(lv)).sum())
               for lv in config.LEVELS},
        })
    return pd.DataFrame(rows)


def main():
    llm = LLM()
    meddra = load_meddra()
    levels = event_levels(meddra)
    term_pt = meddra["term_pt"] if len(meddra["term_pt"]) else faers_pt_terms()
    matcher = TermMatcher(term_pt)

    print("Extracting FDA label changes...")
    fda = extract_fda(llm)
    print("Extracting EMA signal decisions...")
    ema = extract_ema(llm)

    key = pd.concat([fda, ema], ignore_index=True)
    print("Matching drugs and side effects...")
    key = add_matches(key, matcher, meddra)
    key.to_csv(config.ANSWER_KEY, index=False)

    levels_df = to_level_rows(key, levels)
    levels_df.to_csv(LEVELS_FILE, index=False)

    summary = summarize(key, levels_df)
    print(summary.to_string(index=False))

    make_sample(key).to_csv(config.HANDCHECK_SAMPLE, index=False)
    print(f"Saved {config.ANSWER_KEY.name}, {LEVELS_FILE.name}, {config.HANDCHECK_SAMPLE.name}")


if __name__ == "__main__":
    main()
