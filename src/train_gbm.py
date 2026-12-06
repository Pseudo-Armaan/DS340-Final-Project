"""
Step 13: the learned models, compared head to head with the PRR/ROR baselines.

Question (same as the baselines): for drug D and side effect E at month m, will the
regulator add E to D's label in months m+1 .. m+12?

Models (all scored by the same Scorer below, on the same rows, cutoffs and metrics):
    gbm         LightGBM on each row's features (+ the GNN family score, if built)
    gbm_no_gnn  the same without the GNN family score (ablation; only with --family)
    hazard      discrete-time survival model: LightGBM on (row, month k) periods,
                h_k = P(label in month m+k | not labelled by m+k-1, features at m);
                12-month risk = 1 - prod_k (1 - h_k). Periods after the split's last
                known label month (or Dec 2023) are censored: they are simply not used.
    lstm        GRU on the pair's last 24 months, pretrained on y_signal (src/train_lstm.py)
    lstm_nopre  the same GRU trained on y_label only

Inputs at month m use only reports received by m (pair_month_full is already built
that way). Features are the pair's current 2x2 counts and scores PLUS how they have
been moving: growth over 1/3/6/12 months, change in PRR, share of serious and doctor
reports, how long the pair and the drug have existed, how long it has been a signal.

Same rolling "time travel" splits as the baselines (src/splits.py). For each test year Y:
    fit rows    = FIT drugs,   months 2015-01 .. Dec Y-2   (train the models)
    calib rows  = CALIB drugs, the 12 months of Y-2        (early stopping + pick the cutoff)
    test rows   = ALL drugs,   months of year Y            (score it, report it)
Drugs are split once, by a fixed hash of the ingredient name (CALIB_DRUG_SHARE of them
are calib drugs). A label change belongs to one drug, so fit and calib never share one:
early stopping and the cutoffs are judged on label changes the models have never seen.
(Splitting fit / calib by time instead puts a Y-2 label change in both, and purging
those pairs leaves test year 2018 with no fit positives at all.) Year Y-1 stays unused,
as for the baselines, because its 12-month answers reach into Y.
Every score (each model, prr_lo, ror_lo) gets its warning cutoff picked on the SAME
calib rows and is judged on the SAME test rows, so the comparison is fair.

Survival model and censoring: everything known on Jan 1 of Y is the label changes up to
Dec Y-1. The hazard model can use that: it also fits on the fit drugs' rows of Y-1, whose
periods after Dec Y-1 are censored (left out). The other models need full 12-month
answers, so they stop at Dec Y-2.

Leakage guard: pair_month_full keeps a pair only if it EVER reaches 3 cases, so a row
with a = 1 secretly tells you the pair will grow. We only train and evaluate on rows
that already have >= 3 cases at month m (when existence is known at m). Features can
still look back at earlier months of the pair.

Memory: like the milestone report, everything runs one group of drugs at a time.
  pass 1: build features, keep every positive row + one shared random sample of negatives
          (weighted back up) -> train one model of each kind per (target, test year)
  pass 2: score calib rows (calib drugs, Y-2) -> score histograms -> one cutoff per
          precision target
  pass 3: score test rows -> histograms (exact AUPRC), calibration bins, warning onsets
          and false alarms per drug-year (alarm_onsets, as for the baselines), and
          per-label-change score histories (sustained lead times)

Outputs (results/model/<level>/):
    auprc.csv, auprc_summary.csv         ranking quality, models vs. baselines
    lead_at_precision.csv, lead_summary.csv
                                         catch rate, lead, false alarms at fixed precision
    calibration.csv, calibration.png     does "30%" mean 30%?
    feature_importance.csv/.png          (gbm)
    lead_vs_precision.png                the headline plot
    example_*.png                        demo: score over time vs. the real label change
    README.md

Usage:
    python -m src.gnn_family                                     # optional: family scores
    python -m src.train_gbm --level PT --models gbm hazard lstm lstm_nopre --family
    python -m src.train_gbm --quick                              # first 3 drug groups only
"""

import argparse
import hashlib
from collections import defaultdict

import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import config
from src import train_lstm as tl
from src.evaluate_baselines import alarm_onsets, sustained_lead
from src.signals import add_disproportionality
from src.streaming_eval import _bin, _bin_lower_edge, auprc_from_hist, cutoff_from_hist, N_BINS
from src.targets import add_label_targets, add_signal_target, months_between

KEYS = ["ingredient", "level", "event"]
MODEL_OUT = config.OUT / "model"
LEVELS_FILE = config.DATA / "answer_key_levels.csv"

