"""
Step 4: clean FAERS into leakage-safe case tables.

Input: the raw tables from ingest_faers.py (demo_raw, drug_raw, reac_raw,
outc_raw, dele_raw), plus data/rxnorm_map.csv and the MedDRA files.

The key idea is "version validity". FAERS keeps every version of a case: a doctor
sends a report (version 1), then a follow-up (version 2), and so on. At any past
month, the FDA could only see the latest version received *by then*. So each
version gets a window:

    valid_from = month this version was received (fda_dt)
    valid_to   = month the next version arrived, or the month the case was deleted
                 (whichever comes first; empty if it is still the latest version)

A version only counts at month m if valid_from <= m < valid_to. That one rule is
what removes duplicates AND stops future data leaking into the past.

Output tables (in the same DuckDB file):
    drug_map           raw drug string -> RxNorm ingredient
    version_valid      one row per case version with its validity window and flags
    case_drug          version -> suspect drug ingredient
    case_event_level   version -> side effect, at PT / HLT / SMQ level

Usage:
    python -m src.clean_faers
"""

import duckdb
import pandas as pd

from src import config
from src.meddra import event_levels, load_meddra
from src.rxnorm_map import clean_drug_string, load_cache


def _cols(con, table: str) -> set[str]:
    return {r[0] for r in con.execute(f"DESCRIBE {table}").fetchall()}


def _sql_list(values) -> str:
    return ", ".join(f"'{v}'" for v in values)


# ---------------------------------------------------------------------------
# 4a. Drug map: every distinct raw drug string -> ingredient
# ---------------------------------------------------------------------------
def build_drug_map(con) -> None:
    """Clean each distinct raw string in Python, then look it up in the RxNorm cache."""
    cols = _cols(con, "drug_raw")
    ai = "NULLIF(TRIM(prod_ai), '')" if "prod_ai" in cols else "NULL"
    raw = con.execute(f"""
        SELECT DISTINCT COALESCE({ai}, drugname) AS raw
        FROM drug_raw
        WHERE UPPER(TRIM(role_cod)) IN ({_sql_list(config.SUSPECT_ROLES)})
          AND COALESCE({ai}, drugname) IS NOT NULL
    """).df()

    cache = load_cache()
    raw["clean"] = raw["raw"].map(clean_drug_string)
    raw["ingredient"] = raw["clean"].map(lambda s: cache.get(s, ("", ""))[0])
    drug_map = raw[raw["ingredient"] != ""][["raw", "ingredient"]]

    con.register("drug_map_df", drug_map)
    con.execute("CREATE OR REPLACE TABLE drug_map AS SELECT * FROM drug_map_df")
    con.unregister("drug_map_df")
    print(f"  drug_map: {len(drug_map):,} of {len(raw):,} raw strings matched "
          f"to {drug_map['ingredient'].nunique():,} ingredients")


# ---------------------------------------------------------------------------
# 4b. Versions: one row per case version, with its validity window
# ---------------------------------------------------------------------------
def build_versions(con) -> None:
    # Deleted cases. DELE files list caseids; a deletion published in quarter Q
    # takes effect from the first month after Q ends.
    if "dele_raw" in {r[0] for r in con.execute("SHOW TABLES").fetchall()}:
        dcol = [c for c in con.execute("DESCRIBE dele_raw").fetchall()
                if c[0] not in ("filename", "quarter")][0][0]
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE deleted AS
            SELECT TRIM("{dcol}") AS caseid,
                   MIN((make_date(CAST(substr(quarter, 1, 4) AS INT),
                                  (CAST(substr(quarter, 6, 1) AS INT) - 1) * 3 + 1, 1)
                        + INTERVAL 3 MONTH)::DATE) AS del_month
            FROM dele_raw
            WHERE "{dcol}" IS NOT NULL
            GROUP BY 1
        """)
    else:
        con.execute("CREATE OR REPLACE TEMP TABLE deleted (caseid VARCHAR, del_month DATE)")

    # Serious outcomes. The column is outc_cod in most quarters, outc_code in a few.
    oc = [c for c in ("outc_cod", "outc_code") if c in _cols(con, "outc_raw")]
    outc_expr = f"UPPER(TRIM(COALESCE({', '.join(oc)})))" if len(oc) > 1 else f"UPPER(TRIM({oc[0]}))"
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE serious AS
        SELECT DISTINCT TRIM(primaryid) AS primaryid
        FROM outc_raw
        WHERE {outc_expr} IN ({_sql_list(config.SERIOUS_OUTCOMES)})
    """)

    # One row per version. If a primaryid appears in two quarters, keep the first.
    con.execute("""
        CREATE OR REPLACE TEMP TABLE versions AS
        WITH d AS (
            SELECT TRIM(primaryid) AS primaryid,
                   TRIM(caseid) AS caseid,
                   TRY_CAST(TRIM(caseversion) AS INTEGER) AS caseversion,
                   TRY_STRPTIME(TRIM(fda_dt), '%Y%m%d') AS fda_dt,
                   UPPER(TRIM(occp_cod)) AS occp_cod,
                   ROW_NUMBER() OVER (PARTITION BY TRIM(primaryid) ORDER BY quarter) AS rn
            FROM demo_raw
            WHERE primaryid IS NOT NULL AND caseid IS NOT NULL
        )
        SELECT primaryid, caseid, caseversion, occp_cod,
               DATE_TRUNC('month', fda_dt)::DATE AS fda_month
        FROM d
        WHERE rn = 1 AND fda_dt IS NOT NULL
    """)

    # Validity window: from this version's month until the next version or deletion.
    # Two versions in the same month -> the earlier one has an empty window and drops out.
    con.execute(f"""
        CREATE OR REPLACE TABLE version_valid AS
        WITH ordered AS (
            SELECT *,
                   LEAD(fda_month) OVER (PARTITION BY caseid
                                         ORDER BY fda_month, caseversion, primaryid) AS next_month
            FROM versions
        ),
        windows AS (
            SELECT o.primaryid, o.caseid, o.occp_cod,
                   o.fda_month AS valid_from,
                   LEAST(COALESCE(o.next_month, DATE '9999-01-01'),
                         COALESCE(dl.del_month, DATE '9999-01-01')) AS valid_to
            FROM ordered o
            LEFT JOIN deleted dl USING (caseid)
        )
        SELECT w.primaryid, w.caseid, w.valid_from,
               NULLIF(w.valid_to, DATE '9999-01-01') AS valid_to,
               (s.primaryid IS NOT NULL) AS serious,
               (w.occp_cod IN ({_sql_list(config.PROFESSIONAL_REPORTERS)})) AS hp,
               (w.occp_cod IN ({_sql_list(config.CONSUMER_REPORTERS)})) AS consumer
        FROM windows w
        LEFT JOIN serious s USING (primaryid)
        WHERE w.valid_from < w.valid_to
    """)
    n_v, n_c = con.execute("SELECT COUNT(*), COUNT(DISTINCT caseid) FROM version_valid").fetchone()
    print(f"  version_valid: {n_v:,} usable versions of {n_c:,} cases")


