"""
Step 12: the halfway milestone report for the TA.

Runs signals -> targets -> splits -> baseline evaluation for each side effect
level, and writes everything to outputs/milestone/:

    data_summary.csv           cases, versions, pairs per level (the cleaned data)
    answer_key_summary.csv     label changes per regulator, match rates, positives per level
    handcheck_accuracy.csv     LLM extraction accuracy (once you've filled in the sample)
    splits.csv                 rows and positives in every rolling split
    auprc.csv                  ranking quality of each baseline score on each test year
    rule_sweep.csv             lead time vs. false alarms for each PRR / ROR cutoff
    target_precision.csv       lead time at 50% precision on each test year
    lead_vs_false_alarms.png   the headline baseline plot
    example_<drug>.png         one drug's PRR over time with its label change marked
    README.md                  a short written summary of all of the above

Usage:
    python -m src.milestone_report
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src import config
from src.evaluate_baselines import auprc_table, lead_times, rule_sweep, target_precision_table
from src.signals import add_disproportionality
from src.splits import describe_splits
from src.targets import add_label_targets, add_signal_target, label_targets

LEVELS_FILE = config.DATA / "answer_key_levels.csv"


# ---------------------------------------------------------------------------
# Run the baselines for one level (works on any DataFrame: real data or test data)
# ---------------------------------------------------------------------------
def run_level(pm: pd.DataFrame, key_levels: pd.DataFrame, level: str) -> dict[str, pd.DataFrame]:
    pm = pm[pm["level"] == level].reset_index(drop=True)
    kl = key_levels[key_levels["level"] == level]
    df = add_disproportionality(pm)
    df = add_signal_target(df).reset_index(drop=True)
    df = add_label_targets(df, kl).reset_index(drop=True)
    targets = ["y_signal"] + label_targets(kl)

    splits = pd.concat([describe_splits(df["month"], df[t]).assign(level=level, target=t)
                        for t in targets], ignore_index=True)
    return {
        "df": df,
        "splits": splits,
        "auprc": auprc_table(df, targets, level),
        "rule_sweep": rule_sweep(df, kl, level),
        "target_precision": target_precision_table(df, kl, level),
    }


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------
def plot_sweep(sweep: pd.DataFrame, path) -> None:
    """Lead time vs. false alarms: one line per rule, one panel per regulator (PT level if present)."""
    lvl = "PT" if "PT" in set(sweep["level"]) else sweep["level"].iloc[0]
    s = sweep[sweep["level"] == lvl]
    regs = list(s["regulator"].unique())
    fig, axes = plt.subplots(1, len(regs), figsize=(5 * len(regs), 4), squeeze=False)
    for ax, reg in zip(axes[0], regs):
        for rule, g in s[s["regulator"] == reg].groupby("rule"):
            g = g.sort_values("false_alarms_per_drug_year")
            ax.plot(g["false_alarms_per_drug_year"], g["median_lead_months"], marker="o", label=rule)
            for _, r in g.iterrows():
                ax.annotate(f"{r['cutoff']:g}", (r["false_alarms_per_drug_year"], r["median_lead_months"]),
                            textcoords="offset points", xytext=(4, 4), fontsize=8)
        ax.set_title(f"{reg} label changes ({lvl} level)")
        ax.set_xlabel("False alarms per drug per year")
        ax.set_ylabel("Median months of warning before label change")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.suptitle("Baselines: earlier warnings cost more false alarms (numbers = cutoff)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_example(df: pd.DataFrame, key_levels: pd.DataFrame, out_dir) -> str | None:
    """Pick the label change with the longest PRR-rule lead and plot its PRR over time."""
    kl = key_levels[key_levels["level"] == df["level"].iloc[0]]
    lt = lead_times(df, df["signal"], kl).dropna(subset=["lead"])
    if lt.empty:
        return None
    best = lt.sort_values("lead", ascending=False).iloc[0]
    pair = df[(df["ingredient"] == best["ingredient"]) & (df["event"] == best["event"])]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(pair["month"], pair["prr"].clip(upper=50), label="PRR")
    ax.axhline(config.SIGNAL_MIN_PRR, ls=":", color="gray", label=f"PRR = {config.SIGNAL_MIN_PRR:g}")
    for _, r in kl[(kl["ingredient"] == best["ingredient"]) & (kl["event"] == best["event"])].iterrows():
        ax.axvline(r["label_month"], color="red", ls="--", label=f"{r['regulator']} label change")
    first_flag = pair.loc[pair["signal"], "month"].min()
    if pd.notna(first_flag):
        ax.axvline(first_flag, color="green", ls="--", label="first PRR signal")
    ax.set_title(f"{best['ingredient'].title()} and {best['event'].lower()}")
    ax.set_ylabel("PRR (capped at 50)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    name = f"example_{best['ingredient'].split()[0].lower()}.png"
    fig.savefig(out_dir / name, dpi=150)
    plt.close(fig)
    return name


# ---------------------------------------------------------------------------
# Written summary
# ---------------------------------------------------------------------------
def write_readme(out_dir, tables: dict[str, pd.DataFrame], example: str | None) -> None:
    def md(df, cols=None, n=30):
        if df is None or df.empty:
            return "_not available yet_\n"
        d = df[cols] if cols else df
        return d.head(n).to_markdown(index=False, floatfmt=".3g") + "\n"

    sweep = tables["rule_sweep"]
    best = sweep.sort_values("median_lead_months", ascending=False) if len(sweep) else sweep
    lines = [
        "# Halfway milestone: data, answer keys, and baselines\n",
        "## Cleaned data\n", md(tables.get("data_summary")),
        "## Answer keys\n", md(tables.get("answer_key_summary")),
        "## LLM extraction accuracy (hand-checked sample)\n", md(tables.get("handcheck_accuracy")),
        "## Rolling splits (rows and positives)\n",
        md(tables["splits"], ["level", "target", "test_year", "train_rows", "train_pos", "test_rows", "test_pos"], 60),
        "## Baseline ranking quality (mean AUPRC over test years)\n",
        md(tables["auprc"].groupby(["level", "target", "score"], as_index=False)
           [["auprc", "base_rate", "precision_at_100"]].mean() if len(tables["auprc"]) else None, n=60),
        "## Lead time vs. false alarms (fixed rules)\n",
        "![lead vs false alarms](lead_vs_false_alarms.png)\n",
        md(best, ["level", "regulator", "rule", "cutoff", "catch_rate", "median_lead_months",
                  "warning_precision", "false_alarms_per_drug_year"], 40),
        "## Lead time at 50% precision (cutoff picked on train years)\n",
        md(tables["target_precision"], n=60),
    ]
    if example:
        lines += ["## Example\n", f"![example]({example})\n"]
    (out_dir / "README.md").write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main: real data from DuckDB
# ---------------------------------------------------------------------------
def data_summary(con) -> pd.DataFrame:
    rows = [{"item": "case versions (usable)",
             "count": con.execute("SELECT COUNT(*) FROM version_valid").fetchone()[0]},
            {"item": "cases", "count": con.execute(
                "SELECT COUNT(DISTINCT caseid) FROM version_valid").fetchone()[0]},
            {"item": "ingredients", "count": con.execute(
                "SELECT COUNT(DISTINCT ingredient) FROM case_drug").fetchone()[0]}]
    for lv, n in con.execute("""SELECT level, COUNT(DISTINCT (ingredient, event))
                                FROM pair_month_full GROUP BY 1 ORDER BY 1""").fetchall():
        rows.append({"item": f"drug + side effect pairs ({lv}, >= {config.MIN_PAIR_CASES} cases)",
                     "count": n})
    return pd.DataFrame(rows)


def main():
    import duckdb

    from src.build_answer_key import summarize
    from src.handcheck import score as handcheck_score
    from src.pair_counts import load_pair_month

    out = config.MILESTONE_OUT
    out.mkdir(parents=True, exist_ok=True)
    key_levels = pd.read_csv(LEVELS_FILE, parse_dates=["label_month"])
    key = pd.read_csv(config.ANSWER_KEY, dtype=str).fillna("")

    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    tables = {"data_summary": data_summary(con),
              "answer_key_summary": summarize(key, key_levels)}
    levels = [r[0] for r in con.execute("SELECT DISTINCT level FROM pair_month_full").fetchall()]

    try:
        tables["handcheck_accuracy"] = handcheck_score()
    except Exception:
        tables["handcheck_accuracy"] = None      # sample not filled in yet

    parts = {k: [] for k in ["splits", "auprc", "rule_sweep", "target_precision"]}
    example = None
    for lv in [l for l in config.LEVELS if l in levels]:
        print(f"Level {lv}...")
        # Only drugs in an answer key: they are the ones the label targets can use, and
        # loading every drug at once can run out of memory on a laptop.
        pm = load_pair_month(lv, ingredients=key_levels["ingredient"].unique(), con=con)
        res = run_level(pm, key_levels, lv)
        for k in parts:
            parts[k].append(res[k])
        if example is None:
            example = plot_example(res["df"], key_levels, out)
    con.close()

    for k, v in parts.items():
        tables[k] = pd.concat(v, ignore_index=True)
    for k, v in tables.items():
        if v is not None:
            v.to_csv(out / f"{k}.csv", index=False)
    plot_sweep(tables["rule_sweep"], out / "lead_vs_false_alarms.png")
    write_readme(out, tables, example)
    print(f"Milestone report written to {out}")


if __name__ == "__main__":
    main()