DEFAULT_TARGETS = ["y_label_ANY", "y_label_FDA", "y_label_EMA"]
MODEL_CHOICES = ["gbm", "gbm_no_gnn", "hazard", "lstm", "lstm_nopre"]
DEFAULT_MODELS = ["gbm"]
BASELINES = ["prr_lo", "ror_lo"]
# Points on the lead-vs-precision curve. On real FAERS, label changes are so rare (base rate
# ~0.05%) that no baseline ever reaches 50% precision, so the curve has to start low.
PRECISION_TARGETS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5]
HEADLINE_PRECISION = 0.05    # the precision used for the headline table and the example plots
NEG_RATE = 0.01          # share of negative rows kept for training (positives: all kept)
SIGNAL_POS_RATE = 0.25   # share of y_signal positives kept for LSTM pretraining
MIN_ROW_CASES = config.MIN_PAIR_CASES                  # see "Leakage guard" above
CAL_BINS = 10
MIN_FIT_POSITIVES = 50   # fewer than this and trees just memorise noise: skip that test year
CALIB_DRUG_SHARE = 0.25  # share of drugs held out to pick cutoffs (and stop training early)
HORIZON = config.HORIZON_MONTHS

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
    # Drug start = first month any of its pairs had >= 3 cases. (The first row of any pair would
    # look ahead: pair_month_full only keeps pairs that reach 3 cases some day, maybe later.)
    first_drug = df["month"].where(df["a"] >= MIN_ROW_CASES).groupby(df["ingredient"]).transform("min")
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

    # --- signal history (a pair's missing months have 0 cases, so they are never signals) ---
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


def prepare(pm: pd.DataFrame, key_levels: pd.DataFrame, level: str, family=None,
            signal: bool = False) -> tuple[pd.DataFrame, list[str]]:
    """Features + targets for one group. Rows stay sorted by pair, then month (the LSTM relies on it)."""
    pm = pm[pm["level"] == level].reset_index(drop=True)
    df = add_disproportionality(pm)
    df, feats = add_features(df)
    if family is not None:
        df["gnn_score"] = family(df)
        feats = feats + ["gnn_score"]
    if signal:
        df = add_signal_target(df)
    df = add_label_targets(df, key_levels[key_levels["level"] == level])
    return df.sort_values(KEYS + ["month"]).reset_index(drop=True), feats


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------
def windows(year: int) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """Inclusive month ranges for fit / calib / test (fit and calib also differ by drug)."""
    train_end = pd.Timestamp(year, 1, 1) - pd.DateOffset(months=HORIZON + 1)                 # Dec Y-2
    return {"fit": (pd.Timestamp(config.FIRST_PREDICTION_MONTH), train_end),
            "hazard_fit": (pd.Timestamp(config.FIRST_PREDICTION_MONTH), known_until(year)),
            "calib": (train_end - pd.DateOffset(months=11), train_end),                      # Jan-Dec Y-2
            "test": (pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 1))}


def known_until(year: int) -> pd.Timestamp:
    """Last month of label changes known when test year Y starts (survival censoring)."""
    return min(pd.Timestamp(year - 1, 12, 1), pd.Timestamp(config.LABEL_END_YEAR, 12, 1))


def is_calib_drug(ingredient: pd.Series) -> np.ndarray:
    """Fixed split of drugs: the same drug is a calib drug in every run and every split."""
    def h(s):
        return int(hashlib.md5(f"{config.RANDOM_SEED}:{s}".encode()).hexdigest()[:8], 16) / 16 ** 8
    u = {s: h(s) < CALIB_DRUG_SHARE for s in pd.unique(ingredient)}
    return ingredient.map(u).to_numpy(dtype=bool)


def in_window(month: pd.Series, w) -> pd.Series:
    return (month >= w[0]) & (month <= w[1])


def usable(df: pd.DataFrame, target: str) -> pd.Series:
    return df[target].notna() & (df["a"] >= MIN_ROW_CASES)


def _reg(target: str) -> str:
    return target.replace("y_label_", "")


def _month_index(m: pd.Series) -> np.ndarray:
    return (m.dt.year * 12 + m.dt.month).to_numpy()


# ---------------------------------------------------------------------------
# Model adapters: predict(sub, df, pos, ctx) -> probability for the rows `sub`
# (= df rows at positions `pos`; ctx is a per-group cache)
# ---------------------------------------------------------------------------
class GBMModel:
    def __init__(self, booster, feats):
        self.booster, self.feats = booster, feats

    def predict(self, sub, df, pos, ctx):
        return self.booster.predict(sub[self.feats])


class HazardModel:
    def __init__(self, booster, feats):
        self.booster, self.feats = booster, feats

    def predict(self, sub, df, pos, ctx):
        X = sub[self.feats].to_numpy(dtype=np.float32)
        survive = np.ones(len(sub))
        for k in range(1, HORIZON + 1):
            h = self.booster.predict(np.column_stack([X, np.full(len(X), k, dtype=np.float32)]))
            survive *= 1.0 - h
        return 1.0 - survive


