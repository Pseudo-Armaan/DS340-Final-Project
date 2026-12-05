"""
Step 13: the main model. Gradient boosted trees (LightGBM) on each pair's monthly
report history, compared head to head with the PRR/ROR baselines.

Question (same as the baselines): for drug D and side effect E at month m, will the
regulator add E to D's label in months m+1 .. m+12?

Inputs at month m use only reports received by m (pair_month_full is already built
that way). Features are the pair's current 2x2 counts and scores PLUS how they have
been moving: growth over 1/3/6/12 months, change in PRR, share of serious and
doctor reports, how long the pair and the drug have existed, how long it has been a
signal, and so on. The baselines only see the current score; the model sees the trend.

Same rolling "time travel" splits as the baselines (src/splits.py). For each test year Y:
    fit rows    = months 2015-01 .. Dec of Y-3       (train the trees)
    calib rows  = the 12 months of Y-2               (early stopping + pick the cutoff)
    test rows   = months of year Y                   (score it, report it)
Every score (the model, prr_lo, ror_lo) gets its warning cutoff picked on the SAME
calib rows and is judged on the SAME test rows, so the comparison is fair.

Leakage guard: pair_month_full keeps a pair only if it EVER reaches 3 cases, so a row
with a = 1 secretly tells you the pair will grow. We only train and evaluate on rows
that already have >= 3 cases at month m (when existence is known at m). Features can
still look back at earlier months of the pair.

Memory: like the milestone report, everything runs one group of drugs at a time.
  pass 1: build features, keep every positive row + a random sample of negatives
          (weighted back up) -> train one model per (target, test year)
  pass 2: build features again, score calib + test rows with the right model, and add
          to score histograms (exact AUPRC), calibration bins, and per-label-change
          score histories (for lead times)

Outputs (results/model/):
    auprc.csv, auprc_summary.csv         ranking quality, model vs. baselines
    lead_at_precision.csv, lead_summary.csv
                                         catch rate + months of warning at fixed precision
    calibration.csv, calibration.png     does "30%" mean 30%?
    feature_importance.csv/.png
    lead_vs_precision.png                the headline plot
    example_*.png                        demo: score over time vs. the real label change
    README.md

Usage:
    python -m src.train_gbm                          # PT level, ANY + FDA targets
    python -m src.train_gbm --quick                  # first 3 drug groups only (smoke test)
    python -m src.train_gbm --level HLT --neg-rate 0.01
"""

import argparse
from collections import defaultdict

import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import config
from src.signals import add_disproportionality
from src.splits import rolling_splits
from src.streaming_eval import _bin, _bin_lower_edge, auprc_from_hist, cutoff_from_hist, N_BINS
from src.targets import add_label_targets, months_between

KEYS = ["ingredient", "level", "event"]
MODEL_OUT = config.OUT / "model"
LEVELS_FILE = config.DATA / "answer_key_levels.csv"

DEFAULT_TARGETS = ["y_label_ANY", "y_label_FDA"]
SCORES = ["model", "prr_lo", "ror_lo"]                 # what gets compared
# Points on the lead-vs-precision curve. On real FAERS, label changes are so rare (base rate
# ~0.05%) that no baseline ever reaches 50% precision, so the curve has to start low.
PRECISION_TARGETS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5]
HEADLINE_PRECISION = 0.05    # the precision used for the headline table and the example plots
NEG_RATE = 0.01          # share of negative rows kept for training (positives: all kept)
MIN_ROW_CASES = config.MIN_PAIR_CASES                  # see "Leakage guard" above
CAL_BINS = 10
MIN_FIT_POSITIVES = 50   # fewer than this and trees just memorise noise: skip that test year

LGB_PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=31, min_child_samples=50,
                  feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0,
                  verbose=-1, seed=config.RANDOM_SEED)
MAX_ROUNDS, EARLY_STOP = 1000, 50


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------
def _log(x):
    return np.log(np.clip(pd.Series(x, dtype=float).replace([np.inf, -np.inf], 1e12), 1e-6, None))


