"""
Step 1 of the pipeline: download FAERS quarterly ASCII extracts and load the
raw tables into a local DuckDB file. No cleaning here — this just gets the data
onto disk in a queryable form. Dedup / RxNorm matching come in the next files.

Usage (from repo root):
    python src/ingest_faers.py --start 2012Q4 --end 2014Q4   # small test run
    python src/ingest_faers.py --start 2012Q4 --end 2023Q4   # full run

Notes:
- 2012Q4 is the first quarter in the current FAERS format. Pre-2012Q4 is
  "legacy AERS" with different column names (isr instead of primaryid), so
  starting at 2012Q4 avoids a second schema. Still gives 3+ years of history
  before 2016 label changes.
- Full run is roughly 10-20 GB unzipped. Keep data/ out of git.
"""

import argparse
import io
import re
import sys
import zipfile
from pathlib import Path

import duckdb
import requests

URL = "https://fis.fda.gov/content/Exports/faers_ascii_{y}{q}.zip"
CORE_TABLES = ["DEMO", "DRUG", "REAC", "OUTC"]   # demographics, drugs, reactions, outcomes
EXTRA_TABLES = ["DELE"]                          # deleted-case lists (only in recent quarters)

RAW_DIR = Path("data/raw/faers")
DB_PATH = Path("data/faers.duckdb")


def quarter_range(start: str, end: str):
    """Yield (year, quarter) from e.g. '2012Q4' to '2023Q4' inclusive."""
    y, q = int(start[:4]), int(start[-1])
    ey, eq = int(end[:4]), int(end[-1])
    while (y, q) <= (ey, eq):
        yield y, q
        q += 1
        if q == 5:
            y, q = y + 1, 1


def to_utf8(raw: bytes) -> str:
    """FAERS files mix encodings across quarters. Try UTF-8, fall back to
    latin-1 (which never fails), so DuckDB always gets clean UTF-8."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def download_quarter(y: int, q: int) -> Path:
    """Download one quarter's zip and extract only the tables we need."""
    out = RAW_DIR / f"{y}Q{q}"
    if out.exists() and all((out / f"{t}.txt").exists() for t in CORE_TABLES):
        print(f"  {y}Q{q}: already have it, skipping")
        return out

    out.mkdir(parents=True, exist_ok=True)

    # FDA file names aren't consistent on case (q1 vs Q1), so try both.
    content = None
    for qs in (f"q{q}", f"Q{q}"):
        r = requests.get(URL.format(y=y, q=qs), timeout=600)
        if r.ok and r.content[:2] == b"PK":   # PK = zip file signature
            content = r.content
            break
    if content is None:
        raise RuntimeError(f"Could not download {y}Q{q}")

    with zipfile.ZipFile(io.BytesIO(content)) as z:
        for name in z.namelist():
            base = Path(name).name.upper()     # e.g. DEMO23Q1.TXT, inside ascii/ or ASCII/
            if not base.endswith(".TXT"):
                continue
            for t in CORE_TABLES + EXTRA_TABLES:
                if base.startswith(t):
                    (out / f"{t}.txt").write_text(to_utf8(z.read(name)), encoding="utf-8")

    missing = [t for t in CORE_TABLES if not (out / f"{t}.txt").exists()]
    if missing:
        raise RuntimeError(f"{y}Q{q} zip missing tables: {missing}")
    print(f"  {y}Q{q}: downloaded")
    return out


def load_into_duckdb(dirs: list[Path]) -> None:
    """Union every quarter of each table into one raw DuckDB table."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    for t in CORE_TABLES + EXTRA_TABLES:
        files = [str(d / f"{t}.txt") for d in dirs if (d / f"{t}.txt").exists()]
        if not files:
            continue
        file_list = "[" + ", ".join(f"'{f}'" for f in files) + "]"

        # FAERS is '$'-delimited, all text, occasionally malformed rows.
        # union_by_name handles columns FDA added over the years.
        con.execute(f"""
            CREATE OR REPLACE TABLE {t.lower()}_raw AS
            SELECT
                *,
                regexp_extract(filename, '(\\d{{4}}Q\\d)', 1) AS quarter
            FROM read_csv(
                {file_list},
                delim = '$',
                header = true,
                all_varchar = true,
                quote = '',
                union_by_name = true,
                normalize_names = true,
                filename = true,
                ignore_errors = true,
                null_padding = true
            )
        """)
        n = con.execute(f"SELECT COUNT(*) FROM {t.lower()}_raw").fetchone()[0]
        print(f"  {t.lower()}_raw: {n:,} rows from {len(files)} quarters")

    con.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2012Q4")
    p.add_argument("--end", default="2023Q4")
    args = p.parse_args()

    for s in (args.start, args.end):
        if not re.fullmatch(r"\d{4}Q[1-4]", s):
            sys.exit(f"Bad quarter format: {s} (use e.g. 2012Q4)")

    print("Downloading FAERS quarters...")
    dirs = [download_quarter(y, q) for y, q in quarter_range(args.start, args.end)]

    print("Loading into DuckDB...")
    load_into_duckdb(dirs)
    print(f"Done -> {DB_PATH}")


if __name__ == "__main__":
    main()