# ---------------------------------------------------------------------------
# 4c. Case drugs and case side effects
# ---------------------------------------------------------------------------
def build_case_drug(con) -> None:
    cols = _cols(con, "drug_raw")
    ai = "NULLIF(TRIM(d.prod_ai), '')" if "prod_ai" in cols else "NULL"
    con.execute(f"""
        CREATE OR REPLACE TABLE case_drug AS
        SELECT DISTINCT TRIM(d.primaryid) AS primaryid, m.ingredient
        FROM drug_raw d
        JOIN drug_map m ON COALESCE({ai}, d.drugname) = m.raw
        WHERE UPPER(TRIM(d.role_cod)) IN ({_sql_list(config.SUSPECT_ROLES)})
    """)


def build_case_events(con, meddra: dict[str, pd.DataFrame]) -> list[str]:
    """Side effects per version at every level we have MedDRA data for."""
    con.execute("""
        CREATE OR REPLACE TEMP TABLE case_pt AS
        SELECT DISTINCT TRIM(primaryid) AS primaryid, UPPER(TRIM(pt)) AS pt
        FROM reac_raw
        WHERE pt IS NOT NULL AND TRIM(pt) <> ''
    """)
    parts = ["SELECT primaryid, 'PT' AS level, pt AS event FROM case_pt"]

    levels = event_levels(meddra)
    if "HLT" in levels:
        con.register("pt_hlt_df", meddra["pt_hlt"])
        con.execute("CREATE OR REPLACE TEMP TABLE pt_hlt AS SELECT * FROM pt_hlt_df")
        parts.append("SELECT c.primaryid, 'HLT', h.hlt_name FROM case_pt c "
                     "JOIN pt_hlt h ON c.pt = h.pt_name")
    if "SMQ" in levels:
        con.register("pt_smq_df", meddra["pt_smq"])
        con.execute("CREATE OR REPLACE TEMP TABLE pt_smq AS SELECT * FROM pt_smq_df")
        parts.append("SELECT c.primaryid, 'SMQ', s.smq_name FROM case_pt c "
                     "JOIN pt_smq s ON c.pt = s.pt_name")

    # DISTINCT: two PTs in the same HLT count as one HLT event for that case.
    con.execute(f"""
        CREATE OR REPLACE TABLE case_event_level AS
        SELECT DISTINCT * FROM ({' UNION ALL '.join(parts)})
    """)
    for level, n in con.execute(
            "SELECT level, COUNT(*) FROM case_event_level GROUP BY 1 ORDER BY 1").fetchall():
        print(f"  case_event_level [{level}]: {n:,} rows")
    return levels


def main():
    from src.pair_counts import setup
    con = duckdb.connect(str(config.DB_PATH))
    setup(con)                                    # same memory settings as the counts step
    # The count tables depend on these tables, so delete them: counts must be rebuilt after a clean.
    for t in ("total_month", "drug_month", "event_month", "pair_month", "pair_month_full"):
        con.execute(f"DROP TABLE IF EXISTS {t}")
    print("Building drug map...")
    build_drug_map(con)
    print("Building case versions...")
    build_versions(con)
    print("Building case drugs...")
    build_case_drug(con)
    print("Building case side effects...")
    build_case_events(con, load_meddra())
    con.close()
    print("Done.")


if __name__ == "__main__":
    main()
