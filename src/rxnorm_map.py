"""
Step 2: match messy FAERS drug names to standard RxNorm ingredients.

FAERS drug names are typed by hand: "LIPITOR 20MG TABS", "atorvastatin calcium",
"ATORVASTATIN." all mean the same thing. We:
  1. pick the drug text for each row (active ingredient field if present, else brand name)
  2. clean it (uppercase, strip doses, forms, punctuation)
  3. look up the most common cleaned strings in RxNav (the NLM's free RxNorm API)
  4. save the results to a cache CSV so we never look up the same string twice

Output: data/rxnorm_map.csv with columns drug_string, ingredient, rxcui
(ingredient is blank when RxNav finds no match). Multi-ingredient products
get their ingredients joined with " / " (e.g. "HYDROCODONE / ACETAMINOPHEN").

Usage (from repo root, needs internet):
    python -m src.rxnorm_map
"""

import csv
import difflib
import re
import time

import requests

from src import config

RXNAV = "https://rxnav.nlm.nih.gov/REST"

# ---------------------------------------------------------------------------
# Cleaning: turn a raw drug string into something RxNav can match
# ---------------------------------------------------------------------------
# Words that describe the form or packaging, not the drug itself.
FORM_WORDS = r"""TABLETS?|TABS?|CAPSULES?|CAPS?|INJECTION|INJ|SOLUTION|SOLN?|SUSPENSION|SUSP|
    ORAL|CREAM|OINTMENT|GEL|PATCH|SPRAY|SYRUP|DROPS?|EXTENDED|RELEASE|ER|XR|SR|CR|DR|ODT|
    FILM|COATED|CHEWABLE|POWDER|INHALER|INHALATION|AEROSOL|VIAL|PEN|PREFILLED|SYRINGE|
    KIT|ELIXIR|LOTION|SHAMPOO|IV|IM|SC|SUBCUTANEOUS|INTRAVENOUS|TOPICAL|NASAL|OPHTHALMIC"""
FORM_RE = re.compile(rf"\b(?:{FORM_WORDS.replace(chr(10), '').replace(' ', '')})\b")

# Doses like "20MG", "0.5 MG/ML", "100 UNITS", "5%"
DOSE_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:MG|MCG|UG|G|ML|L|IU|UNITS?|MEQ|MMOL|%)(?:\s*/\s*\d*(?:\.\d+)?\s*(?:ML|L|G|MG|H|HR|DOSE|ACTUATION))?\b"
)

# Salt names that RxNorm drops at the ingredient level
SALT_RE = re.compile(
    r"\b(?:HYDROCHLORIDE|HCL|SODIUM|POTASSIUM|CALCIUM|MAGNESIUM|SULFATE|SULPHATE|MESYLATE|"
    r"MALEATE|TARTRATE|SUCCINATE|ACETATE|CITRATE|PHOSPHATE|BESYLATE|FUMARATE|BROMIDE|"
    r"HYDROBROMIDE|DIHYDRATE|MONOHYDRATE|TRIHYDRATE|ANHYDROUS)\b"
)


def clean_drug_string(raw: str) -> str:
    """Uppercase, remove doses, dosage forms, brackets, and extra punctuation."""
    if raw is None:
        return ""
    s = str(raw).upper()
    # Combination products: SrLC writes "A; B", FAERS prod_ai writes "A\B". Make both "A / B".
    s = re.sub(r"[;\\]", " / ", s)
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)      # drop anything in brackets
    s = DOSE_RE.sub(" ", s)
    s = FORM_RE.sub(" ", s)
    s = re.sub(r"[^A-Z0-9/\-\+ ]", " ", s)       # keep letters, digits, / - +
    s = re.sub(r"\s*[/\+]\s*", " / ", s)         # normalise combo separators
    s = re.sub(r"\s+", " ", s).strip(" /-")
    return s


