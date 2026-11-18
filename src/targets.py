"""
Step 9: the two things we predict, for every pair and month.

1. y_signal (easier target, thousands of positives):
       the pair is NOT a signal at month m, but becomes one in months m+1 .. m+12.
   Rows that are already a signal are left out (NaN): predicting "still a signal" is too easy.

2. y_label_<REG> (main target), for REG in FDA, EMA, ANY:
       the regulator adds this side effect to this drug's label in months m+1 .. m+12.
   Rows at or after the label month are left out: the side effect is already on the label.
   Only drugs that appear in that regulator's answer key are kept, because for other drugs
   we can't tell "never labeled" apart from "not covered by our answer key".

For both targets, rows whose 12-month window runs past the end of our data are left
out (NaN), since we can't know their answer. Rows before FIRST_PREDICTION_MONTH are
also left out (FAERS warm-up period).

Leakage check: the inputs at month m only use reports received by m (see
clean_faers.py). The answers only use months after m. Never the other way round.
"""

import numpy as np
import pandas as pd

from src import config


def months_between(later: pd.Series, earlier: pd.Series) -> pd.Series:
    """Whole months from `earlier` to `later` (NaN if either is missing)."""
    return ((later.dt.year - earlier.dt.year) * 12 + (later.dt.month - earlier.dt.month)).astype(float)


def _observable(month: pd.Series, last_month: str) -> pd.Series:
    """True if the whole 12-month window after `month` is inside our data."""
    last = pd.Timestamp(last_month)
    return (month >= pd.Timestamp(config.FIRST_PREDICTION_MONTH)) & \
           (months_between(pd.Series(last, index=month.index), month) >= config.HORIZON_MONTHS)


# ---------------------------------------------------------------------------
# Target 1: becomes a signal within 12 months
# ---------------------------------------------------------------------------
def add_signal_target(df: pd.DataFrame) -> pd.DataFrame:
    """df must have ingredient, level, event, month, signal. Adds y_signal (1 / 0 / NaN)."""
    df = df.sort_values(["ingredient", "level", "event", "month"]).copy()
    keys = ["ingredient", "level", "event"]

    # For each row: the next month AFTER this one where the pair is a signal.
    # Rows are sorted by month, so "look at the next row, then fill backwards"
    # gives the earliest signal month among all later rows of the same pair.
    df["_sig"] = df["month"].where(df["signal"])
    df["_next"] = df.groupby(keys, sort=False)["_sig"].shift(-1)
    nxt = df.groupby(keys, sort=False)["_next"].bfill()
    gap = months_between(nxt, df["month"])

    y = ((gap >= 1) & (gap <= config.HORIZON_MONTHS)).astype(float)
    y[df["signal"]] = np.nan                                      # already a signal
    y[~_observable(df["month"], config.LAST_MONTH)] = np.nan      # can't see the answer
    df["y_signal"] = y
    df["months_to_signal"] = gap
    return df.drop(columns=["_sig", "_next"])


# ---------------------------------------------------------------------------
# Target 2: label change within 12 months
# ---------------------------------------------------------------------------
def add_label_targets(df: pd.DataFrame, key_levels: pd.DataFrame) -> pd.DataFrame:
    """key_levels: regulator, ingredient, level, event, label_month (from term_matching.to_level_rows)."""
    df = df.copy()
    key_levels = key_levels.copy()
    key_levels["label_month"] = pd.to_datetime(key_levels["label_month"])
    keys = ["ingredient", "level", "event"]
    last_label = f"{config.LABEL_END_YEAR}-12-01"

    per_reg = {r: g for r, g in key_levels.groupby("regulator")}
    per_reg["ANY"] = key_levels.groupby(keys, as_index=False)["label_month"].min()

    for reg, g in per_reg.items():
        first = g.groupby(keys, as_index=False)["label_month"].min().rename(
            columns={"label_month": f"label_month_{reg}"})
        df = df.merge(first, on=keys, how="left")
        lm = df[f"label_month_{reg}"]
        gap = months_between(lm, df["month"])

        y = ((gap >= 1) & (gap <= config.HORIZON_MONTHS)).astype(float)
        y[gap <= 0] = np.nan                                         # already on the label
        y[~df["ingredient"].isin(set(g["ingredient"]))] = np.nan      # drug not in this answer key
        y[~_observable(df["month"], last_label)] = np.nan             # window runs past our labels
        df[f"y_label_{reg}"] = y
    return df


def label_targets(key_levels: pd.DataFrame) -> list[str]:
    return [f"y_label_{r}" for r in sorted(key_levels["regulator"].unique())] + ["y_label_ANY"]