def add_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """df: one group of whole drugs with disproportionality columns. Returns (df, feature names).

    Every feature at month m uses only rows at months <= m of the same pair / drug.
    """
    df = df.sort_values(KEYS + ["month"]).reset_index(drop=True)
    g = df.groupby(KEYS, sort=False)
    a = df["a"].astype(float)
    f = pd.DataFrame(index=df.index)

    # --- current counts and scores ---
    f["log_a"] = np.log1p(a)
    f["log_drug_n"] = np.log1p(df["drug_n"].astype(float))
    f["log_event_n"] = np.log1p(df["event_n"].astype(float))
    f["drug_share"] = _log(df["drug_n"] / df["total_n"])        # how big is this drug in FAERS
    f["event_share"] = _log(df["event_n"] / df["total_n"])      # how common is this side effect
    f["log_prr"] = _log(df["prr"])
    f["log_prr_lo"] = _log(df["prr_lo"])
    f["log_ror_lo"] = _log(df["ror_lo"])
    f["log_chi2"] = np.log1p(df["chi2"].astype(float))
    f["is_signal"] = df["signal"].astype(int)

    # --- who reported it and how bad ---
    f["share_serious"] = df["a_serious"] / a
    f["share_hp"] = df["a_hp"] / a
    f["share_consumer"] = df["a_consumer"] / a

    # --- age ---
    first_pair = g["month"].transform("min")
    first_drug = df.groupby("ingredient")["month"].transform("min")
    f["pair_age"] = months_between(df["month"], first_pair)
    f["drug_age"] = months_between(df["month"], first_drug)

    # --- trends: compare with k months ago (NaN if that month is missing, 0 cases if the pair didn't exist yet) ---
    for k in (1, 3, 6, 12):
        prev_m = g["month"].shift(k)
        exact = months_between(df["month"], prev_m) == k
        a_k = g["a"].shift(k).where(exact).astype(float)
        a_k = a_k.where(~(f["pair_age"] < k), 0.0)                  # pair is newer than k months
        f[f"growth_{k}"] = np.log1p(a) - np.log1p(a_k)
        f[f"d_prr_lo_{k}"] = (f["log_prr_lo"] - g["prr_lo"].shift(k).pipe(_log)).where(exact)
    drug_prev = g["drug_n"].shift(12).where(months_between(df["month"], g["month"].shift(12)) == 12)
    f["excess_growth_12"] = f["growth_12"] - (np.log1p(df["drug_n"].astype(float)) - np.log1p(drug_prev))

    # --- signal history ---
    f["months_signal_on"] = g["signal"].cumsum()
    sig_month = df["month"].where(df["signal"])
    first_sig = sig_month.groupby([df[k] for k in KEYS], sort=False).cummin()
    f["months_since_first_signal"] = months_between(df["month"], first_sig)
    f["max_log_prr_lo"] = f["log_prr_lo"].groupby([df[k] for k in KEYS], sort=False).cummax()
    f["below_max_prr_lo"] = f["max_log_prr_lo"] - f["log_prr_lo"]

    # --- the drug's whole profile at month m (pairs with >= 3 cases only, see leakage guard) ---
    real = (df["a"] >= MIN_ROW_CASES)
    f["drug_n_events"] = np.log1p(real.groupby([df["ingredient"], df["month"]]).transform("sum"))
    sig = df["signal"] & real
    f["drug_n_signals"] = np.log1p(sig.groupby([df["ingredient"], df["month"]]).transform("sum"))

    f = f.replace([np.inf, -np.inf], np.nan).astype("float32")
    return pd.concat([df, f], axis=1), list(f.columns)


def prepare(pm: pd.DataFrame, key_levels: pd.DataFrame, level: str) -> tuple[pd.DataFrame, list[str]]:
    pm = pm[pm["level"] == level].reset_index(drop=True)
    df = add_disproportionality(pm)
    df, feats = add_features(df)
    df = add_label_targets(df, key_levels[key_levels["level"] == level]).reset_index(drop=True)
    return df, feats


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------
def windows(year: int) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """Inclusive month ranges for fit / calib / test, matching src/splits.py."""
    train_end = pd.Timestamp(year, 1, 1) - pd.DateOffset(months=config.HORIZON_MONTHS + 1)   # Dec Y-2
    calib_start = train_end - pd.DateOffset(months=11)                                       # Jan Y-2
    return {"fit": (pd.Timestamp(config.FIRST_PREDICTION_MONTH), calib_start - pd.DateOffset(months=1)),
            "calib": (calib_start, train_end),
            "test": (pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 1))}


