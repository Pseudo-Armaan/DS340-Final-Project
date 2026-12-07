"""
Step 11: evaluate the PRR/ROR baselines with the time-travel test.

Three kinds of results, all saved for the milestone:

1. Ranking quality (AUPRC) on each rolling test year, for each target:
   how well does each score put true positives at the top?

2. Fixed-rule sweep (lead time vs. false alarms), for each regulator:
   for each PRR / ROR cutoff, treat "rule is on" as a warning and measure
     - catch rate:   share of label changes with a warning on in the 12 months before
     - median lead:  sustained lead, the unbroken warning run reaching back from the
                     last warning before the change (capped at 60 months)
     - false alarms per drug per year: warnings that are NOT followed by a label
       change within 12 months
   These rules learn nothing, so they can be run over all years at once.

3. Target precision (the proposal's headline metric): on each split, pick the
   prr_lo cutoff where at least 50% of TRAIN warnings come true, then report the
   catch rate and lead time for label changes in the TEST year.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src import config
from src.signals import prr_rule, ror_rule
from src.splits import rolling_splits
from src.targets import months_between

KEYS = ["ingredient", "level", "event"]
RANK_SCORES = ["prr_lo", "ror_lo", "prr", "a"]   # "a" = raw case count, a very simple baseline


def _finite(s: pd.Series) -> pd.Series:
    return s.replace([np.inf, -np.inf], 1e12).fillna(0)


# ---------------------------------------------------------------------------
# 1. Ranking quality
# ---------------------------------------------------------------------------
def auprc_table(df: pd.DataFrame, targets: list[str], level: str) -> pd.DataFrame:
    rows = []
    for t in targets:
        for year, _, test in rolling_splits(df["month"]):
            m = test & df[t].notna()
            y = df.loc[m, t]
            if y.sum() == 0:
                continue
            for s in RANK_SCORES:
                score = _finite(df.loc[m, s])
                top = score.sort_values(ascending=False).index[:100]
                rows.append({"level": level, "target": t, "test_year": year, "score": s,
                             "rows": int(m.sum()), "positives": int(y.sum()),
                             "base_rate": y.mean(),
                             "auprc": average_precision_score(y, score),
                             "precision_at_100": df.loc[top, t].mean()})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Helpers for warnings
# ---------------------------------------------------------------------------
def alarm_onsets(df: pd.DataFrame, flag: pd.Series) -> pd.Series:
    """True in the month a warning switches on (it was off, or missing, the month before)."""
    d = df[KEYS + ["month"]].assign(_f=flag.values)
    d = d.sort_values(KEYS + ["month"])
    prev_f = d.groupby(KEYS, sort=False)["_f"].shift(1, fill_value=False)
    prev_m = d.groupby(KEYS, sort=False)["month"].shift(1)
    contiguous = months_between(d["month"], prev_m) == 1
    onset = d["_f"] & ~(prev_f & contiguous)
    return onset.reindex(df.index)


def sustained_lead(flagged: pd.DataFrame) -> pd.DataFrame:
    """Sustained lead time per label change, from the months a warning was on.

    flagged: one row per (ingredient, level, event, label_month, month) where the warning is on.
    A label change is caught if the warning is on in at least one of the HORIZON months before
    it. The lead is then the length of the unbroken run of "on" months that reaches back from
    that latest warning (a month that is off, or missing from the table, ends the run), capped
    at LEAD_LOOKBACK_MONTHS. Returns KEYS + label_month + lead, caught label changes only.
    """
    ek = KEYS + ["label_month"]
    gap = months_between(flagged["label_month"], flagged["month"])
    m = flagged.loc[(gap >= 1) & (gap <= config.LEAD_LOOKBACK_MONTHS), ek].assign(gap=gap)
    if m.empty:
        return flagged[ek].iloc[0:0].assign(lead=pd.Series(dtype=float))
    m = m.drop_duplicates().sort_values(ek + ["gap"])
    g = m.groupby(ek, sort=False)["gap"]
    run = (g.diff() != 1).groupby([m[k] for k in ek], sort=False).cumsum()   # 1 = run nearest the label
    first = m[(run == 1) & (g.transform("min") <= config.HORIZON_MONTHS)]
    return first.groupby(ek, as_index=False)["gap"].max().rename(columns={"gap": "lead"})


def lead_times(df: pd.DataFrame, flag: pd.Series, events: pd.DataFrame) -> pd.DataFrame:
    """For each label change: sustained lead time (see sustained_lead) and whether it was caught.

    events: ingredient, level, event, label_month. Events with no FAERS rows count as missed.
    """
    flagged = df.loc[flag.values, KEYS + ["month"]]
    ev = events[KEYS + ["label_month"]].drop_duplicates()
    first = sustained_lead(ev.merge(flagged, on=KEYS))
    out = ev.merge(first, on=KEYS + ["label_month"], how="left")
    out["caught"] = out["lead"].notna()
    return out


def warning_summary(df, flag, y_col, events) -> dict:
    """Catch rate, median lead, onset precision, and false alarms per drug per year."""
    usable = df[y_col].notna()
    onset = alarm_onsets(df, flag) & usable
    true_onset = onset & (df[y_col] == 1)
    n_drugs = df.loc[usable, "ingredient"].nunique()
    n_years = df.loc[usable, "month"].dt.year.nunique()
    lt = lead_times(df, flag, events)
    return {
        "label_changes": len(lt),
        "catch_rate": lt["caught"].mean() if len(lt) else np.nan,
        "median_lead_months": lt["lead"].median(),
        "warnings": int(onset.sum()),
        "warning_precision": true_onset.sum() / onset.sum() if onset.sum() else np.nan,
        "false_alarms_per_drug_year": (onset.sum() - true_onset.sum()) / max(1, n_drugs * n_years),
    }


# ---------------------------------------------------------------------------
# 2. Fixed-rule sweep
# ---------------------------------------------------------------------------
def rule_sweep(df: pd.DataFrame, key_levels: pd.DataFrame, level: str) -> pd.DataFrame:
    rows = []
    kl = key_levels[key_levels["level"] == level]
    regs = sorted(kl["regulator"].unique()) + ["ANY"]
    rules = [("PRR", c, prr_rule(df, c)) for c in config.PRR_CUTOFFS] + \
            [("ROR", c, ror_rule(df, c)) for c in config.ROR_CUTOFFS]
    for reg in regs:
        y_col = f"y_label_{reg}"
        if y_col not in df:
            continue
        events = kl if reg == "ANY" else kl[kl["regulator"] == reg]
        if reg == "ANY":
            events = events.groupby(KEYS, as_index=False)["label_month"].min()
        events = events[events["label_month"] >= pd.Timestamp(config.FIRST_PREDICTION_MONTH)]
        for stat, cutoff, flag in rules:
            rows.append({"level": level, "regulator": reg, "rule": stat, "cutoff": cutoff,
                         **warning_summary(df, flag, y_col, events)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 3. Target precision on rolling splits
# ---------------------------------------------------------------------------
def pick_cutoff(score: pd.Series, y: pd.Series, target: float) -> float | None:
    """Lowest cutoff (most warnings) where precision on these rows is still >= target."""
    order = np.argsort(-score.values)
    s, yy = score.values[order], y.values[order]
    prec = np.cumsum(yy) / np.arange(1, len(yy) + 1)
    ok = np.where(prec >= target)[0]
    ok = ok[ok >= 9]                       # need at least 10 warnings to trust the precision
    return float(s[ok[-1]]) if len(ok) else None


def target_precision_table(df: pd.DataFrame, key_levels: pd.DataFrame, level: str,
                           score_col: str = "prr_lo") -> pd.DataFrame:
    rows = []
    kl = key_levels[key_levels["level"] == level]
    score = _finite(df[score_col])
    for reg in sorted(kl["regulator"].unique()) + ["ANY"]:
        y_col = f"y_label_{reg}"
        if y_col not in df:
            continue
        events = kl if reg == "ANY" else kl[kl["regulator"] == reg]
        if reg == "ANY":
            events = events.groupby(KEYS, as_index=False)["label_month"].min()
        for year, train, test in rolling_splits(df["month"]):
            tr = train & df[y_col].notna()
            cut = pick_cutoff(score[tr], df.loc[tr, y_col], config.TARGET_PRECISION)
            row = {"level": level, "regulator": reg, "test_year": year, "score": score_col,
                   "cutoff": cut, "train_positives": int(df.loc[tr, y_col].sum())}
            if cut is not None:
                flag = score >= cut
                te = test & df[y_col].notna()
                ev = events[events["label_month"].dt.year == year]
                lt = lead_times(df, flag, ev)
                row.update({
                    "test_label_changes": len(lt),
                    "catch_rate": lt["caught"].mean() if len(lt) else np.nan,
                    "median_lead_months": lt["lead"].median(),
                    "test_precision": df.loc[te & flag, y_col].mean() if (te & flag).any() else np.nan,
                })
            rows.append(row)
    return pd.DataFrame(rows)
