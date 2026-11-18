"""
Step 10: rolling yearly "time travel" splits.

For each test year Y (2018, 2019, ...):
    test  = predictions made in months of year Y
    train = predictions made early enough that their 12-month answer was already
            known before Y started

Why the gap? A prediction made in, say, June 2017 is answered by what happens up to
June 2018. If we trained on it when testing on 2018, the model would learn from
2018 outcomes: that's future data leaking into the past. So train rows must
satisfy month + 12 months < start of Y, i.e. month <= December of Y-2.

    test 2018: train on predictions from 2015-01 .. 2016-12, test on 2018-01 .. 2018-12
    test 2019: train on 2015-01 .. 2017-12,                  test on 2019
    ...

Baselines like PRR don't learn anything, but we still use these splits: the
target-precision cutoff is picked on the train rows and checked on the test rows.
Our learned models (after the milestone) use exactly the same splits.
"""

import pandas as pd

from src import config


def rolling_splits(months: pd.Series, test_years=None):
    """Yield (test_year, train_mask, test_mask) as boolean Series over `months`."""
    test_years = test_years or config.TEST_YEARS
    first = pd.Timestamp(config.FIRST_PREDICTION_MONTH)
    for y in test_years:
        test_start = pd.Timestamp(y, 1, 1)
        train_end = test_start - pd.DateOffset(months=config.HORIZON_MONTHS + 1)   # Dec of Y-2
        train = (months >= first) & (months <= train_end)
        test = (months >= test_start) & (months < pd.Timestamp(y + 1, 1, 1))
        yield y, train, test


def describe_splits(months: pd.Series, y: pd.Series) -> pd.DataFrame:
    """Rows and positives in each split (useful sanity check for the TA)."""
    out = []
    for year, tr, te in rolling_splits(months):
        tr, te = tr & y.notna(), te & y.notna()
        out.append({"test_year": year,
                    "train_rows": int(tr.sum()), "train_pos": int(y[tr].sum()),
                    "test_rows": int(te.sum()), "test_pos": int(y[te].sum())})
    return pd.DataFrame(out)