def in_window(month: pd.Series, w) -> pd.Series:
    return (month >= w[0]) & (month <= w[1])


def usable(df: pd.DataFrame, target: str) -> pd.Series:
    return df[target].notna() & (df["a"] >= MIN_ROW_CASES)


# ---------------------------------------------------------------------------
# Pass 1: training sample -> models
# ---------------------------------------------------------------------------
def collect_sample(groups, key_levels, level, targets, neg_rate) -> tuple[dict, list[str]]:
    last_train = max(windows(y)["calib"][1] for y in config.TEST_YEARS)
    parts, feats = defaultdict(list), None
    for i, pm in enumerate(groups()):
        df, feats = prepare(pm, key_levels, level)
        rng = np.random.default_rng(config.RANDOM_SEED + i)
        for t in targets:
            if t not in df:
                continue
            m = usable(df, t) & (df["month"] <= last_train)
            d = df.loc[m, ["month"] + feats + [t]]
            keep = (d[t] == 1) | (rng.random(len(d)) < neg_rate)
            d = d[keep].rename(columns={t: "y"})
            d["w"] = np.where(d["y"] == 1, 1.0, 1.0 / neg_rate)
            parts[t].append(d)
        print(f"  pass 1: group {i + 1} done")
    sample = {t: pd.concat(v, ignore_index=True) for t, v in parts.items() if v}
    for t, s in sample.items():
        print(f"  {t}: training sample {len(s):,} rows, {int(s['y'].sum()):,} positives")
    return sample, feats


def train_models(sample: dict, feats: list[str]) -> tuple[dict, pd.DataFrame]:
    models, imp = {}, []
    for t, s in sample.items():
        for year in config.TEST_YEARS:
            w = windows(year)
            fit, cal = s[in_window(s["month"], w["fit"])], s[in_window(s["month"], w["calib"])]
            if fit["y"].sum() < MIN_FIT_POSITIVES:
                print(f"  {t} {year}: only {int(fit['y'].sum())} positives to fit on "
                      f"(< {MIN_FIT_POSITIVES}), skipping this test year")
                continue
            dfit = lgb.Dataset(fit[feats], fit["y"], weight=fit["w"])
            kw = {}
            if cal["y"].sum() >= 5:
                dcal = lgb.Dataset(cal[feats], cal["y"], weight=cal["w"], reference=dfit)
                kw = dict(valid_sets=[dcal], callbacks=[lgb.early_stopping(EARLY_STOP, verbose=False)])
            params = {**LGB_PARAMS, "metric": "average_precision"}
            booster = lgb.train(params, dfit, num_boost_round=MAX_ROUNDS if kw else 300, **kw)
            models[(t, year)] = booster
            imp.append(pd.DataFrame({"target": t, "test_year": year, "feature": feats,
                                     "gain": booster.feature_importance("gain")}))
            print(f"  {t} {year}: fit on {int(fit['y'].sum()):,} positives, "
                  f"{booster.best_iteration or booster.current_iteration()} trees")
    return models, (pd.concat(imp, ignore_index=True) if imp else pd.DataFrame())


