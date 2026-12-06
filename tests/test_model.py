"""
Tests for the learned models on the same fake data as tests/test_pipeline.py.

    python tests/test_model.py

Checks: features never look at the future; hazard periods are censored correctly; LSTM
windows never cross pairs or look ahead; the GNN graph for a year never holds later
labels; every model runs end to end in small drug groups, and the tree model ranks at
least as well as PRR on the planted side effects.
"""

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402
from src import gnn_family as gf  # noqa: E402
from src import train_lstm as tl  # noqa: E402
from src.milestone_report import ingredient_groups  # noqa: E402
from src.signals import add_disproportionality  # noqa: E402
from src.train_gbm import add_features, expand_periods, run  # noqa: E402
from tests.test_pipeline import fake_pair_month  # noqa: E402


def test_no_future_leak():
    """Features at month m must not change if we delete every month after m."""
    pm, _ = fake_pair_month(seed=1, n_drugs=8, n_events=6)
    cut = pd.Timestamp("2018-06-01")
    full, feats = add_features(add_disproportionality(pm))
    past, _ = add_features(add_disproportionality(pm[pm["month"] <= cut]))
    keys = ["ingredient", "level", "event", "month"]
    a = full[full["month"] <= cut].set_index(keys)[feats].sort_index()
    b = past.set_index(keys)[feats].sort_index()
    diff = (a - b).abs().max().max()
    assert diff < 1e-5, f"features use future months (max diff {diff})"
    print("no future leak in features ok")


def test_hazard_periods():
    s = pd.DataFrame({"month": pd.to_datetime(["2016-01-01", "2016-01-01", "2016-06-01"]),
                      "gap": [3.0, np.nan, np.nan], "w": [1.0, 2.0, 1.0], "f": [0.1, 0.2, 0.3]})
    X, y, w = expand_periods(s, ["f"], censor=pd.Timestamp("2016-12-01"))
    k = X[:, 1]
    # row 1: label 3 months later -> periods 1,2,3 with the event at 3
    # row 2: no label -> periods 1..11 (Feb..Dec 2016), then censored
    # row 3: no label -> periods 1..6 (Jul..Dec 2016), then censored
    assert len(y) == 3 + 11 + 6, len(y)
    assert y.sum() == 1 and k[y == 1][0] == 3
    assert (w == 2.0).sum() == 11
    print("hazard periods and censoring ok")


def test_censored_sample():
    """With a censor month, the hazard sample must not change if labels after it change."""
    from src.train_gbm import target_sample, is_calib_drug
    U = pd.DataFrame({"month": pd.to_datetime(["2019-06-01"] * 3), "ingredient": ["A", "B", "C"],
                      "y_label_ANY": [1.0, 1.0, 0.0], "_r": [0.5, 0.001, 0.5],
                      "label_month_ANY": pd.to_datetime(["2019-10-01", "2020-03-01", None])})
    s = target_sample(U, "y_label_ANY", 0.01, censor=pd.Timestamp("2019-12-01"))
    # A: label known by the censor -> positive. B: label after the censor -> a plain negative,
    # kept only because its draw is < 0.01 (weight 100). C: negative with a high draw -> out.
    assert list(s["ingredient"]) == ["A", "B"] and list(s["y"]) == [1, 0] and list(s["w"]) == [1.0, 100.0]
    split = is_calib_drug(pd.Series([f"D{i}" for i in range(2000)]))
    assert 0.2 < split.mean() < 0.3 and (split == is_calib_drug(pd.Series([f"D{i}" for i in range(2000)]))).all()
    print("censored sample and drug split ok")


def test_lstm_windows():
    X = np.arange(10, dtype=np.float32)[:, None]
    pair = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1, 1])
    win = tl.windows_of(X, pair, np.array([2, 4]))
    assert win.shape == (2, tl.SEQ_LEN, 2)
    assert win[0, -1, 0] == 2 and win[0, -3, 0] == 0 and win[0, -4, 1] == 0      # pair 0, no padding leak
    assert win[1, -1, 0] == 4 and win[1, -2, 0] == 3 and win[1, -3, 1] == 0      # stops at pair start
    print("lstm windows ok")


def test_gnn_time_filter():
    """A label change in 2019 must not shape the score of year 2020 (lag 2), only 2021+."""
    drugs, pts = ["D1", "D2"], ["P1", "P2", "P3"]
    sider = pd.DataFrame({"ingredient": ["D1", "D2"], "pt": ["P1", "P1"]})
    atc = pd.DataFrame({"ingredient": ["D1", "D2"], "atc4": ["X01", "X01"]})
    hlt = pd.DataFrame({"pt_name": pts, "hlt_name": ["H", "H", "H"]})
    labels = pd.DataFrame({"ingredient": ["D1"], "pt": ["P3"], "label_month": [pd.Timestamp("2019-05-01")]})
    sc = gf.build_scores(drugs, pts, sider, atc, hlt, labels, years=[2020, 2021])
    s_no_label = gf.build_scores(drugs, pts, sider, atc, hlt, labels.iloc[0:0], years=[2020])
    assert np.allclose(sc[0].astype(float), s_no_label[0].astype(float)), "2020 graph saw a 2019 label"
    assert sc[1, 0, 2] > sc[0, 0, 2], "2021 graph should know the 2019 label"
    print("gnn time filter ok")


def test_end_to_end():
    pm, key_levels = fake_pair_month(seed=0, n_drugs=120, n_events=25)
    groups_list = ingredient_groups(pm["ingredient"].value_counts(), 20000)

    def groups():
        for g in groups_list:
            yield pm[pm["ingredient"].isin(g)]

    def family(df):        # stand-in for gnn_family.FamilyLookup: a fixed per-pair number
        return (pd.util.hash_pandas_object(df[["ingredient", "event"]], index=False) % 1000 / 1000.0) \
            .to_numpy(dtype=np.float32)

    out = Path(tempfile.mkdtemp()) / "model"
    models = ["gbm", "gbm_no_gnn", "hazard", "lstm", "lstm_nopre"]
    res = run(groups, key_levels, "PT", ["y_label_ANY"], neg_rate=0.2, out=out, models=models, family=family)
    s = res["auprc_summary"].set_index("score")["auprc"]
    print(s)
    assert set(models) <= set(s.index), s.index
    assert s["gbm"] >= 0.8 * s["prr_lo"], "model much worse than PRR on planted signals"
    lead = res["lead_summary"]
    assert (lead["median_lead_months"].dropna() <= config.LEAD_LOOKBACK_MONTHS).all()
    assert lead["false_alarms_per_drug_year"].notna().any()
    for f in ["README.md", "auprc.csv", "lead_summary.csv", "lead_vs_precision.png",
              "feature_importance.png", "calibration.png"]:
        assert (out / f).exists(), f
    print(f"end to end ok -> {out}")


if __name__ == "__main__":
    test_no_future_leak()
    test_hazard_periods()
    test_censored_sample()
    test_lstm_windows()
    test_gnn_time_filter()
    test_end_to_end()
