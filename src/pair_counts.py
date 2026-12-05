"""
Step 5: monthly case counts for every drug + side effect pair.

For PRR/ROR we need, at each month m, the 2x2 table:

                        has side effect E    other side effects
    case has drug D           a                    b
    other drugs               c                    d

So we count, using only case versions valid at m:
    a = cases with D and E        (pair_month)
    drug_n = a + b                (drug_month)
    event_n = a + c               (event_month)
    total_n = a + b + c + d       (total_month)

How we count without blowing up memory: each valid version adds +1 to its pairs
in the month it becomes valid and -1 in the month it stops being valid. A running
sum of those +1/-1 values over months gives the count of active cases at every month.

Pairs that never reach MIN_PAIR_CASES cases are dropped: they can never become
signals and would make the table enormous.

Memory: matching every report to all its drugs AND all its side effects at once is
hundreds of millions of rows on the full data, more than a laptop can hold. So pairs
are counted for one group of drugs at a time (config.PAIR_BUCKETS groups). Each pair
belongs to exactly one drug, so the result is identical to doing it all at once.

Output table: pair_month_full
    ingredient, level, event, month, a, a_serious, a_hp, a_consumer,
    drug_n, event_n, total_n

Usage:
    python -m src.pair_counts
"""

import duckdb
import pandas as pd

from src import config

END_EXCLUSIVE = f"(DATE '{config.LAST_MONTH}' + INTERVAL 1 MONTH)::DATE"


def setup(con) -> None:
    """Memory settings: fewer threads, a memory cap, and a folder to spill to when full."""
    config.DUCKDB_TEMP_DIR.mkdir(parents=True, exist_ok=True)
    con.execute(f"SET memory_limit = '{config.DUCKDB_MEMORY_LIMIT}'")
    con.execute(f"SET threads = {config.DUCKDB_THREADS}")
    con.execute(f"SET temp_directory = '{config.DUCKDB_TEMP_DIR}'")
    con.execute("SET preserve_insertion_order = false")     # saves memory; row order doesn't matter


def _exists(con, table: str) -> bool:
    return con.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?",
                       [table]).fetchone()[0] > 0


