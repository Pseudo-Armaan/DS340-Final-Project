"""
Step 6: build the full answer key (FDA + EMA) and the hand-check sample.

Runs the FDA and EMA extraction, matches names to RxNorm and MedDRA, and saves:
    data/answer_key.csv          one row per extracted label change (all details)
    data/answer_key_levels.csv   one row per (regulator, ingredient, level, event, label_month)
    data/handcheck_sample.csv    200 random rows for you to check by hand

Usage (needs internet + OPENAI_API_KEY):
    python -m src.build_answer_key --sample 20     # try 20 SrLC pages + 2 PRAC PDFs first
    python -m src.build_answer_key                 # everything

A sample run prints what it cost, so you can estimate the full run. Its answers are
cached, so the full run reuses them instead of paying again. A sample run does NOT
overwrite the answer key or the hand-check sample.
"""

import argparse

import duckdb
import pandas as pd

from src import config
from src.answer_key_ema import extract_ema, pdf_text
from src.answer_key_fda import extract_fda
from src.srlc_pages import load_pages, read_srlc_list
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
    p = argparse.ArgumentParser()
    p.add_argument("--sample", type=int, default=0,
                   help="only read this many SrLC pages (and a couple of PRAC PDFs), to check cost")
    args, _ = p.parse_known_args()       # ignore run_milestone's own options (e.g. --only)

    llm = LLM()
    meddra = load_meddra()
    levels = event_levels(meddra)
    term_pt = meddra["term_pt"] if len(meddra["term_pt"]) else faers_pt_terms()
    matcher = TermMatcher(term_pt)

    pages = load_pages(read_srlc_list())
    pdfs = sorted(config.PRAC_DIR.glob("*.pdf"))
    if args.sample:
        pages = pages.sample(min(args.sample, len(pages)), random_state=config.RANDOM_SEED)
        pdfs = pdfs[:: max(1, len(pdfs) // 2)][:2]           # two PDFs, spread out in time
        print(f"SAMPLE RUN: {len(pages)} SrLC pages, {len(pdfs)} PRAC PDFs")

    print("Extracting FDA label changes...")
    fda = extract_fda(llm, pages)
    fda_calls, fda_cost = llm.calls + llm.cached, llm.cost()
    print("Extracting EMA signal decisions...")
    ema = extract_ema(llm, docs=[(f.name, pdf_text(f)) for f in pdfs])
    print(llm.report())

    if args.sample:
        # Scale the sample's cost up to the full run.
        n_pages = len(load_pages(read_srlc_list()))
        n_pdfs = len(list(config.PRAC_DIR.glob("*.pdf")))
        ema_cost = llm.cost() - fda_cost
        est = fda_cost * n_pages / max(1, len(pages)) + ema_cost * n_pdfs / max(1, len(pdfs))
        print(f"\nSample: FDA {fda_calls} calls for {len(pages)} pages; "
              f"{len(fda)} FDA + {len(ema)} EMA side effects found.")
        print(f"Estimated cost of the full run: about ${est:.2f} "
              f"({n_pages:,} pages, {n_pdfs} PDFs). Already-paid answers will be reused.")
        # Save the sample so you can read every result next to its source text.
        sample_file = config.DATA / "answer_key_sample.csv"
        pd.concat([fda, ema], ignore_index=True).to_csv(sample_file, index=False)
        print(f"All sample results saved to {sample_file} (open it in Excel to check them).")
        both = pd.concat([fda, ema], ignore_index=True)
        if len(both) and "evidence_found" in both:
            print(f"Evidence quote found in the source text: {both['evidence_found'].mean():.0%} of rows "
                  f"(rows with evidence_found = False are the first ones to check)")
        if len(fda):
            print(f"\nFDA side effects per label change: "
                  f"{len(fda) / max(1, fda.groupby(['drug_text', 'label_date', 'section']).ngroups):.1f}")
            print("Example FDA results:")
            print(fda[["drug_text", "label_date", "section", "side_effect_text"]].head(15).to_string(index=False))
        if len(ema):
            print(f"\nEMA signals per document: {len(ema.drop_duplicates(['source_file', 'side_effect_text'])) / max(1, len(pdfs)):.1f} "
                  f"({len(ema)} rows, one per substance)")
            print(ema[["drug_text", "label_date", "side_effect_text"]].head(10).to_string(index=False))
        return

    key = pd.concat([fda, ema], ignore_index=True)
    print("Matching drugs and side effects...")
    key = add_matches(key, matcher, meddra)
    key.to_csv(config.ANSWER_KEY, index=False)

    levels_df = to_level_rows(key, levels)
    levels_df.to_csv(LEVELS_FILE, index=False)

    summary = summarize(key, levels_df)
    print(summary.to_string(index=False))

    # Don't overwrite a hand-check you've already started filling in.
    if config.HANDCHECK_SAMPLE.exists() and pd.read_csv(config.HANDCHECK_SAMPLE, dtype=str)[
            ["ok_drug", "ok_side_effect", "ok_pt", "ok_new"]].fillna("").ne("").any().any():
        alt = config.HANDCHECK_SAMPLE.with_name("handcheck_sample_NEW.csv")
        make_sample(key).to_csv(alt, index=False)
        print(f"Your filled-in hand-check was kept. A fresh sample was saved as {alt.name}.")
    else:
        make_sample(key).to_csv(config.HANDCHECK_SAMPLE, index=False)
    print(f"Saved {config.ANSWER_KEY.name}, {LEVELS_FILE.name}, {config.HANDCHECK_SAMPLE.name}")


if __name__ == "__main__":
    main()
