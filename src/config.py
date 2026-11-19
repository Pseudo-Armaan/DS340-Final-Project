"""
Shared settings for the whole pipeline.

Every other file imports from here, so paths, dates, and cutoffs only
need to change in one place.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "results"

DB_PATH = DATA / "faers.duckdb"          # made by ingest_faers.py (partner's script)

RXNORM_CACHE = DATA / "rxnorm_map.csv"   # drug string -> RxNorm ingredient
MEDDRA_DIR = DATA / "meddra"             # MedDRA ASCII files (mdhier.asc, llt.asc, smq_*.asc)

SRLC_DIR = DATA / "srlc"                 # FDA SrLC exports you download by hand (.csv or .xlsx)
PRAC_DIR = DATA / "prac"                 # EMA PRAC monthly signal PDFs you download by hand
LLM_CACHE = DATA / "llm_cache.jsonl"     # every LLM answer is saved so reruns cost nothing

ANSWER_KEY = DATA / "answer_key.csv"     # final dated label changes (FDA + EMA)
HANDCHECK_SAMPLE = DATA / "handcheck_sample.csv"   # 200 rows to check by hand
MILESTONE_OUT = OUT / "milestone"

# ---------------------------------------------------------------------------
# Time range
# ---------------------------------------------------------------------------
FIRST_MONTH = "2012-10-01"   # first FAERS quarter in the current format
LAST_MONTH = "2023-12-01"

# FAERS files only contain cases received from 2012Q4 on, so the first couple of
# years are "warm-up": counts are still building. We only make predictions from here.
FIRST_PREDICTION_MONTH = "2015-01-01"

LABEL_START_YEAR = 2016      # SrLC starts in 2016
LABEL_END_YEAR = 2023

# Rolling yearly test years: train on everything before, test on this year.
# 2023 is not its own test year: a prediction made in 2023 looks 12 months ahead
# into 2024, which our data doesn't cover. Label changes in 2023 are still used,
# as the answers for predictions made in 2022.
TEST_YEARS = [2018, 2019, 2020, 2021, 2022]

HORIZON_MONTHS = 12          # "will it happen in the next 12 months?"

# ---------------------------------------------------------------------------
# Size limits (FAERS is huge; these keep memory reasonable on a laptop)
# ---------------------------------------------------------------------------
TOP_N_DRUG_STRINGS = 20000   # map the most common raw drug strings to RxNorm
MIN_PAIR_CASES = 3           # a pair with < 3 cases ever can never become a signal

# DuckDB memory settings. On an 8 GB laptop, DuckDB's default (80% of RAM) can run out
# when counting drug + side effect pairs. These keep it smaller and let it spill to disk.
DUCKDB_MEMORY_LIMIT = "4GB"
DUCKDB_THREADS = 4
DUCKDB_TEMP_DIR = DATA / "duckdb_tmp"       # spill files; safe to delete after a run
PAIR_BUCKETS = 16                         # count pairs for 1/16 of the drugs at a time
REPORT_CHUNK_ROWS = 3_000_000             # the report loads about this many rows at a time

# Which drug roles count. PS = primary suspect, SS = secondary suspect.
# Concomitant (C) drugs are usually bystanders, so we leave them out.
SUSPECT_ROLES = ("PS", "SS")

# ---------------------------------------------------------------------------
# Signal rule (Evans et al. 2001, the standard PRR rule)
# ---------------------------------------------------------------------------
SIGNAL_MIN_CASES = 3
SIGNAL_MIN_PRR = 2.0
SIGNAL_MIN_CHI2 = 4.0

# PRR cutoffs to sweep for the lead time vs. false alarm curve
PRR_CUTOFFS = [1.5, 2.0, 3.0, 5.0, 8.0]
ROR_CUTOFFS = [1.0, 1.5, 2.0, 3.0, 5.0]   # applied to the lower 95% bound of ROR

# Lead time: how far back before a label change we look for the first warning
LEAD_LOOKBACK_MONTHS = 60
TARGET_PRECISION = 0.5       # "at least half of warnings are correct"

# ---------------------------------------------------------------------------
# Side effect grouping levels
# ---------------------------------------------------------------------------
# PT = exact Preferred Term, HLT = High Level Term, SMQ = standard grouping.
LEVELS = ["PT", "HLT", "SMQ"]

# SMQ term scope codes in smq_content.asc. 1 = broad, 2 = narrow (check your
# MedDRA version's documentation). Narrow is the safer, more specific choice.
SMQ_SCOPES = (2,)

# ---------------------------------------------------------------------------
# FAERS code lists
# ---------------------------------------------------------------------------
SERIOUS_OUTCOMES = ("DE", "LT", "HO", "DS", "CA", "RI", "OT")   # death, life-threatening, hospital, ...
PROFESSIONAL_REPORTERS = ("MD", "PH", "OT", "HP")              # doctor, pharmacist, other professional
CONSUMER_REPORTERS = ("CN", "LW")                              # consumer, lawyer

# ---------------------------------------------------------------------------
# LLM settings (used only to read label text, never to predict)
# ---------------------------------------------------------------------------
LLM_MODEL = "gpt-6.1-terra"
LLM_MAX_OUTPUT_TOKENS = 4096
LLM_PRICE_IN = 1.00                       # dollars per 1M input tokens (for cost estimates)
LLM_PRICE_OUT = 5.00                      # dollars per 1M output tokens
HANDCHECK_N = 200
RANDOM_SEED = 340
