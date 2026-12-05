"""
Step 3: load the MedDRA side effect hierarchy.

FAERS already names each reaction with a MedDRA Preferred Term (PT), e.g.
"HEPATOTOXICITY". Labels often use other words ("liver injury"). To match them
we need the hierarchy:

    Lowest Level Term (LLT)  ->  Preferred Term (PT)  ->  High Level Term (HLT)
                                         \
                                          ->  SMQ (standard group, e.g. "Drug related hepatic disorders")

MedDRA needs a (free for academics) subscription. Put its ASCII files in
data/meddra/. If the files are missing, everything still runs at the PT level only.

Files used (names from the standard MedDRA ASCII release, '$'-delimited, no header):
    llt.asc        llt_code $ llt_name $ pt_code $ ...
    mdhier.asc     pt_code $ hlt_code $ hlgt_code $ soc_code $ pt_name $ hlt_name $
                   hlgt_name $ soc_name $ soc_abbrev $ null $ pt_soc_code $ primary_soc_fg $
    smq_list.asc   smq_code $ smq_name $ smq_level $ ...
    smq_content.asc smq_code $ term_code $ term_level $ term_scope $ ...
Check these column orders against your release's "ASCII File Structure" document.
"""

import pandas as pd

from src import config


def _read_asc(name: str, cols: dict[int, str]) -> pd.DataFrame | None:
    """Read one MedDRA .asc file, keeping only the columns we name (by position)."""
    path = config.MEDDRA_DIR / name
    if not path.exists():
        return None
    df = pd.read_csv(path, sep="$", header=None, dtype=str, encoding="latin-1",
                     keep_default_na=False, quoting=3)
    df = df[list(cols)].rename(columns=cols)
    for c in df.columns:
        df[c] = df[c].str.strip()
    return df


def load_meddra() -> dict[str, pd.DataFrame]:
    """Return lookup tables. Any table may be empty if the files are missing.

    pt_hlt:  pt_name, hlt_name        (one row per PT, using its primary SOC path)
    pt_smq:  pt_name, smq_name        (a PT can be in many SMQs)
    term_pt: term_name, pt_name       (every LLT and PT name -> its PT; used to read label text)
    """
    out = {
        "pt_hlt": pd.DataFrame(columns=["pt_name", "hlt_name"]),
        "pt_smq": pd.DataFrame(columns=["pt_name", "smq_name"]),
        "term_pt": pd.DataFrame(columns=["term_name", "pt_name"]),
    }

    # --- PT -> HLT (primary path only, so each PT has exactly one HLT) ---
    hier = _read_asc("mdhier.asc", {0: "pt_code", 1: "hlt_code", 4: "pt_name",
                                     5: "hlt_name", 11: "primary_soc_fg"})
    if hier is None:
        print("MedDRA files not found: running at PT level only.")
        return out
    hier = hier[hier["primary_soc_fg"].str.upper() == "Y"]
    hier["pt_name"] = hier["pt_name"].str.upper()
    hier["hlt_name"] = hier["hlt_name"].str.upper()
    out["pt_hlt"] = hier[["pt_name", "hlt_name"]].drop_duplicates("pt_name")
    pt_code_to_name = dict(zip(hier["pt_code"], hier["pt_name"]))

    # --- every LLT and PT name -> PT name (labels may use either) ---
    llt = _read_asc("llt.asc", {1: "llt_name", 2: "pt_code"})
    terms = [pd.DataFrame({"term_name": hier["pt_name"], "pt_name": hier["pt_name"]})]
    if llt is not None:
        llt["pt_name"] = llt["pt_code"].map(pt_code_to_name)
        llt = llt.dropna(subset=["pt_name"])
        terms.append(pd.DataFrame({"term_name": llt["llt_name"].str.upper(),
                                   "pt_name": llt["pt_name"]}))
    out["term_pt"] = pd.concat(terms).drop_duplicates("term_name")

    # --- PT -> SMQ (only PT-level members, in the scopes we chose) ---
    smq_list = _read_asc("smq_list.asc", {0: "smq_code", 1: "smq_name"})
    smq_content = _read_asc("smq_content.asc", {0: "smq_code", 1: "term_code",
                                               2: "term_level", 3: "term_scope"})
    if smq_list is not None and smq_content is not None:
        sc = smq_content[smq_content["term_level"] == "4"]                    # 4 = PT level
        sc = sc[sc["term_scope"].isin([str(s) for s in config.SMQ_SCOPES])]
        sc = sc.merge(smq_list, on="smq_code")
        sc["pt_name"] = sc["term_code"].map(pt_code_to_name)
        sc = sc.dropna(subset=["pt_name"])
        out["pt_smq"] = (sc.assign(smq_name=sc["smq_name"].str.upper())
                           [["pt_name", "smq_name"]].drop_duplicates())

    print(f"MedDRA: {len(out['pt_hlt']):,} PTs, {len(out['term_pt']):,} terms, "
          f"{len(out['pt_smq']):,} PT-SMQ links")
    return out


def event_levels(meddra: dict[str, pd.DataFrame]) -> list[str]:
    """Which grouping levels we can actually use, given the files we have."""
    levels = ["PT"]
    if len(meddra["pt_hlt"]):
        levels.append("HLT")
    if len(meddra["pt_smq"]):
        levels.append("SMQ")
    return levels
