"""
Step 11b: the baseline evaluation, done one group of drugs at a time.

The full pair_month_full table is ~130 million rows, far too big to load into memory
on a laptop. Every result we need can be built up piece by piece instead:

  - AUPRC: instead of keeping every score, we keep a fine histogram of scores
    (positives and negatives per score bin) for each target, test year, and score.
    AUPRC computed from the histogram matches the exact value to within rounding:
    scores in the same bin are treated as ties, and bins are 0.001 wide on a log scale.
  - precision among the top 100: keep each group's top 100, then the overall top 100.
  - rows and positives per split: add up the counts.
  - warning counts and false alarms: add up the counts.
  - lead times: one row per label change, kept as we go (there are only thousands).
  - the 50%-precision cutoff: picked from the TRAIN histogram, then lead times for
    TEST label changes come from each label change's own score history, which we keep
    for the 60 months before it (small).

Each group is a set of whole drugs, and every calculation is per drug + side effect
pair, so splitting by drug gives the same answers as doing everything at once.
"""

from collections import defaultdict

import numpy as np
import pandas as pd

from src import config
from src.evaluate_baselines import KEYS, RANK_SCORES, alarm_onsets, lead_times
from src.signals import add_disproportionality, prr_rule, ror_rule
from src.splits import describe_splits, rolling_splits
from src.targets import add_label_targets, add_signal_target, label_targets, months_between

# Score histogram: log10(score) from -6 to 12 in steps of 0.001.
LOG_MIN, LOG_MAX, N_BINS = -6.0, 12.0, 18000


def _bin(score: pd.Series) -> np.ndarray:
    s = score.replace([np.inf, -np.inf], 10.0 ** LOG_MAX).fillna(10.0 ** LOG_MIN)
    lg = np.log10(np.clip(s.to_numpy(dtype=float), 10.0 ** LOG_MIN, 10.0 ** LOG_MAX))
    return np.clip(((lg - LOG_MIN) / (LOG_MAX - LOG_MIN) * N_BINS).astype(int), 0, N_BINS - 1)


def _bin_lower_edge(b: int) -> float:
    return 10.0 ** (LOG_MIN + b * (LOG_MAX - LOG_MIN) / N_BINS)


def auprc_from_hist(pos: np.ndarray, neg: np.ndarray) -> float:
    """Average precision, walking from the highest score bin down (ties = one bin)."""
    p, n = pos[::-1], neg[::-1]
    tp, fp = np.cumsum(p), np.cumsum(n)
    total = tp[-1]
    if total == 0:
        return np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        prec = np.where(tp + fp > 0, tp / (tp + fp), 0.0)
    return float(np.sum(prec * p) / total)


def cutoff_from_hist(pos: np.ndarray, neg: np.ndarray, target: float) -> float | None:
    """Lowest cutoff where precision of everything at or above it is >= target (>= 10 warnings)."""
    p, n = pos[::-1], neg[::-1]
    tp, fp = np.cumsum(p), np.cumsum(n)
    with np.errstate(invalid="ignore", divide="ignore"):
        prec = np.where(tp + fp > 0, tp / (tp + fp), 0.0)
    ok = np.where((prec >= target) & (tp + fp >= 10))[0]
    if not len(ok):
        return None
    return _bin_lower_edge(N_BINS - 1 - ok[-1])