# ---------------------------------------------------------------------------
# Pass 2: score and accumulate
# ---------------------------------------------------------------------------
class Scorer:
    def __init__(self, models, key_levels, level, targets, feats):
        self.models, self.feats, self.level, self.key_levels = models, feats, level, key_levels
        kl = key_levels[key_levels["level"] == level].copy()
        kl["label_month"] = pd.to_datetime(kl["label_month"])
        self.events = {"ANY": kl.groupby(KEYS, as_index=False)["label_month"].min()}
        for r, g in kl.groupby("regulator"):
            self.events[r] = g[KEYS + ["label_month"]].drop_duplicates()
        self.targets = [t for t in targets if any(k[0] == t for k in models)]
        self.hist = defaultdict(lambda: np.zeros((2, N_BINS)))      # (t, year, score, part)
        self.top = {}
        self.cal = defaultdict(lambda: np.zeros((3, CAL_BINS)))      # (t, year) -> n, sum_p, sum_y
        self.history = []                                            # score history before each test label change
        self.seen = set()

    def add(self, pm: pd.DataFrame) -> None:
        df, _ = prepare(pm, self.key_levels, self.level)
        self.seen |= set(df["ingredient"])
        for t in self.targets:
            reg = t.replace("y_label_", "")
            ev = self.events[reg]
            ev = ev[ev["ingredient"].isin(df["ingredient"])]
            for year in config.TEST_YEARS:
                model = self.models.get((t, year))
                if model is None:
                    continue
                w = windows(year)
                ok = usable(df, t)
                for part in ("calib", "test"):
                    m = (ok & in_window(df["month"], w[part])).to_numpy()
                    if not m.any():
                        continue
                    sub = df.loc[m]
                    y = sub[t].to_numpy().astype(int)
                    scores = {"model": model.predict(sub[self.feats]),
                              "prr_lo": sub["prr_lo"].to_numpy(), "ror_lo": sub["ror_lo"].to_numpy()}
                    for s, v in scores.items():
                        b = _bin(pd.Series(v))
                        h = self.hist[(t, year, s, part)]
                        np.add.at(h[1], b[y == 1], 1)
                        np.add.at(h[0], b[y == 0], 1)
                        if part == "test":
                            cand = pd.DataFrame({"score": np.nan_to_num(v, posinf=1e12), "y": y})
                            both = pd.concat([self.top.get((t, year, s)), cand.nlargest(100, "score")])
                            self.top[(t, year, s)] = both.nlargest(100, "score")
                    if part == "test":
                        cb = np.clip((scores["model"] * CAL_BINS).astype(int), 0, CAL_BINS - 1)
                        c = self.cal[(t, year)]
                        np.add.at(c[0], cb, 1)
                        np.add.at(c[1], cb, scores["model"])
                        np.add.at(c[2], cb, y)

                # score history of the pairs labelled in this test year (for lead times)
                ev_y = ev[ev["label_month"].dt.year == year]
                if len(ev_y):
                    h = df.merge(ev_y, on=KEYS)
                    gap = months_between(h["label_month"], h["month"])
                    h = h[(gap >= 1) & (gap <= config.LEAD_LOOKBACK_MONTHS) & (h["a"] >= MIN_ROW_CASES)]
                    if len(h):
                        self.history.append(pd.DataFrame({
                            "target": t, "test_year": year,
                            **{k: h[k].to_numpy() for k in KEYS + ["month", "label_month"]},
                            "model": model.predict(h[self.feats]),
                            "prr_lo": h["prr_lo"].to_numpy(), "ror_lo": h["ror_lo"].to_numpy()}))

    # -------------------------------------------------------------------
    def results(self) -> dict[str, pd.DataFrame]:
        hist_df = pd.concat(self.history, ignore_index=True) if self.history else pd.DataFrame()
        auprc, leads, cal = [], [], []
        for t in self.targets:
            reg = t.replace("y_label_", "")
            for year in config.TEST_YEARS:
                if (t, year) not in self.models:
                    continue
                ev = self.events[reg]
                ev = ev[(ev["label_month"].dt.year == year) & ev["ingredient"].isin(self.seen)]
                for s in SCORES:
                    te, ca = self.hist.get((t, year, s, "test")), self.hist.get((t, year, s, "calib"))
                    if te is None or te[1].sum() == 0:
                        continue
                    top = self.top.get((t, year, s))
                    auprc.append({"level": self.level, "target": t, "test_year": year, "score": s,
                                  "rows": int(te.sum()), "positives": int(te[1].sum()),
                                  "base_rate": te[1].sum() / te.sum(),
                                  "auprc": auprc_from_hist(te[1], te[0]),
                                  "precision_at_100": top["y"].mean() if top is not None else np.nan})
                    for p in PRECISION_TARGETS:
                        cut = cutoff_from_hist(ca[1], ca[0], p) if ca is not None else None
                        row = {"level": self.level, "target": t, "test_year": year, "score": s,
                               "target_precision": p, "cutoff": cut, "label_changes": len(ev)}
                        if cut is not None:
                            lo = int(np.searchsorted([_bin_lower_edge(b) for b in range(N_BINS)], cut))
                            n_warn = te[:, lo:].sum()
                            hh = hist_df[(hist_df["target"] == t) & (hist_df["test_year"] == year)] \
                                if len(hist_df) else hist_df
                            flagged = hh[hh[s] >= cut] if len(hh) else hh
                            if len(flagged):
                                gap = months_between(flagged["label_month"], flagged["month"])
                                first = flagged.assign(lead=gap).groupby(KEYS + ["label_month"])["lead"].max()
                                lt = ev.merge(first.rename("lead").reset_index(),
                                              on=KEYS + ["label_month"], how="left")["lead"]
                            else:
                                lt = pd.Series(np.nan, index=range(len(ev)))
                            row.update({"warnings": int(n_warn),
                                        "test_precision": te[1][lo:].sum() / n_warn if n_warn else np.nan,
                                        "catch_rate": lt.notna().mean() if len(ev) else np.nan,
                                        "median_lead_months": lt.median()})
                        leads.append(row)
                c = self.cal[(t, year)]
                for b in range(CAL_BINS):
                    if c[0, b]:
                        cal.append({"target": t, "test_year": year, "bin": b, "n": c[0, b],
                                    "mean_pred": c[1, b] / c[0, b], "observed": c[2, b] / c[0, b]})
        return {"auprc": pd.DataFrame(auprc), "lead_at_precision": pd.DataFrame(leads),
                "calibration": pd.DataFrame(cal), "history": hist_df}


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def summarize(res: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    a = res["auprc"]
    auprc_sum = (a.groupby(["target", "score"], as_index=False)
                 [["auprc", "precision_at_100", "base_rate"]].mean()) if len(a) else a
    l = res["lead_at_precision"]
    lead_sum = pd.DataFrame()
    if len(l):
        # pool label changes over test years: weighted catch rate, mean of yearly median leads
        l = l.assign(caught=l["catch_rate"] * l["label_changes"])
        lead_sum = (l.groupby(["target", "score", "target_precision"], as_index=False)
                    .agg(label_changes=("label_changes", "sum"), caught=("caught", "sum"),
                         test_precision=("test_precision", "mean"),
                         median_lead_months=("median_lead_months", "mean"),
                         warnings=("warnings", "sum")))
        lead_sum["catch_rate"] = lead_sum["caught"] / lead_sum["label_changes"].replace(0, np.nan)
        lead_sum = lead_sum.drop(columns="caught")
    return auprc_sum, lead_sum


def plot_lead_vs_precision(lead_sum: pd.DataFrame, path) -> None:
    targets = list(lead_sum["target"].unique())
    fig, axes = plt.subplots(2, len(targets), figsize=(5.5 * len(targets), 7), squeeze=False)
    for j, t in enumerate(targets):
        for s, g in lead_sum[lead_sum["target"] == t].groupby("score"):
            g = g.sort_values("target_precision")
            style = dict(marker="o", lw=2.5 if s == "model" else 1.5, ls="-" if s == "model" else "--")
            axes[0, j].plot(g["test_precision"], g["catch_rate"], label=s, **style)
            axes[1, j].plot(g["test_precision"], g["median_lead_months"], label=s, **style)
        axes[0, j].set_title(t.replace("y_label_", "") + " label changes")
        axes[0, j].set_ylabel("Share of label changes warned about")
        axes[1, j].set_ylabel("Median months of warning")
        for ax in axes[:, j]:
            ax.set_xlabel("Warning precision on test years")
            ax.grid(alpha=0.3)
            ax.legend()
    fig.suptitle("Model vs. baselines: cutoffs picked on calib years, judged on test years")
    for ax in axes.ravel():
        ax.set_xscale("log")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_calibration(cal: pd.DataFrame, path) -> None:
    fig, ax = plt.subplots(figsize=(5, 5))
    for t, g in cal.groupby("target"):
        g = g.groupby("bin").apply(lambda d: pd.Series({
            "mean_pred": np.average(d["mean_pred"], weights=d["n"]),
            "observed": np.average(d["observed"], weights=d["n"])}), include_groups=False)
        ax.plot(g["mean_pred"], g["observed"], marker="o", label=t)
    ax.plot([0, 1], [0, 1], ls=":", color="gray")
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed rate")
    ax.set_title("Calibration on test years")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_importance(imp: pd.DataFrame, path) -> pd.DataFrame:
    s = (imp.groupby("feature")["gain"].mean() / imp.groupby("feature")["gain"].mean().sum()) \
        .sort_values().rename("share_of_gain").reset_index()
    fig, ax = plt.subplots(figsize=(6, 7))
    ax.barh(s["feature"], s["share_of_gain"])
    ax.set_xlabel("Share of total split gain (mean over models)")
    ax.set_title("What the model relies on")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return s.sort_values("share_of_gain", ascending=False)


def plot_examples(res: dict, lead_rows: pd.DataFrame, out_dir, n: int = 3) -> list[str]:
    """Label changes where the model warned earliest relative to prr_lo, at the headline precision."""
    h, lr = res["history"], lead_rows
    if h.empty or lr.empty:
        return []
    t = "y_label_ANY" if "y_label_ANY" in set(h["target"]) else h["target"].iloc[0]
    cuts = lr[(lr["target"] == t) & (lr["target_precision"] == HEADLINE_PRECISION)].set_index(["test_year", "score"])["cutoff"]
    h = h[h["target"] == t]
    rows = []
    for (ing, ev, lm, yr), g in h.groupby(["ingredient", "event", "label_month", "test_year"]):
        lead = {}
        for s in ("model", "prr_lo"):
            c = cuts.get((yr, s))
            hit = g[g[s] >= c] if c is not None and pd.notna(c) else g.iloc[0:0]
            lead[s] = months_between(hit["label_month"], hit["month"]).max() if len(hit) else 0
        rows.append((ing, ev, lm, yr, lead["model"] - lead["prr_lo"], lead["model"]))
    best = sorted([r for r in rows if r[5] > 0], key=lambda r: (-r[4], -r[5]))[:n]
    names = []
    for ing, ev, lm, yr, _, _ in best:
        g = h[(h["ingredient"] == ing) & (h["event"] == ev) & (h["label_month"] == lm)].sort_values("month")
        fig, ax1 = plt.subplots(figsize=(8, 4))
        ax1.plot(g["month"], g["model"], color="C0", lw=2, label="model probability")
        c = cuts.get((yr, "model"))
        if c is not None and pd.notna(c):
            ax1.axhline(c, color="C0", ls=":", label=f"model cutoff ({HEADLINE_PRECISION:.0%} precision)")
        ax1.set_ylabel("Model probability")
        ax2 = ax1.twinx()
        ax2.plot(g["month"], g["prr_lo"], color="C1", lw=1.5, ls="--", label="PRR lower bound")
        c = cuts.get((yr, "prr_lo"))
        if c is not None and pd.notna(c):
            ax2.axhline(c, color="C1", ls=":", label=f"PRR cutoff ({HEADLINE_PRECISION:.0%} precision)")
        ax2.set_ylabel("PRR lower bound")
        ax1.axvline(lm, color="red", ls="--", label="label change")
        lines = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
        labels = ax1.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
        ax1.legend(lines, labels, fontsize=7, loc="upper left")
        ax1.set_title(f"{str(ing).title()} and {str(ev).lower()}")
        ax1.grid(alpha=0.3)
        fig.tight_layout()
        name = f"example_{str(ing).split()[0].lower()}_{len(names) + 1}.png"
        fig.savefig(out_dir / name, dpi=150)
        plt.close(fig)
        names.append(name)
    return names


def write_report(out, res, auprc_sum, lead_sum, imp_sum, examples, sample_info) -> None:
    def md(df, n=60):
        return df.head(n).to_markdown(index=False, floatfmt=".3g") + "\n" if df is not None and len(df) \
            else "_no rows_\n"
    head = lead_sum[lead_sum["target_precision"] == HEADLINE_PRECISION] if len(lead_sum) else lead_sum
    lines = [
        "# Main model: gradient boosted trees vs. PRR/ROR\n",
        f"Training sample: {sample_info}\n",
        "## Ranking quality on test years (mean over 2018-2022)\n", md(auprc_sum),
        f"## Lead time at {HEADLINE_PRECISION:.0%} target precision (cutoff picked on calib year)\n", md(head),
        "## Lead time vs. precision\n", "![lead vs precision](lead_vs_precision.png)\n",
        md(lead_sum),
        "## Calibration\n", "![calibration](calibration.png)\n",
        "## Feature importance\n", "![importance](feature_importance.png)\n", md(imp_sum, 15),
        "## AUPRC by test year\n", md(res["auprc"]),
    ]
    for e in examples:
        lines += [f"![{e}]({e})\n"]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Driver (works on real DuckDB data or an in-memory frame for tests)
# ---------------------------------------------------------------------------
def run(groups, key_levels, level, targets, neg_rate, out) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    print("Pass 1: building the training sample...")
    sample, feats = collect_sample(groups, key_levels, level, targets, neg_rate)
    print("Training one model per target and test year...")
    models, imp = train_models(sample, feats)
    if not models:
        raise SystemExit("No models trained (not enough positives).")
    print("Pass 2: scoring calib and test years...")
    scorer = Scorer(models, key_levels, level, targets, feats)
    for i, pm in enumerate(groups()):
        scorer.add(pm)
        print(f"  pass 2: group {i + 1} done")
    res = scorer.results()

    auprc_sum, lead_sum = summarize(res)
    for k in ("auprc", "lead_at_precision", "calibration"):
        res[k].to_csv(out / f"{k}.csv", index=False)
    auprc_sum.to_csv(out / "auprc_summary.csv", index=False)
    lead_sum.to_csv(out / "lead_summary.csv", index=False)
    imp_sum = plot_importance(imp, out / "feature_importance.png") if len(imp) else pd.DataFrame()
    imp_sum.to_csv(out / "feature_importance.csv", index=False)
    if len(lead_sum):
        plot_lead_vs_precision(lead_sum, out / "lead_vs_precision.png")
    if len(res["calibration"]):
        plot_calibration(res["calibration"], out / "calibration.png")
    examples = plot_examples(res, res["lead_at_precision"], out)
    info = ", ".join(f"{t}: {len(s):,} rows / {int(s['y'].sum()):,} positives" for t, s in sample.items())
    write_report(out, res, auprc_sum, lead_sum, imp_sum, examples, info)
    print(auprc_sum.to_string(index=False))
    print(f"Model report written to {out}")
    return {**res, "auprc_summary": auprc_sum, "lead_summary": lead_sum, "models": models}


def main():
    import duckdb

    from src.milestone_report import ingredient_groups
    from src.pair_counts import load_pair_month

    p = argparse.ArgumentParser()
    p.add_argument("--level", default="PT", choices=config.LEVELS)
    p.add_argument("--targets", nargs="+", default=DEFAULT_TARGETS)
    p.add_argument("--neg-rate", type=float, default=NEG_RATE)
    p.add_argument("--quick", action="store_true", help="only the first 3 drug groups")
    args = p.parse_args()

    key_levels = pd.read_csv(LEVELS_FILE, parse_dates=["label_month"])
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    con.execute(f"SET memory_limit = '{config.DUCKDB_MEMORY_LIMIT}'")
    con.execute(f"SET threads = {config.DUCKDB_THREADS}")
    con.register("want_df", pd.DataFrame({"ingredient": sorted(key_levels["ingredient"].unique())}))
    sizes = con.execute("""
        SELECT ingredient, COUNT(*) AS n FROM pair_month_full
        WHERE level = ? AND ingredient IN (SELECT ingredient FROM want_df)
        GROUP BY 1""", [args.level]).df().set_index("ingredient")["n"]
    groups_list = ingredient_groups(sizes, config.REPORT_CHUNK_ROWS)
    if args.quick:
        groups_list = groups_list[:3]
    print(f"Level {args.level}: {sizes.sum():,} rows for {len(sizes):,} drugs, {len(groups_list)} groups")

    def groups():
        for g in groups_list:
            yield load_pair_month(args.level, ingredients=g, con=con)

    out = MODEL_OUT / ("quick" if args.quick else args.level)
    run(groups, key_levels, args.level, args.targets, args.neg_rate, out)
    con.close()


if __name__ == "__main__":
    main()