def strip_salts(s: str) -> str:
    """Second try: remove salt names ('METFORMIN HYDROCHLORIDE' -> 'METFORMIN')."""
    return re.sub(r"\s+", " ", SALT_RE.sub(" ", s)).strip(" /-")


# ---------------------------------------------------------------------------
# RxNav lookups
# ---------------------------------------------------------------------------
def _get(path: str, params: dict) -> dict:
    """GET from RxNav with simple retry. RxNav allows ~20 requests/second."""
    for attempt in range(3):
        try:
            r = requests.get(f"{RXNAV}/{path}", params=params, timeout=30)
            if r.ok:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(1 + attempt)
    return {}


def find_rxcui(term: str) -> str | None:
    """Exact match first, then RxNav's 'approximate match' search."""
    data = _get("rxcui.json", {"name": term, "search": 2})       # 2 = exact or normalized
    ids = data.get("idGroup", {}).get("rxnormId", [])
    if ids:
        return ids[0]
    # Approximate match (handles typos like "ATORVASTATN"). RxNav's score isn't on a fixed
    # scale, so instead of trusting it, we only accept a candidate whose name actually looks
    # like what we searched for.
    data = _get("approximateTerm.json", {"term": term, "maxEntries": 3})
    for c in data.get("approximateGroup", {}).get("candidate", []) or []:
        rxcui = c.get("rxcui")
        if not rxcui:
            continue
        name = c.get("name") or (_get(f"rxcui/{rxcui}/properties.json", {})
                                 .get("properties") or {}).get("name", "")
        if similar(term, name):
            return rxcui
    return None


def similar(a: str, b: str, cutoff: float = 0.8) -> bool:
    """True if two drug names are nearly the same, or one is the start of the other
    (e.g. "ATORVASTATIN" vs "ATORVASTATIN CALCIUM 20 MG ORAL TABLET")."""
    a, b = clean_drug_string(a), clean_drug_string(b)
    if not a or not b:
        return False
    if b.startswith(a + " ") or a.startswith(b + " "):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= cutoff


def ingredients_for(rxcui: str) -> list[str]:
    """Walk from any RxNorm concept (brand, pill, etc.) to its ingredient(s).

    If the concept already IS an ingredient (term type "IN"), return its own name:
    RxNav doesn't list a concept as "related" to itself, so asking for related
    ingredients of an ingredient comes back empty.
    """
    props = _get(f"rxcui/{rxcui}/properties.json", {}).get("properties") or {}
    if props.get("tty") == "IN" and props.get("name"):
        return [props["name"].upper()]
    data = _get(f"rxcui/{rxcui}/related.json", {"tty": "IN"})
    names = []
    for group in data.get("relatedGroup", {}).get("conceptGroup", []) or []:
        for c in group.get("conceptProperties", []) or []:
            names.append(c["name"].upper())
    return sorted(set(names))


def lookup(clean: str) -> tuple[str, str]:
    """Return (ingredient, rxcui) for one cleaned string, or ('', '').

    Combination products ("A / B") are looked up one part at a time, and the
    ingredients are joined in alphabetical order, so the same combination always
    gets the same name whether it came from FAERS or a label.
    """
    if " / " in clean:
        ings, ids = set(), []
        for part in clean.split(" / "):
            ing, rxcui = lookup(part.strip())
            if not ing:
                return "", ""                      # one part unknown -> don't guess
            ings.update(ing.split(" / "))
            ids.append(rxcui)
        return " / ".join(sorted(ings)), "+".join(ids)
    for term in dict.fromkeys([clean, strip_salts(clean)]):   # try as-is, then without salts
        if not term:
            continue
        rxcui = find_rxcui(term)
        if rxcui:
            ings = ingredients_for(rxcui)
            if ings:
                return " / ".join(ings), rxcui
    return "", ""