class LevelAccumulator:
    """Collects everything the milestone report needs for one side effect level."""

    def __init__(self, key_levels: pd.DataFrame, level: str):
        self.level = level
        kl = key_levels[key_levels["level"] == level].copy()
        kl["label_month"] = pd.to_datetime(kl["label_month"])
        self.kl = kl
        self.regs = sorted(kl["regulator"].unique()) + ["ANY"]
        self.events = {r: (kl.groupby(KEYS, as_index=False)["label_month"].min() if r == "ANY"
                           else kl[kl["regulator"] == r][KEYS + ["label_month"]].drop_duplicates())
                       for r in self.regs}
        self.targets = ["y_signal"] + label_targets(kl)
        self.years = list(config.TEST_YEARS)
        self.rules = [("PRR", c) for c in config.PRR_CUTOFFS] + [("ROR", c) for c in config.ROR_CUTOFFS]

        # running totals
        self.hist = defaultdict(lambda: np.zeros((2, N_BINS)))     # (target, year, score, part) -> [neg, pos]
        self.top = {}                                               # (target, year, score) -> top-100 rows
        self.split_parts = []                                       # describe_splits outputs, summed later
        self.onsets = defaultdict(lambda: [0, 0])                   # (reg, rule, cutoff) -> [warnings, true]
        self.usable_drugs = defaultdict(set)                        # reg -> drugs with usable rows
        self.usable_years = defaultdict(set)
        self.leads = defaultdict(list)                              # (reg, rule, cutoff) -> lead tables
        self.event_history = []                                     # score history before each label change
        self.example_series = []                                    # full series of labelled pairs (for the plot)
        self.seen_ingredients = set()

    # ------------------------------------------------------------------
    def add(self, pm: pd.DataFrame) -> None:
        """Process one group of drugs (rows of pair_month_full for this level)."""
        if pm.empty:
            return
        pm = pm[pm["level"] == self.level].reset_index(drop=True)
        self.seen_ingredients |= set(pm["ingredient"].unique())
        df = add_disproportionality(pm)
        df = add_signal_target(df).reset_index(drop=True)
        df = add_label_targets(df, self.kl).reset_index(drop=True)
        months = df["month"]

        # rows and positives per split
        for t in self.targets:
            self.split_parts.append(describe_splits(months, df[t]).assign(target=t))

        # score histograms and top 100, for each target / test year / score
        bins = {s: _bin(df[s]) for s in RANK_SCORES}
        for t in self.targets:
            y = df[t]
            for year, train, test in rolling_splits(months):
                for part, mask in (("train", train), ("test", test)):
                    m = (mask & y.notna()).to_numpy()
                    if not m.any():
                        continue
                    yy = y.to_numpy()[m].astype(int)
                    for s in RANK_SCORES:
                        h = self.hist[(t, year, s, part)]
                        np.add.at(h[1], bins[s][m][yy == 1], 1)
                        np.add.at(h[0], bins[s][m][yy == 0], 1)
                        if part == "test":
                            cand = pd.DataFrame({"score": df[s].to_numpy()[m], "y": yy})
                            cand["score"] = cand["score"].replace([np.inf, -np.inf], 1e12)
                            key = (t, year, s)
                            both = pd.concat([self.top.get(key), cand.nlargest(100, "score")])
                            self.top[key] = both.nlargest(100, "score")

        # fixed-rule warnings and lead times
        ingredients = set(df["ingredient"])
        flags = {(stat, c): (prr_rule(df, c) if stat == "PRR" else ror_rule(df, c))
                 for stat, c in self.rules}
        # When each warning switches on (same for every regulator, so worked out once).
        onsets = {k: alarm_onsets(df, f) for k, f in flags.items()}
        for reg in self.regs:
            y_col = f"y_label_{reg}"
            if y_col not in df:
                continue
            usable = df[y_col].notna()
            self.usable_drugs[reg] |= set(df.loc[usable, "ingredient"])
            self.usable_years[reg] |= set(df.loc[usable, "month"].dt.year)
            ev = self.events[reg]
            ev = ev[ev["ingredient"].isin(ingredients)
                    & (ev["label_month"] >= pd.Timestamp(config.FIRST_PREDICTION_MONTH))]
            for (stat, c), flag in flags.items():
                onset = onsets[(stat, c)] & usable
                k = (reg, stat, c)
                self.onsets[k][0] += int(onset.sum())
                self.onsets[k][1] += int((onset & (df[y_col] == 1)).sum())
                if len(ev):
                    self.leads[k].append(lead_times(df, flag, ev))

        # score history before each label change (for the 50%-precision lead times)
        ev = self.events["ANY"]
        ev = ev[ev["ingredient"].isin(ingredients)]
        if len(ev):
            h = df[KEYS + ["month", "prr_lo"]].merge(ev, on=KEYS)
            gap = months_between(h["label_month"], h["month"])
            self.event_history.append(h[(gap >= 1) & (gap <= config.LEAD_LOOKBACK_MONTHS)])
            self.example_series.append(
                df[KEYS + ["month", "prr", "signal", "a"]].merge(ev[KEYS].drop_duplicates(), on=KEYS))

    # ------------------------------------------------------------------
    def _missed_events(self, reg: str) -> pd.DataFrame:
        """Label changes whose drug never appears in FAERS: they count as missed."""
        ev = self.events[reg]
        ev = ev[~ev["ingredient"].isin(self.seen_ingredients)
                & (ev["label_month"] >= pd.Timestamp(config.FIRST_PREDICTION_MONTH))]
        return ev.assign(lead=np.nan, caught=False)

    def results(self) -> dict[str, pd.DataFrame]:
        lv = self.level

        # splits
        splits = (pd.concat(self.split_parts).groupby(["target", "test_year"], as_index=False).sum()
                  .assign(level=lv)) if self.split_parts else pd.DataFrame()

        # AUPRC
        auprc_rows = []
        for t in self.targets:
            for year in self.years:
                for s in RANK_SCORES:
                    h = self.hist.get((t, year, s, "test"))
                    if h is None or h[1].sum() == 0:
                        continue
                    top = self.top.get((t, year, s))
                    auprc_rows.append({
                        "level": lv, "target": t, "test_year": year, "score": s,
                        "rows": int(h.sum()), "positives": int(h[1].sum()),
                        "base_rate": h[1].sum() / h.sum(),
                        "auprc": auprc_from_hist(h[1], h[0]),
                        "precision_at_100": top["y"].mean() if top is not None else np.nan})
        auprc = pd.DataFrame(auprc_rows)

        # fixed-rule sweep
        sweep_rows = []
        for reg in self.regs:
            n_drugs, n_years = len(self.usable_drugs[reg]), len(self.usable_years[reg])
            for stat, c in self.rules:
                k = (reg, stat, c)
                lt = pd.concat(self.leads[k] + [self._missed_events(reg)], ignore_index=True)
                warnings, true = self.onsets[k]
                sweep_rows.append({
                    "level": lv, "regulator": reg, "rule": stat, "cutoff": c,
                    "label_changes": len(lt),
                    "catch_rate": lt["caught"].astype(float).mean() if len(lt) else np.nan,
                    "median_lead_months": lt["lead"].median(),
                    "warnings": warnings,
                    "warning_precision": true / warnings if warnings else np.nan,
                    "false_alarms_per_drug_year": (warnings - true) / max(1, n_drugs * n_years)})
        sweep = pd.DataFrame(sweep_rows)

        # 50%-precision cutoff (picked on train years), lead times on test-year label changes
        hist_df = (pd.concat(self.event_history, ignore_index=True) if self.event_history
                   else pd.DataFrame(columns=KEYS + ["month", "prr_lo", "label_month"]))
        tp_rows = []
        for reg in self.regs:
            y_col = f"y_label_{reg}"
            if y_col not in self.targets:
                continue
            ev_all = self.events[reg]
            for year in self.years:
                h_tr = self.hist.get((y_col, year, "prr_lo", "train"))
                h_te = self.hist.get((y_col, year, "prr_lo", "test"))
                cut = cutoff_from_hist(h_tr[1], h_tr[0], config.TARGET_PRECISION) if h_tr is not None else None
                row = {"level": lv, "regulator": reg, "test_year": year, "score": "prr_lo",
                       "cutoff": cut, "train_positives": int(h_tr[1].sum()) if h_tr is not None else 0}
                if cut is not None:
                    ev = ev_all[ev_all["label_month"].dt.year == year]
                    flagged = hist_df[hist_df["prr_lo"] >= cut].merge(ev, on=KEYS + ["label_month"])
                    gap = months_between(flagged["label_month"], flagged["month"])
                    first = flagged.assign(lead=gap).groupby(KEYS + ["label_month"])["lead"].max()
                    lt = ev.merge(first.rename("lead").reset_index(), on=KEYS + ["label_month"], how="left")
                    lo = int(np.searchsorted([_bin_lower_edge(b) for b in range(N_BINS)], cut))
                    test_prec = (h_te[1][lo:].sum() / h_te[:, lo:].sum()
                                 if h_te is not None and h_te[:, lo:].sum() else np.nan)
                    row.update({"test_label_changes": len(lt),
                                "catch_rate": lt["lead"].notna().mean() if len(lt) else np.nan,
                                "median_lead_months": lt["lead"].median(),
                                "test_precision": test_prec})
                tp_rows.append(row)
        target_precision = pd.DataFrame(tp_rows)

        # lead times of the standard signal rule (PRR >= 2), for the example plot
        k = ("ANY", "PRR", config.SIGNAL_MIN_PRR)
        signal_leads = (pd.concat(self.leads[k], ignore_index=True) if self.leads.get(k)
                        else pd.DataFrame(columns=KEYS + ["label_month", "lead", "caught"]))
        series = (pd.concat(self.example_series, ignore_index=True) if self.example_series
                  else pd.DataFrame(columns=KEYS + ["month", "prr", "signal", "a"]))
        return {"splits": splits, "auprc": auprc, "rule_sweep": sweep,
                "target_precision": target_precision,
                "signal_leads": signal_leads, "example_series": series}
