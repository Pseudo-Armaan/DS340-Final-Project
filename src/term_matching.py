"""
Step 6c: match extracted names to the same vocabularies FAERS uses.

  - drug text   -> RxNorm ingredient (same cleaning + cache as rxnorm_map.py)
  - side effect -> MedDRA Preferred Term (PT) -> High Level Term (HLT) and SMQs

Side effect matching tries, in order:
  1. the LLM's MedDRA guess, exact match on any PT or LLT name
  2. the text as written, exact match
  3. the same after removing filler words ("risk of", "severe", ...)
  4. fuzzy match (very similar spelling) among terms that share a word

If MedDRA files are missing, we match against the PT names that appear in FAERS,
which are MedDRA PTs anyway.
"""

import difflib
import re
from collections import defaultdict

import pandas as pd

from src.rxnorm_map import clean_drug_string, load_cache, lookup

FILLER = re.compile(
    r"\b(?:RISK OF|RISKS OF|INCREASED|SEVERE|SERIOUS|POTENTIAL|POSSIBLE|CASES OF|REPORTS OF|"
    r"DRUG[- ]INDUCED|ACUTE|NEW ONSET|THE|AND|OR|WITH)\b")

FUZZY_CUTOFF = 0.88


def norm_term(s: str) -> str:
    s = re.sub(r"[^A-Z0-9 ]", " ", str(s or "").upper())
    return re.sub(r"\s+", " ", s).strip()


class TermMatcher:
    """Maps free-text side effects to MedDRA PTs."""

    def __init__(self, term_pt: pd.DataFrame):
        # term name (normalised) -> PT name
        self.exact = {norm_term(t): p for t, p in zip(term_pt["term_name"], term_pt["pt_name"])}
        # word -> term names that contain it (makes fuzzy search fast)
        self.by_word = defaultdict(set)
        for t in self.exact:
            for w in t.split():
                if len(w) >= 4:
                    self.by_word[w].add(t)

    def match(self, *texts: str) -> tuple[str, str]:
        """Return (pt_name, how) or ('', 'none')."""
        cands = [norm_term(t) for t in texts if t]
        for c in cands:                                   # 1-2: exact
            if c in self.exact:
                return self.exact[c], "exact"
        for c in cands:                                   # 3: without filler words
            c2 = norm_term(FILLER.sub(" ", c))
            if c2 in self.exact:
                return self.exact[c2], "exact_clean"
        for c in cands:                                   # 4: fuzzy among terms sharing a word
            c2 = norm_term(FILLER.sub(" ", c))
            pool = set()
            for w in c2.split():
                pool |= self.by_word.get(w, set())
            best = difflib.get_close_matches(c2, list(pool), n=1, cutoff=FUZZY_CUTOFF)
            if best:
                return self.exact[best[0]], "fuzzy"
        return "", "none"


def match_drugs(drug_texts: pd.Series, online: bool = True) -> pd.Series:
    """Drug text -> ingredient. Uses the RxNorm cache; looks up new names online if allowed."""
    cache = load_cache()
    out = {}
    for raw in drug_texts.dropna().unique():
        c = clean_drug_string(raw)
        if c in cache:
            out[raw] = cache[c][0]
        elif online:
            out[raw] = lookup(c)[0]
            cache[c] = (out[raw], "")
        else:
            out[raw] = ""
    return drug_texts.map(out).fillna("")


def add_matches(key: pd.DataFrame, matcher: TermMatcher, meddra: dict,
                online: bool = True) -> pd.DataFrame:
    """Add ingredient, pt, hlt, and smqs columns to the extracted answer key."""
    key = key.copy()
    key["ingredient"] = match_drugs(key["drug_text"], online=online)

    pts = [matcher.match(g, t) for g, t in zip(key["meddra_guess"], key["side_effect_text"])]
    key["pt"] = [p for p, _ in pts]
    key["pt_match"] = [h for _, h in pts]

    hlt = dict(zip(meddra["pt_hlt"]["pt_name"], meddra["pt_hlt"]["hlt_name"]))
    smq = meddra["pt_smq"].groupby("pt_name")["smq_name"].apply(lambda s: " | ".join(sorted(s)))
    key["hlt"] = key["pt"].map(hlt).fillna("")
    key["smqs"] = key["pt"].map(smq).fillna("")
    return key


def to_level_rows(key: pd.DataFrame, levels: list[str]) -> pd.DataFrame:
    """One row per (regulator, ingredient, level, event, label_month) for the targets.

    One PT can sit in several SMQs, so one label change can give several SMQ rows.
    """
    ok = key[(key["ingredient"] != "") & (key["pt"] != "")].copy()
    ok["label_month"] = pd.to_datetime(ok["label_date"]).dt.to_period("M").dt.to_timestamp()
    parts = []
    if "PT" in levels:
        parts.append(ok.assign(level="PT", event=ok["pt"]))
    if "HLT" in levels:
        h = ok[ok["hlt"] != ""]
        parts.append(h.assign(level="HLT", event=h["hlt"]))
    if "SMQ" in levels:
        s = ok[ok["smqs"] != ""].assign(event=lambda d: d["smqs"].str.split(r" \| "))
        parts.append(s.explode("event").assign(level="SMQ"))
    if not parts:
        return pd.DataFrame(columns=["regulator", "ingredient", "level", "event", "label_month"])
    rows = pd.concat(parts, ignore_index=True)
    rows = rows[["regulator", "ingredient", "level", "event", "label_month"]]
    # If the same pair is added twice (e.g. two sections), keep the earliest date.
    return (rows.groupby(["regulator", "ingredient", "level", "event"], as_index=False)
                ["label_month"].min())