def expand_periods(s: pd.DataFrame, feats: list[str], censor: pd.Timestamp) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Person-period rows for the hazard model. s: sample rows with month, gap, y, w.

    Row at month m with its label change `gap` months later gives periods k = 1 .. min(gap, 12),
    the last one a 1; without a label change in the 12 months, periods 1 .. 12, all 0.
    Periods ending after `censor` (labels not known yet) are left out: censored.
    """
    X = s[feats].to_numpy(dtype=np.float32)
    gap = s["gap"].to_numpy()
    mi = _month_index(s["month"])
    ci = censor.year * 12 + censor.month
    xs, ys, ws = [], [], []
    for k in range(1, HORIZON + 1):
        ok = ~(gap < k) & (mi + k <= ci)
        if not ok.any():
            continue
        xs.append(np.column_stack([X[ok], np.full(ok.sum(), k, dtype=np.float32)]))
        ys.append((gap[ok] == k).astype(int))
        ws.append(s["w"].to_numpy()[ok])
    if not xs:
        return np.zeros((0, len(feats) + 1), np.float32), np.zeros(0), np.zeros(0)
    return np.vstack(xs), np.concatenate(ys), np.concatenate(ws)


def _fit_lgb(X, y, w, Xc, yc, wc, names):
    dfit = lgb.Dataset(X, y, weight=w, feature_name=names)
    kw = {}
    if yc is not None and yc.sum() >= 5:
        dcal = lgb.Dataset(Xc, yc, weight=wc, reference=dfit, feature_name=names)
        kw = dict(valid_sets=[dcal], callbacks=[lgb.early_stopping(EARLY_STOP, verbose=False)])
    # Early stopping on weighted log-loss: average precision over a few dozen calib pairs
    # (with negatives weighted 1 / neg_rate) jumps around and stopped after 1-14 trees.
    params = {**LGB_PARAMS, "metric": "binary_logloss"}
    return lgb.train(params, dfit, num_boost_round=MAX_ROUNDS if kw else 300, **kw)


# ---------------------------------------------------------------------------
# Pass 1: training sample -> models
# ---------------------------------------------------------------------------
def collect_sample(groups, key_levels, level, targets, neg_rate, family=None, models=DEFAULT_MODELS):
    """One shared sample of rows for every target (and y_signal when an LSTM is pretrained).

    Each row gets one random draw r. For target t it is in t's sample if it is a positive, or
    a negative with r < neg_rate (weight 1 / neg_rate). Rows kept only for another target are
    not in t's sample, so every target's sample is an unbiased weighted sample.
    """
    need_seq = any(m.startswith("lstm") for m in models)
    need_signal = "lstm" in models
    last_fit = max(windows(y)["fit"][1] for y in config.TEST_YEARS)
    last_train = max(windows(y)["hazard_fit"][1] for y in config.TEST_YEARS) if "hazard" in models \
        else last_fit
    parts, seqs, feats = [], [], None
    for i, pm in enumerate(groups()):
        df, feats = prepare(pm, key_levels, level, family=family, signal=need_signal)
        rng = np.random.default_rng(config.RANDOM_SEED + i)
        r, r2 = rng.random(len(df)), rng.random(len(df))
        base = ((df["a"] >= MIN_ROW_CASES) & (df["month"] <= last_train)).to_numpy()
        keep = np.zeros(len(df), bool)
        tcols = [t for t in targets if t in df]
        for t in tcols:
            y = df[t].to_numpy()
            keep |= base & ((y == 1) | ((y == 0) & (r < neg_rate)))
        cols = KEYS + ["month"] + feats + tcols + [f"label_month_{_reg(t)}" for t in tcols]
        if need_signal:
            ys = df["y_signal"].to_numpy()
            sig = base & (df["month"] <= last_fit).to_numpy() & \
                ((ys == 1) & (r2 < SIGNAL_POS_RATE) | (ys == 0) & (r < neg_rate))
            keep |= sig
            cols += ["y_signal"]
        d = df.loc[keep, cols].assign(_r=r[keep], _r2=r2[keep],
                                      _calib=is_calib_drug(df.loc[keep, "ingredient"]))
        parts.append(d)
        if need_seq:
            X, pair = tl.raw_matrix(df, tl.seq_feats(feats))
            seqs.append(tl.windows_of(X, pair, np.flatnonzero(keep)).astype(np.float16))
        print(f"  pass 1: group {i + 1} done ({keep.sum():,} rows kept)")
    U = pd.concat(parts, ignore_index=True)
    S = np.concatenate(seqs) if need_seq else None
    for t in targets:
        if t in U:
            print(f"  {t}: {int((U[t] == 1).sum()):,} positive rows in the training sample")
    return U, S, feats


def target_sample(U: pd.DataFrame, t: str, neg_rate: float, censor: pd.Timestamp | None = None) -> pd.DataFrame:
    """Rows of U in target t's sample, with y, w, gap (months to the label change), _ix (row of U).

    With `censor`, a row counts as positive only if its label change is known by then
    (gap <= 12 and month + gap <= censor); every other row is a negative and is in the
    sample only if its draw r < neg_rate. So the sample never depends on labels after
    `censor`, and the weights stay right.
    """
    gap = months_between(U[f"label_month_{_reg(t)}"], U["month"])
    y = U[t]
    if censor is not None:
        known = _month_index(U["month"]) + gap.to_numpy() <= censor.year * 12 + censor.month
        y = y.where(~((y == 1) & ~known), 0.0)
    m = (y == 1) | ((y == 0) & (U["_r"] < neg_rate))
    s = U.loc[m].assign(y=y[m].astype(int), _ix=np.flatnonzero(m.to_numpy()), gap=gap[m])
    s["w"] = np.where(s["y"] == 1, 1.0, 1.0 / neg_rate)
    return s


def train_models(U, S, feats, targets, neg_rate, models=DEFAULT_MODELS):
    """Returns ({(target, year): {name: adapter}}, feature importance)."""
    out, imp = defaultdict(dict), []
    has_gnn = "gnn_score" in feats
    names = [m for m in models if m != "gbm_no_gnn" or has_gnn]
    scaler, pretrained = None, {}
    if S is not None:
        first = windows(min(config.TEST_YEARS))["fit"]
        rows = in_window(U["month"], first).to_numpy() & ~U["_calib"].to_numpy()
        f = S.shape[2] - 1
        scaler = tl.Scaler(S[rows, -1, :f].astype(np.float32))      # current month of each row
        sfeats = tl.seq_feats(feats)
    if "lstm" in names:
        for year in config.TEST_YEARS:
            w = windows(year)
            m = (U["y_signal"].notna() & in_window(U["month"], w["fit"])).to_numpy() & ~U["_calib"].to_numpy()
            ys = U["y_signal"].to_numpy()[m]
            r, r2 = U["_r"].to_numpy()[m], U["_r2"].to_numpy()[m]
            # same draws as in collect_sample, so this is an unbiased weighted sample
            ok = ((ys == 1) & (r2 < SIGNAL_POS_RATE)) | ((ys == 0) & (r < neg_rate))
            ix = np.flatnonzero(m)[ok]
            ys = ys[ok]
            ws = np.where(ys == 1, 1.0 / SIGNAL_POS_RATE, 1.0 / neg_rate)
            pretrained[year] = tl.pretrain(scaler.windows(S[ix]), ys.astype(int), ws)
            print(f"  lstm pretraining {year}: {len(ys):,} y_signal rows, {int(ys.sum()):,} positives")

    for t in targets:
        if t not in U:
            continue
        s = target_sample(U, t, neg_rate)
        for year in config.TEST_YEARS:
            w = windows(year)
            fit = s[in_window(s["month"], w["fit"]) & ~s["_calib"]]
            cal = s[in_window(s["month"], w["calib"]) & s["_calib"]]
            print(f"  {t} {year}: fit {int(fit['y'].sum()):,} positive rows, "
                  f"calib {int(cal['y'].sum()):,} positive rows")
            if fit["y"].sum() < MIN_FIT_POSITIVES:
                print(f"  {t} {year}: only {int(fit['y'].sum())} positives to fit on "
                      f"(< {MIN_FIT_POSITIVES}), skipping this test year")
                continue
            for name in names:
                if name in ("gbm", "gbm_no_gnn"):
                    fs = feats if name == "gbm" else [x for x in feats if x != "gnn_score"]
                    b = _fit_lgb(fit[fs], fit["y"], fit["w"], cal[fs], cal["y"], cal["w"], fs)
                    out[(t, year)][name] = GBMModel(b, fs)
                    imp.append(pd.DataFrame({"model": name, "target": t, "test_year": year,
                                             "feature": fs, "gain": b.feature_importance("gain")}))
                    info = f"{b.best_iteration or b.current_iteration()} trees"
                elif name == "hazard":
                    cens = known_until(year)
                    sh = target_sample(U, t, neg_rate, censor=cens)
                    fit_h = sh[in_window(sh["month"], w["hazard_fit"]) & ~sh["_calib"]]
                    Xf, yf, wf = expand_periods(fit_h, feats, cens)
                    Xc, yc, wc = expand_periods(cal, feats, cens)
                    fs = feats + ["horizon_k"]
                    b = _fit_lgb(Xf, yf, wf, Xc, yc, wc, fs)
                    out[(t, year)][name] = HazardModel(b, feats)
                    imp.append(pd.DataFrame({"model": name, "target": t, "test_year": year,
                                             "feature": fs, "gain": b.feature_importance("gain")}))
                    info = f"{len(yf):,} periods, {b.best_iteration or b.current_iteration()} trees"
                else:                                    # lstm / lstm_nopre
                    def arr(d):
                        return scaler.windows(S[d["_ix"].to_numpy()]), d["y"].to_numpy(), d["w"].to_numpy()
                    net = tl.finetune(arr(fit), arr(cal) if len(cal) else None,
                                      pretrained.get(year) if name == "lstm" else None)
                    out[(t, year)][name] = tl.LSTMModel(net, scaler, sfeats)
                    info = "GRU" + (" (pretrained on y_signal)" if name == "lstm" else "")
                print(f"  {t} {year} {name}: fit on {int(fit['y'].sum()):,} positives, {info}")
    return dict(out), (pd.concat(imp, ignore_index=True) if imp else pd.DataFrame())


# ---------------------------------------------------------------------------
# Passes 2 and 3: score and accumulate
# ---------------------------------------------------------------------------
class Scorer:
    def __init__(self, models, key_levels, level, targets, feats, family=None):
        self.models, self.feats, self.level, self.key_levels = models, feats, level, key_levels
        self.family = family
        kl = key_levels[key_levels["level"] == level].copy()
        kl["label_month"] = pd.to_datetime(kl["label_month"])
        self.events = {"ANY": kl.groupby(KEYS, as_index=False)["label_month"].min()}
        for r, g in kl.groupby("regulator"):
            self.events[r] = g[KEYS + ["label_month"]].drop_duplicates()
        self.targets = [t for t in targets if any(k[0] == t for k in models)]
        self.names = [m for m in MODEL_CHOICES if any(m in v for v in models.values())]
        self.scores = self.names + BASELINES
        self.hist = defaultdict(lambda: np.zeros((2, N_BINS)))      # (t, year, score, part)
        self.top = {}
        self.cal = defaultdict(lambda: np.zeros((3, CAL_BINS)))      # (t, year, model) -> n, sum_p, sum_y
        self.history = []                                            # score history before each test label change
        self.seen = set()
        self.cuts = {}                                               # (t, year, score, precision) -> cutoff
        self.onsets = defaultdict(lambda: [0, 0])                    # same key -> [onsets, true onsets]
        self.test_drugs = defaultdict(set)                           # (t, year) -> drugs with usable test rows

    def _scores(self, models: dict, sub: pd.DataFrame, df: pd.DataFrame, pos: np.ndarray, ctx: dict):
        out = {name: m.predict(sub, df, pos, ctx) for name, m in models.items()}
        out.update({b: sub[b].to_numpy() for b in BASELINES})
        return out

    def set_cutoffs(self) -> None:
        """After the calib pass: one cutoff per (target, year, score, precision), calib rows only."""
        for (t, year, s, part), h in self.hist.items():
            if part == "calib":
                for p in PRECISION_TARGETS:
                    self.cuts[(t, year, s, p)] = cutoff_from_hist(h[1], h[0], p)

    def add(self, pm: pd.DataFrame, part: str) -> None:
        """part = "calib" (score histograms for the cutoffs) or "test" (needs set_cutoffs first)."""
        df, _ = prepare(pm, self.key_levels, self.level, family=self.family)
        ctx = {}
        self.seen |= set(df["ingredient"])
        # calib rows come from calib drugs only (for every score, baselines included)
        drug_ok = is_calib_drug(df["ingredient"]) if part == "calib" else np.ones(len(df), bool)
        for t in self.targets:
            ev = self.events[_reg(t)]
            ev = ev[ev["ingredient"].isin(df["ingredient"])]
            for year in config.TEST_YEARS:
                models = self.models.get((t, year))
                if not models:
                    continue
                w = windows(year)
                # On test, also score the month before the window: a warning already on in
                # Dec Y-1 is not a new onset in Jan Y.
                lo = w[part][0] - pd.DateOffset(months=1 if part == "test" else 0)
                rows = ((df["a"] >= MIN_ROW_CASES) & in_window(df["month"], (lo, w[part][1]))).to_numpy() & drug_ok
                if rows.any():
                    pos = np.flatnonzero(rows)
                    sub = df.iloc[pos]
                    keep = (usable(sub, t) & in_window(sub["month"], w[part])).to_numpy()
                    scores = self._scores(models, sub, df, pos, ctx)
                    y = sub[t].to_numpy()[keep].astype(int)
                    for s, v in scores.items():
                        vk = v[keep]
                        b = _bin(pd.Series(vk))
                        h = self.hist[(t, year, s, part)]
                        np.add.at(h[1], b[y == 1], 1)
                        np.add.at(h[0], b[y == 0], 1)
                        if part != "test":
                            continue
                        cand = pd.DataFrame({"score": np.nan_to_num(vk, posinf=1e12), "y": y})
                        both = pd.concat([self.top.get((t, year, s)), cand.nlargest(100, "score")])
                        self.top[(t, year, s)] = both.nlargest(100, "score")
                        # warning onsets, counted exactly like the baselines (alarm_onsets)
                        for p in PRECISION_TARGETS:
                            cut = self.cuts.get((t, year, s, p))
                            if cut is None:
                                continue
                            onset = alarm_onsets(sub, pd.Series(v >= cut, index=sub.index)).to_numpy() & keep
                            c = self.onsets[(t, year, s, p)]
                            c[0] += int(onset.sum())
                            c[1] += int((onset & (sub[t].to_numpy() == 1)).sum())
                        if s in models:
                            cb = np.clip((vk * CAL_BINS).astype(int), 0, CAL_BINS - 1)
                            c = self.cal[(t, year, s)]
                            np.add.at(c[0], cb, 1)
                            np.add.at(c[1], cb, vk)
                            np.add.at(c[2], cb, y)
                    if part == "test":
                        self.test_drugs[(t, year)] |= set(sub.loc[keep, "ingredient"])
                if part != "test":
                    continue

                # score history of the pairs labelled in this test year (for lead times)
                ev_y = ev[ev["label_month"].dt.year == year]
                if len(ev_y):
                    h = df.assign(_pos=np.arange(len(df))).merge(ev_y, on=KEYS)
                    gap = months_between(h["label_month"], h["month"])
                    h = h[(gap >= 1) & (gap <= config.LEAD_LOOKBACK_MONTHS) & (h["a"] >= MIN_ROW_CASES)]
                    if len(h):
                        sc = self._scores(models, h, df, h["_pos"].to_numpy(), ctx)
                        self.history.append(pd.DataFrame({
                            "target": t, "test_year": year,
                            **{k: h[k].to_numpy() for k in KEYS + ["month", "label_month"]}, **sc}))

    # -------------------------------------------------------------------
    def results(self) -> dict[str, pd.DataFrame]:
        hist_df = pd.concat(self.history, ignore_index=True) if self.history else pd.DataFrame()
        auprc, leads, cal = [], [], []
        for t in self.targets:
            for year in config.TEST_YEARS:
                if (t, year) not in self.models:
                    continue
                ev = self.events[_reg(t)]
                ev = ev[(ev["label_month"].dt.year == year) & ev["ingredient"].isin(self.seen)]
                for s in self.scores:
                    te = self.hist.get((t, year, s, "test"))
                    if te is None or te[1].sum() == 0:
                        continue
                    top = self.top.get((t, year, s))
                    auprc.append({"level": self.level, "target": t, "test_year": year, "score": s,
                                  "rows": int(te.sum()), "positives": int(te[1].sum()),
                                  "base_rate": te[1].sum() / te.sum(),
                                  "auprc": auprc_from_hist(te[1], te[0]),
                                  "precision_at_100": top["y"].mean() if top is not None else np.nan})
                    for p in PRECISION_TARGETS:
                        cut = self.cuts.get((t, year, s, p))
                        row = {"level": self.level, "target": t, "test_year": year, "score": s,
                               "target_precision": p, "cutoff": cut, "label_changes": len(ev)}
                        if cut is not None:
                            lo = int(np.searchsorted([_bin_lower_edge(b) for b in range(N_BINS)], cut))
                            n_warn = te[:, lo:].sum()
                            hh = hist_df[(hist_df["target"] == t) & (hist_df["test_year"] == year)] \
                                if len(hist_df) else hist_df
                            if len(hh):
                                lt = ev.merge(sustained_lead(hh[hh[s] >= cut]),
                                              on=KEYS + ["label_month"], how="left")["lead"]
                            else:
                                lt = pd.Series(np.nan, index=range(len(ev)))
                            n_on, n_true = self.onsets[(t, year, s, p)]
                            row.update({"warning_months": int(n_warn),
                                        "test_precision": te[1][lo:].sum() / n_warn if n_warn else np.nan,
                                        "onsets": n_on,
                                        "false_alarms_per_drug_year":
                                            (n_on - n_true) / max(1, len(self.test_drugs[(t, year)])),
                                        "catch_rate": lt.notna().mean() if len(ev) else np.nan,
                                        "median_lead_months": lt.median()})
                        leads.append(row)
                for name in self.names:
                    c = self.cal.get((t, year, name))
                    if c is None:
                        continue
                    for b in range(CAL_BINS):
                        if c[0, b]:
                            cal.append({"target": t, "test_year": year, "model": name, "bin": b,
                                        "n": c[0, b], "mean_pred": c[1, b] / c[0, b],
                                        "observed": c[2, b] / c[0, b]})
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
        # Pooled over test years: catch rate and precision. Lead and false alarms: median of
        # the yearly values, with min/max over years as the spread.
        if "warning_months" not in l:
            l = l.assign(warning_months=np.nan, onsets=np.nan, false_alarms_per_drug_year=np.nan,
                         test_precision=np.nan, catch_rate=np.nan, median_lead_months=np.nan)
        l = l.assign(caught=l["catch_rate"] * l["label_changes"],
                     hits=l["test_precision"] * l["warning_months"])
        lead_sum = (l.groupby(["target", "score", "target_precision"], as_index=False)
                    .agg(label_changes=("label_changes", "sum"), caught=("caught", "sum"),
                         hits=("hits", "sum"), warning_months=("warning_months", "sum"),
                         onsets=("onsets", "sum"),
                         median_lead_months=("median_lead_months", "median"),
                         lead_min=("median_lead_months", "min"), lead_max=("median_lead_months", "max"),
                         false_alarms_per_drug_year=("false_alarms_per_drug_year", "median"),
                         fa_min=("false_alarms_per_drug_year", "min"),
                         fa_max=("false_alarms_per_drug_year", "max"),
                         years=("cutoff", "count")))
        lead_sum["catch_rate"] = lead_sum["caught"] / lead_sum["label_changes"].replace(0, np.nan)
        lead_sum["test_precision"] = lead_sum["hits"] / lead_sum["warning_months"].replace(0, np.nan)
        lead_sum = lead_sum.drop(columns=["caught", "hits"])
    return auprc_sum, lead_sum


def _style(s):
    base = s in BASELINES
    return dict(marker="o", lw=1.5 if base else 2.2, ls="--" if base else "-")


def plot_lead_vs_precision(lead_sum: pd.DataFrame, path) -> None:
    targets = list(lead_sum["target"].unique())
    fig, axes = plt.subplots(3, len(targets), figsize=(5.5 * len(targets), 10.5), squeeze=False)
    for j, t in enumerate(targets):
        for s, g in lead_sum[lead_sum["target"] == t].groupby("score", sort=False):
            g = g.sort_values("target_precision")
            axes[0, j].plot(g["test_precision"], g["catch_rate"], label=s, **_style(s))
            axes[1, j].plot(g["test_precision"], g["median_lead_months"], label=s, **_style(s))
            g = g.dropna(subset=["false_alarms_per_drug_year", "median_lead_months"])
            if len(g):    # the headline figure: lead vs. false alarms, spread over test years
                axes[2, j].errorbar(g["false_alarms_per_drug_year"], g["median_lead_months"],
                                    yerr=[g["median_lead_months"] - g["lead_min"],
                                          g["lead_max"] - g["median_lead_months"]],
                                    capsize=3, label=s, **_style(s))
        axes[0, j].set_title(t.replace("y_label_", "") + " label changes")
        axes[0, j].set_ylabel("Share of label changes warned about")
        axes[1, j].set_ylabel("Median sustained lead (months)")
        axes[2, j].set_ylabel("Median sustained lead (months)")
        for ax in axes[:2, j]:
            ax.set_xlabel("Warning precision on test years")
            ax.set_xscale("log")
        axes[2, j].set_xlabel("False alarms per drug-year (median over test years)")
        axes[2, j].set_xscale("symlog", linthresh=0.01)
        for ax in axes[:, j]:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
    fig.suptitle("Models vs. baselines: cutoffs picked on calib years, judged on test years")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_calibration(cal: pd.DataFrame, path) -> None:
    t = "y_label_ANY" if "y_label_ANY" in set(cal["target"]) else cal["target"].iloc[0]
    fig, ax = plt.subplots(figsize=(5, 5))
    for m, g in cal[cal["target"] == t].groupby("model"):
        g = g.groupby("bin").apply(lambda d: pd.Series({
            "mean_pred": np.average(d["mean_pred"], weights=d["n"]),
            "observed": np.average(d["observed"], weights=d["n"])}), include_groups=False)
        ax.plot(g["mean_pred"], g["observed"], marker="o", label=m)
    ax.plot([0, 1], [0, 1], ls=":", color="gray")
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed rate")
    ax.set_title(f"Calibration on test years ({t.replace('y_label_', '')})")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_importance(imp: pd.DataFrame, path) -> pd.DataFrame:
    imp = imp[imp["model"] == ("gbm" if "gbm" in set(imp["model"]) else imp["model"].iloc[0])]
    s = (imp.groupby("feature")["gain"].mean() / imp.groupby("feature")["gain"].mean().sum()) \
        .sort_values().rename("share_of_gain").reset_index()
    fig, ax = plt.subplots(figsize=(6, 7))
    ax.barh(s["feature"], s["share_of_gain"])
    ax.set_xlabel("Share of total split gain (mean over models)")
    ax.set_title("What the tree model relies on")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return s.sort_values("share_of_gain", ascending=False)


def plot_examples(res: dict, lead_rows: pd.DataFrame, out_dir, n: int = 3) -> list[str]:
    """Label changes where the main model warned earliest relative to prr_lo, at the headline precision."""
    h, lr = res["history"], lead_rows
    if h.empty or lr.empty:
        return []
    main = next((m for m in MODEL_CHOICES if m in h), None)
    if main is None:
        return []
    t = "y_label_ANY" if "y_label_ANY" in set(h["target"]) else h["target"].iloc[0]
    cuts = lr[(lr["target"] == t) & (lr["target_precision"] == HEADLINE_PRECISION)].set_index(["test_year", "score"])["cutoff"]
    h = h[h["target"] == t]
    rows = []
    for (ing, ev, lm, yr), g in h.groupby(["ingredient", "event", "label_month", "test_year"]):
        lead = {}
        for s in (main, "prr_lo"):
            c = cuts.get((yr, s))
            hit = g[g[s] >= c] if c is not None and pd.notna(c) else g.iloc[0:0]
            sl = sustained_lead(hit)["lead"] if len(hit) else pd.Series(dtype=float)
            lead[s] = sl.max() if len(sl) else 0
        rows.append((ing, ev, lm, yr, lead[main] - lead["prr_lo"], lead[main]))
    best = sorted([r for r in rows if r[5] > 0], key=lambda r: (-r[4], -r[5]))[:n]
    names = []
    for ing, ev, lm, yr, _, _ in best:
        g = h[(h["ingredient"] == ing) & (h["event"] == ev) & (h["label_month"] == lm)].sort_values("month")
        fig, ax1 = plt.subplots(figsize=(8, 4))
        ax1.plot(g["month"], g[main], color="C0", lw=2, label=f"{main} probability")
        c = cuts.get((yr, main))
        if c is not None and pd.notna(c):
            ax1.axhline(c, color="C0", ls=":", label=f"{main} cutoff ({HEADLINE_PRECISION:.0%} target precision)")
        ax1.set_ylabel("Model probability")
        ax2 = ax1.twinx()
        ax2.plot(g["month"], g["prr_lo"], color="C1", lw=1.5, ls="--", label="PRR lower bound")
        c = cuts.get((yr, "prr_lo"))
        if c is not None and pd.notna(c):
            ax2.axhline(c, color="C1", ls=":", label=f"PRR cutoff ({HEADLINE_PRECISION:.0%} target precision)")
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
        "# Learned models vs. PRR/ROR\n",
        f"Training sample: {sample_info}\n",
        "Rows: pairs with >= 3 cases at the row's month. PRR/ROR here are scored on exactly the "
        "models' rows, calib years and test years, so these baseline numbers differ from "
        "results/milestone/ (all rows, cutoffs picked on all train years).\n",
        "Lead = sustained lead (see evaluate_baselines.sustained_lead). Catch rate = warning on in "
        "the 12 months before the label change. Lead and false alarms are medians over test years "
        "(min/max = spread); catch rate and test precision are pooled.\n",
        "## Ranking quality on test years (mean over 2018-2022)\n", md(auprc_sum),
        f"## Lead time at {HEADLINE_PRECISION:.0%} target precision (cutoff picked on calib year)\n",
        "`target_precision` is what the cutoff was chosen for on calib rows; "
        "`test_precision` is what it actually achieved on test rows. Read the second one.\n",
        md(head),
        "## Lead time vs. precision and false alarms\n", "![lead vs precision](lead_vs_precision.png)\n",
        md(lead_sum, 200),
        "## Calibration\n", "![calibration](calibration.png)\n",
        "## Feature importance (gbm)\n", "![importance](feature_importance.png)\n", md(imp_sum, 15),
        "## AUPRC by test year\n", md(res["auprc"], 200),
    ]
    for e in examples:
        lines += [f"![{e}]({e})\n"]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Driver (works on real DuckDB data or an in-memory frame for tests)
# ---------------------------------------------------------------------------
def run(groups, key_levels, level, targets, neg_rate, out, models=DEFAULT_MODELS, family=None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    np.random.seed(config.RANDOM_SEED)
    print(f"Models: {', '.join(models)}; family score: {'yes' if family is not None else 'no'}")
    print("Pass 1: building the training sample...")
    U, S, feats = collect_sample(groups, key_levels, level, targets, neg_rate, family, models)
    print("Training one model of each kind per target and test year...")
    trained, imp = train_models(U, S, feats, targets, neg_rate, models)
    info = ", ".join(f"{t}: {int((U[t] == 1).sum()):,} positive rows" for t in targets if t in U)
    del U, S
    if not trained:
        raise SystemExit("No models trained (not enough positives).")
    scorer = Scorer(trained, key_levels, level, targets, feats, family)
    print("Pass 2: scoring calib years (to pick the cutoffs)...")
    for i, pm in enumerate(groups()):
        scorer.add(pm, "calib")
        print(f"  pass 2: group {i + 1} done")
    scorer.set_cutoffs()
    print("Pass 3: scoring test years with the calib cutoffs...")
    for i, pm in enumerate(groups()):
        scorer.add(pm, "test")
        print(f"  pass 3: group {i + 1} done")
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
    write_report(out, res, auprc_sum, lead_sum, imp_sum, examples, info)
    print(auprc_sum.to_string(index=False))
    print(f"Model report written to {out}")
    return {**res, "auprc_summary": auprc_sum, "lead_summary": lead_sum, "models": trained}


def main():
    import duckdb

    from src.gnn_family import FamilyLookup
    from src.milestone_report import ingredient_groups
    from src.pair_counts import load_pair_month

    p = argparse.ArgumentParser()
    p.add_argument("--level", default="PT", choices=config.LEVELS)
    p.add_argument("--targets", nargs="+", default=DEFAULT_TARGETS)
    p.add_argument("--models", nargs="+", default=DEFAULT_MODELS, choices=MODEL_CHOICES)
    p.add_argument("--family", action="store_true", help="add the GNN family score (run src.gnn_family first)")
    p.add_argument("--neg-rate", type=float, default=NEG_RATE)
    p.add_argument("--quick", action="store_true", help="only the first 3 drug groups")
    args = p.parse_args()

    key_levels = pd.read_csv(LEVELS_FILE, parse_dates=["label_month"])
    family = FamilyLookup(args.level) if args.family else None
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
    run(groups, key_levels, args.level, args.targets, args.neg_rate, out, args.models, family)
    con.close()


if __name__ == "__main__":
    main()
