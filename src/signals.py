"""
Step 8: PRR and ROR baselines (classic pharmacovigilance statistics).

For each pair and month we have the 2x2 table:
    a = cases with drug D and side effect E
    b = cases with D, other side effects     = drug_n - a
    c = cases with E, other drugs            = event_n - a
    d = everything else                      = total_n - a - b - c

    PRR = [a / (a+b)] / [c / (c+d)]     "how much more often is E reported with D?"
    ROR = (a*d) / (b*c)                 the odds-ratio version of the same idea

Signal rule (Evans et al. 2001): a >= 3 AND PRR >= 2 AND chi-squared >= 4.

We also compute the lower end of each score's 95% confidence interval
(prr_lo, ror_lo). Ranking by the lower bound is fairer than the raw score:
a PRR of 10 from 1 case is less convincing than a PRR of 4 from 300 cases.
"""

import numpy as np
import pandas as pd

from src import config


def add_disproportionality(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    a = df["a"].astype(float)
    b = (df["drug_n"] - df["a"]).clip(lower=0).astype(float)
    c = (df["event_n"] - df["a"]).clip(lower=0).astype(float)
    d = (df["total_n"] - df["a"] - b - c).clip(lower=0).astype(float)
    n = a + b + c + d

    # --- raw PRR and chi-squared (used by the standard signal rule) ---
    with np.errstate(divide="ignore", invalid="ignore"):
        df["prr"] = np.where((c > 0) & (a + b > 0), (a / (a + b)) / (c / (c + d)), np.inf)
        # Chi-squared with Yates' correction, as in Evans et al.
        num = n * (np.abs(a * d - b * c) - n / 2).clip(lower=0) ** 2
        den = (a + b) * (c + d) * (a + c) * (b + d)
        df["chi2"] = np.where(den > 0, num / den, 0.0)

    # --- scores for ranking: add 0.5 to every cell so zeros don't break the math ---
    a2, b2, c2, d2 = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    ln_prr = np.log((a2 / (a2 + b2)) / (c2 / (c2 + d2)))
    se_prr = np.sqrt(1 / a2 - 1 / (a2 + b2) + 1 / c2 - 1 / (c2 + d2))
    df["prr_lo"] = np.exp(ln_prr - 1.96 * se_prr)

    ln_ror = np.log((a2 * d2) / (b2 * c2))
    se_ror = np.sqrt(1 / a2 + 1 / b2 + 1 / c2 + 1 / d2)
    df["ror"] = np.exp(ln_ror)
    df["ror_lo"] = np.exp(ln_ror - 1.96 * se_ror)

    # --- the standard signal rule ---
    df["signal"] = ((df["a"] >= config.SIGNAL_MIN_CASES)
                    & (df["prr"] >= config.SIGNAL_MIN_PRR)
                    & (df["chi2"] >= config.SIGNAL_MIN_CHI2))
    return df


def prr_rule(df: pd.DataFrame, cutoff: float) -> pd.Series:
    """The signal rule with a different PRR cutoff (for the false alarm sweep)."""
    return ((df["a"] >= config.SIGNAL_MIN_CASES) & (df["prr"] >= cutoff)
            & (df["chi2"] >= config.SIGNAL_MIN_CHI2))


def ror_rule(df: pd.DataFrame, cutoff: float) -> pd.Series:
    """Common ROR rule: at least 3 cases and the lower 95% bound of ROR above the cutoff."""
    return (df["a"] >= config.SIGNAL_MIN_CASES) & (df["ror_lo"] >= cutoff)
