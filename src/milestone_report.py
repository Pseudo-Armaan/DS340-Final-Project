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
from src.streaming_eval import LevelAccumulator

LEVELS_FILE = config.DATA / "answer_key_levels.csv"


# ---------------------------------------------------------------------------
# Run the baselines for one level
# ---------------------------------------------------------------------------
def ingredient_groups(rows_per_ingredient: pd.Series, max_rows: int) -> list[list[str]]:
    """Pack whole drugs into groups of at most ~max_rows rows (a huge drug gets its own group)."""
    groups, cur, n = [], [], 0
    for ing, k in rows_per_ingredient.sort_values(ascending=False).items():
        if cur and n + k > max_rows:
            groups.append(cur)
            cur, n = [], 0
        cur.append(ing)
        n += k
    if cur:
        groups.append(cur)
    return groups


def run_level(pm: pd.DataFrame, key_levels: pd.DataFrame, level: str,
              max_rows: int = config.REPORT_CHUNK_ROWS) -> dict[str, pd.DataFrame]:
    """In-memory version (used by the tests): same groups-of-drugs method as main()."""
    pm = pm[pm["level"] == level]
    acc = LevelAccumulator(key_levels, level)
    for g in ingredient_groups(pm["ingredient"].value_counts(), max_rows):
        acc.add(pm[pm["ingredient"].isin(g)])
    return acc.results()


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


def plot_example(res: dict, key_levels: pd.DataFrame, level: str, out_dir) -> str | None:
    """Pick the label change with the longest PRR-rule lead and plot its PRR over time."""
    lt = res["signal_leads"].dropna(subset=["lead"])
    if lt.empty:
        return None
    best = lt.sort_values("lead", ascending=False).iloc[0]
    s = res["example_series"]
    pair = s[(s["ingredient"] == best["ingredient"]) & (s["event"] == best["event"])].sort_values("month")
    kl = key_levels[key_levels["level"] == level]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(pair["month"], pair["prr"].clip(upper=50), label="PRR")
    ax.axhline(config.SIGNAL_MIN_PRR, ls=":", color="gray", label=f"PRR = {config.SIGNAL_MIN_PRR:g}")
    for _, r in kl[(kl["ingredient"] == best["ingredient"]) & (kl["event"] == best["event"])].iterrows():
        ax.axvline(pd.Timestamp(r["label_month"]), color="red", ls="--", label=f"{r['regulator']} label change")
    first_flag = pair.loc[pair["signal"].astype(bool), "month"].min()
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
    want = pd.DataFrame({"ingredient": sorted(key_levels["ingredient"].unique())})
    con.register("want_df", want)
    for lv in [l for l in config.LEVELS if l in levels]:
        # Only drugs in an answer key (the label targets need them), loaded a group at a time.
        sizes = con.execute("""
            SELECT ingredient, COUNT(*) AS n FROM pair_month_full
            WHERE level = ? AND ingredient IN (SELECT ingredient FROM want_df)
            GROUP BY 1""", [lv]).df().set_index("ingredient")["n"]
        groups = ingredient_groups(sizes, config.REPORT_CHUNK_ROWS)
        print(f"Level {lv}: {sizes.sum():,} rows for {len(sizes):,} drugs, in {len(groups)} groups")
        acc = LevelAccumulator(key_levels, lv)
        for i, g in enumerate(groups, 1):
            acc.add(load_pair_month(lv, ingredients=g, con=con))
            print(f"  group {i}/{len(groups)} done")
        res = acc.results()
        for k in parts:
            parts[k].append(res[k])
        if example is None:
            example = plot_example(res, key_levels, lv, out)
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