def _monthly(con, name: str, src: str, keys: list[str], min_max_a: int = 0,
             append: bool = False) -> None:
    """Turn version-level rows (with valid_from/valid_to) into monthly running counts.

    src must select: keys..., valid_from, valid_to, serious, hp, consumer
    Result table `name`: keys..., month, a, a_serious, a_hp, a_consumer
    append=True adds rows to an existing table instead of replacing it.
    """
    k = ", ".join(keys)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE {name}_delta AS
        WITH src AS ({src}),
        ev AS (
            -- +1 when a version becomes valid ...
            SELECT {k}, valid_from AS month, 1 AS d,
                   serious::INT AS ds, hp::INT AS dh, consumer::INT AS dc
            FROM src
            UNION ALL
            -- ... and -1 when it stops being valid
            SELECT {k}, valid_to, -1, -serious::INT, -hp::INT, -consumer::INT
            FROM src WHERE valid_to IS NOT NULL
        )
        SELECT {k}, month, SUM(d) AS d, SUM(ds) AS ds, SUM(dh) AS dh, SUM(dc) AS dc
        FROM ev
        WHERE month < {END_EXCLUSIVE}
        GROUP BY ALL
    """)

    # Running totals at each month where something changed.
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE {name}_change AS
        SELECT {k}, month,
               SUM(d)  OVER w AS a,
               SUM(ds) OVER w AS a_serious,
               SUM(dh) OVER w AS a_hp,
               SUM(dc) OVER w AS a_consumer,
               LEAD(month) OVER (PARTITION BY {k} ORDER BY month) AS next_month
        FROM {name}_delta
        WINDOW w AS (PARTITION BY {k} ORDER BY month ROWS UNBOUNDED PRECEDING)
    """)

    # Optionally drop keys whose count never reaches the minimum.
    keep = ""
    if min_max_a > 0:
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE {name}_keep AS
            SELECT {k} FROM {name}_change GROUP BY ALL HAVING MAX(a) >= {min_max_a}
        """)
        keep = f"JOIN {name}_keep USING ({k})"

    # Spread each running total over every month until the next change.
    head = f"INSERT INTO {name}" if append else f"CREATE OR REPLACE TABLE {name} AS"
    con.execute(f"""
        {head}
        SELECT {", ".join("c." + x for x in keys)}, m.month,
               c.a, c.a_serious, c.a_hp, c.a_consumer
        FROM {name}_change c
        {keep}
        JOIN months m
          ON m.month >= c.month
         AND m.month < COALESCE(c.next_month, {END_EXCLUSIVE})
        WHERE c.a > 0
    """)
    for t in ("delta", "change", "keep"):                  # free the scratch tables
        con.execute(f"DROP TABLE IF EXISTS {name}_{t}")
    if not append:
        n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        print(f"  {name}: {n:,} rows")


def build(con) -> None:
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE months AS
        SELECT range::DATE AS month
        FROM range(TIMESTAMP '{config.FIRST_MONTH}', {END_EXCLUSIVE}::TIMESTAMP, INTERVAL 1 MONTH)
    """)

    # The case universe: versions with at least one mapped suspect drug and one side effect.
    con.execute("""
        CREATE OR REPLACE TEMP TABLE base AS
        SELECT v.*
        FROM version_valid v
        WHERE EXISTS (SELECT 1 FROM case_drug d WHERE d.primaryid = v.primaryid)
          AND EXISTS (SELECT 1 FROM case_event_level e WHERE e.primaryid = v.primaryid)
    """)
    vcols = "b.valid_from, b.valid_to, b.serious, b.hp, b.consumer"

    # --- margins (small): reused if a previous run already made them ---
    # (clean_faers.py deletes these tables whenever it reruns, so they're never stale.)
    print("Counting cases per month...")
    if _exists(con, "total_month") and _exists(con, "drug_month") and _exists(con, "event_month"):
        print("  total_month, drug_month, event_month: already built, reusing them")
    else:
        _monthly(con, "total_month", f"SELECT 1 AS one, {vcols} FROM base b", ["one"])
        _monthly(con, "drug_month",
                 f"SELECT d.ingredient, {vcols} FROM base b JOIN case_drug d USING (primaryid)",
                 ["ingredient"])
        _monthly(con, "event_month",
                 f"SELECT e.level, e.event, {vcols} FROM base b JOIN case_event_level e USING (primaryid)",
                 ["level", "event"])

    # --- pairs (big): one group of drugs at a time ---
    # Groups are dealt out like cards by drug size, so each group gets a fair share of big drugs.
    n_b = config.PAIR_BUCKETS
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE drug_bucket AS
        SELECT ingredient, (ROW_NUMBER() OVER (ORDER BY MAX(a) DESC) - 1) % {n_b} AS bucket
        FROM drug_month GROUP BY ingredient
    """)
    con.execute("DROP TABLE IF EXISTS pair_month_full")
    for b in range(n_b):
        _monthly(con, "pair_month",
                 f"""SELECT d.ingredient, e.level, e.event, {vcols}
                     FROM base b
                     JOIN case_drug d USING (primaryid)
                     JOIN drug_bucket g ON g.ingredient = d.ingredient AND g.bucket = {b}
                     JOIN case_event_level e USING (primaryid)""",
                 ["ingredient", "level", "event"], min_max_a=config.MIN_PAIR_CASES)

        # Attach the margins so each row has the full 2x2 table, then add to the result.
        head = ("CREATE TABLE pair_month_full AS" if b == 0 else "INSERT INTO pair_month_full")
        con.execute(f"""
            {head}
            SELECT p.ingredient, p.level, p.event, p.month,
                   p.a, p.a_serious, p.a_hp, p.a_consumer,
                   dm.a AS drug_n, em.a AS event_n, tm.a AS total_n
            FROM pair_month p
            JOIN drug_month dm  ON dm.ingredient = p.ingredient AND dm.month = p.month
            JOIN event_month em ON em.level = p.level AND em.event = p.event AND em.month = p.month
            JOIN total_month tm ON tm.month = p.month
        """)
        con.execute("DROP TABLE pair_month")
        print(f"  pairs: group {b + 1}/{n_b} done")

    for level, n, pairs in con.execute("""
            SELECT level, COUNT(*), COUNT(DISTINCT (ingredient, event))
            FROM pair_month_full GROUP BY 1 ORDER BY 1""").fetchall():
        print(f"  pair_month_full [{level}]: {n:,} rows, {pairs:,} pairs")


def load_pair_month(level: str, ingredients=None, con=None) -> pd.DataFrame:
    """Read one level of pair_month_full into pandas (optionally only some drugs)."""
    own = con is None
    con = con or duckdb.connect(str(config.DB_PATH), read_only=True)
    where = "WHERE level = ?"
    params = [level]
    if ingredients is not None:
        con.register("group_df", pd.DataFrame({"ingredient": sorted(set(ingredients))}))
        where += " AND ingredient IN (SELECT ingredient FROM group_df)"
    df = con.execute(f"SELECT * FROM pair_month_full {where}", params).df()
    if own:
        con.close()
    df["month"] = pd.to_datetime(df["month"])
    return df


def main():
    con = duckdb.connect(str(config.DB_PATH))
    setup(con)
    build(con)
    con.close()


if __name__ == "__main__":
    main()
