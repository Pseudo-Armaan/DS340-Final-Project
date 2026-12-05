"""
Step 7: hand-check the LLM extraction.

make_sample(): picks 200 random answer key rows (split evenly between FDA and
EMA) and writes them to data/handcheck_sample.csv with empty columns to fill in.

How to fill it in: open the CSV in Excel or Google Sheets. For each row, read
`source_text` and write Y or N in:
    ok_drug         is drug_text / ingredient the right drug?
    ok_side_effect  is side_effect_text a side effect this change really adds?
    ok_pt           is `pt` the right MedDRA term for it? (leave blank if pt is empty)
    ok_new          is it a NEW risk (not rewording of an old one)?
Save it with the same name.

score(): reads the filled file and reports accuracy for each column, which goes
in the milestone report and the paper.

Usage:
    python -m src.handcheck score
"""

import sys

import pandas as pd

from src import config

CHECK_COLS = ["ok_drug", "ok_side_effect", "ok_pt", "ok_new"]
SHOW_COLS = ["regulator", "source_file", "label_date", "drug_text", "ingredient",
             "side_effect_text", "meddra_guess", "pt", "pt_match",
             "evidence", "evidence_found", "source_text"]


def make_sample(key: pd.DataFrame, n: int = config.HANDCHECK_N) -> pd.DataFrame:
    """Random rows, split evenly across regulators when possible."""
    regs = key["regulator"].unique()
    per = max(1, n // max(1, len(regs)))
    parts = [g.sample(min(per, len(g)), random_state=config.RANDOM_SEED)
             for _, g in key.groupby("regulator")]
    sample = pd.concat(parts)
    if len(sample) < n:                                   # top up if one regulator is small
        rest = key.drop(sample.index)
        sample = pd.concat([sample, rest.sample(min(n - len(sample), len(rest)),
                                                random_state=config.RANDOM_SEED)])
    sample = sample[[c for c in SHOW_COLS if c in sample.columns]].copy()
    for c in CHECK_COLS:
        sample[c] = ""
    return sample.reset_index(drop=True)


def score(path=config.HANDCHECK_SAMPLE) -> pd.DataFrame:
    """Share of 'Y' answers per check column, overall and per regulator."""
    df = pd.read_csv(path, dtype=str).fillna("")
    rows = []
    for reg, g in [("ALL", df)] + list(df.groupby("regulator")):
        row = {"regulator": reg}
        for c in CHECK_COLS:
            answered = g[c].str.upper().str.strip().isin(["Y", "N"])
            row[c] = (g.loc[answered, c].str.upper().str.strip() == "Y").mean() if answered.any() else None
            row[f"{c}_n"] = int(answered.sum())
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "score":
        print(score().to_string(index=False))
    else:
        print(__doc__)