# ---------------------------------------------------------------------------
# Pull the most common drug strings out of the database
# ---------------------------------------------------------------------------
def top_drug_strings(con, n: int) -> list[tuple[str, int]]:
    """Most frequent cleaned drug strings among suspect drugs.

    prod_ai (active ingredient) is much cleaner than drugname, but older
    quarters don't have it, so we fall back to drugname.
    """
    cols = {r[0] for r in con.execute("DESCRIBE drug_raw").fetchall()}
    ai = "NULLIF(TRIM(prod_ai), '')" if "prod_ai" in cols else "NULL"
    roles = ", ".join(f"'{r}'" for r in config.SUSPECT_ROLES)
    rows = con.execute(f"""
        SELECT COALESCE({ai}, drugname) AS s, COUNT(*) AS n
        FROM drug_raw
        WHERE UPPER(TRIM(role_cod)) IN ({roles})
        GROUP BY 1 ORDER BY n DESC
    """).fetchall()

    # Different raw strings can clean to the same thing, so add their counts.
    counts: dict[str, int] = {}
    for s, n_rows in rows:
        c = clean_drug_string(s)
        if c:
            counts[c] = counts.get(c, 0) + n_rows
    return sorted(counts.items(), key=lambda kv: -kv[1])[:n]


# ---------------------------------------------------------------------------
# Cache: read what we already looked up, append new results
# ---------------------------------------------------------------------------
def check_rxnav() -> None:
    """Quick live check before a long run: an ingredient name and a brand name must both match."""
    for term, want in [("ATORVASTATIN", "ATORVASTATIN"), ("LIPITOR", "ATORVASTATIN")]:
        got = lookup(term)[0]
        status = "ok" if want in got else "FAILED"
        print(f"  RxNav check: {term!r} -> {got!r} [{status}]")
        if status == "FAILED":
            raise RuntimeError("RxNav lookups aren't working. Check your internet connection, "
                               "and send the output above.")


def load_cache() -> dict[str, tuple[str, str]]:
    if not config.RXNORM_CACHE.exists():
        return {}
    with open(config.RXNORM_CACHE, newline="", encoding="utf-8") as f:
        return {r["drug_string"]: (r["ingredient"], r["rxcui"]) for r in csv.DictReader(f)}


def main():
    import duckdb

    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    strings = top_drug_strings(con, config.TOP_N_DRUG_STRINGS)
    con.close()

    total_rows = sum(n for _, n in strings)
    check_rxnav()                                # stop early if lookups don't work at all
    cache = load_cache()
    # Look up strings we've never tried, AND retry ones that failed before (blank ingredient).
    # New results are appended to the cache file; when it's read, later rows win.
    todo = [s for s, _ in strings if not cache.get(s, ("", ""))[0]]
    print(f"{len(strings):,} drug strings, {len(todo):,} to look up (new or previously unmatched)")

    # Append to the cache as we go, so a crash loses at most one lookup.
    new_file = not config.RXNORM_CACHE.exists()
    config.RXNORM_CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(config.RXNORM_CACHE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["drug_string", "ingredient", "rxcui"])
        for i, s in enumerate(todo, 1):
            try:
                ing, rxcui = lookup(s)
            except Exception as e:               # one odd answer from RxNav shouldn't stop the run
                print(f"    {s!r}: lookup error ({e}), skipped")
                ing, rxcui = "", ""
            cache[s] = (ing, rxcui)
            w.writerow([s, ing, rxcui])
            time.sleep(0.06)                     # stay under RxNav's rate limit
            if i % 500 == 0:
                print(f"  {i:,}/{len(todo):,}")
                f.flush()

    # How much of FAERS did we cover? (Report this number to the TA.)
    matched_rows = sum(n for s, n in strings if cache.get(s, ("", ""))[0])
    print(f"Matched {matched_rows / total_rows:.1%} of suspect-drug rows "
          f"(among the top {len(strings):,} strings)")


if __name__ == "__main__":
    main()
