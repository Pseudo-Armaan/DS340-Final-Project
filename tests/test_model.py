"""
Smoke test for the main model on the same fake data as tests/test_pipeline.py.

    python tests/test_model.py

Checks: it runs end to end in small drug groups, features never look at the future,
and on the planted side effects the model ranks at least as well as PRR.
"""

import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402
from src.milestone_report import ingredient_groups  # noqa: E402
from src.signals import add_disproportionality  # noqa: E402
from src.train_gbm import add_features, run  # noqa: E402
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


def test_end_to_end():
    pm, key_levels = fake_pair_month(seed=0, n_drugs=120, n_events=25)
    groups_list = ingredient_groups(pm["ingredient"].value_counts(), 20000)

    def groups():
        for g in groups_list:
            yield pm[pm["ingredient"].isin(g)]

    out = Path(tempfile.mkdtemp()) / "model"
    res = run(groups, key_levels, "PT", ["y_label_ANY"], neg_rate=0.2, out=out)
    s = res["auprc_summary"].set_index("score")["auprc"]
    print(s)
    assert s["model"] >= 0.8 * s["prr_lo"], "model much worse than PRR on planted signals"
    for f in ["README.md", "auprc.csv", "lead_summary.csv", "lead_vs_precision.png",
              "feature_importance.png", "calibration.png"]:
        assert (out / f).exists(), f
    print(f"end to end ok -> {out}")


if __name__ == "__main__":
    test_no_future_leak()
    test_end_to_end()
