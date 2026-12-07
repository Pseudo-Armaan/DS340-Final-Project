"""
Step 12b (stretch): GNN "family score" for every drug + side effect pair. It is a
FEATURE for the main models (src/train_gbm.py), not a model of its own.

Idea: if a drug's class-mates carry a side effect on their label, or the drug carries
related side effects, the pair is more likely to be labelled next.

Graph, rebuilt for every row year Y' so that it only holds what was known in time:
    drug - PT     SIDER 4.1 side effects (label text as of Oct 2015, which is before
                  every split's training cutoff)
                  + answer-key label changes with label_month <= Dec Y'-2
    drug - ATC    ATC level-4 class of the ingredient (RxNav RxClass, keyed by the same
                  RxNorm ingredient names as the rest of the pipeline)
    PT   - HLT    MedDRA hierarchy (primary path)
Why Dec Y'-2 for a row in year Y': the row must never see its own future label (that
would be the answer), and for test year Y the graph may only hold labels from before
that split's training cutoff, Dec Y-2 (leakage rule 4). Using the same 2-year lag for
every row keeps fit, calib and test rows built the same way.

Model: LightGCN. Each node has a learnable vector; two rounds of normalised neighbour
averaging; score(drug, PT) = sigmoid(dot product). Trained as link prediction on the
drug-PT edges: every epoch 20% of them are hidden from message passing and must be told
apart from random drug-PT pairs.

HLT and SMQ scores: the max over the PTs in the group.

Output: data/gnn_family_{level}.npz with drugs, events, years, scores[year, drug, event].

Usage:
    python -m src.gnn_family              # all levels (needs data/faers.duckdb)
"""

import gzip
import json
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from src import config

SIDER_DIR = config.DATA / "sider"
SIDER_FILES = {"meddra_all_se.tsv.gz": "http://sideeffects.embl.de/media/download/meddra_all_se.tsv.gz",
               "drug_names.tsv": "http://sideeffects.embl.de/media/download/drug_names.tsv"}
ATC_CACHE = config.DATA / "atc_classes.csv"
RXCLASS_URL = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json"
LEVELS_FILE = config.DATA / "answer_key_levels.csv"
LABEL_LAG_YEARS = 2          # row year Y' sees labels up to Dec Y'-2
YEARS = list(range(2013, config.LABEL_END_YEAR + 1))

DIM, LAYERS, EPOCHS, LR, L2 = 32, 2, 150, 0.01, 1e-4
HIDE_SHARE, NEG_PER_POS = 0.2, 5


def out_path(level: str):
    return config.DATA / f"gnn_family_{level}.npz"


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
def download_sider() -> None:
    SIDER_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in SIDER_FILES.items():
        path = SIDER_DIR / name
        if not path.exists():
            print(f"  downloading {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "ds340-research-client"})
            with urllib.request.urlopen(req, timeout=120) as r:
                path.write_bytes(r.read())


def sider_edges(ingredients: set[str]) -> pd.DataFrame:
    """(ingredient, pt) from SIDER, for our ingredients only (exact name match, upper case)."""
    download_sider()
    names = pd.read_csv(SIDER_DIR / "drug_names.tsv", sep="\t", header=None, names=["cid", "name"])
    names["ingredient"] = names["name"].str.upper().str.strip()
    with gzip.open(SIDER_DIR / "meddra_all_se.tsv.gz", "rt") as f:
        se = pd.read_csv(f, sep="\t", header=None,
                         names=["cid", "cid_stereo", "umls_label", "term_type", "umls_meddra", "term"])
    se = se[se["term_type"] == "PT"].merge(names[["cid", "ingredient"]], on="cid")
    se = se[se["ingredient"].isin(ingredients)]
    out = pd.DataFrame({"ingredient": se["ingredient"], "pt": se["term"].str.upper().str.strip()})
    return out.drop_duplicates().reset_index(drop=True)


def atc_classes(ingredients: list[str], sleep: float = 0.06) -> pd.DataFrame:
    """(ingredient, atc4) from RxClass, single-ingredient products only. Cached in data/."""
    cache = pd.read_csv(ATC_CACHE) if ATC_CACHE.exists() else pd.DataFrame(columns=["ingredient", "atc4"])
    done = set(cache["ingredient"])
    new = []
    todo = [i for i in ingredients if i not in done]
    if todo:
        print(f"  RxClass ATC lookups: {len(todo)} ingredients")
    for ing in todo:
        q = urllib.parse.urlencode({"drugName": ing.lower(), "relaSource": "ATC"})
        req = urllib.request.Request(f"{RXCLASS_URL}?{q}", headers={"User-Agent": "ds340-research-client"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                js = json.load(r)
        except Exception as e:                     # network hiccup: leave it out, retried next run
            print(f"    {ing}: {e}")
            continue
        items = (js.get("rxclassDrugInfoList") or {}).get("rxclassDrugInfo", [])
        classes = {it["rxclassMinConceptItem"]["classId"] for it in items
                   if it["minConcept"]["name"].upper() == ing
                   and it["rxclassMinConceptItem"].get("classType") == "ATC1-4"}
        new += [{"ingredient": ing, "atc4": c} for c in sorted(classes)] or [{"ingredient": ing, "atc4": ""}]
        time.sleep(sleep)
    if new:
        cache = pd.concat([cache, pd.DataFrame(new)], ignore_index=True)
        cache.to_csv(ATC_CACHE, index=False)
    cache = cache[cache["ingredient"].isin(ingredients)]
    return cache[cache["atc4"].fillna("") != ""].reset_index(drop=True)


# ---------------------------------------------------------------------------
# LightGCN
# ---------------------------------------------------------------------------
def _norm_adj(torch, n: int, src: np.ndarray, dst: np.ndarray):
    """Symmetric normalised adjacency D^-1/2 A D^-1/2 of an undirected edge list."""
    s = np.concatenate([src, dst])
    d = np.concatenate([dst, src])
    deg = np.bincount(s, minlength=n).astype(np.float32)
    w = 1.0 / np.sqrt(deg[s] * deg[d])
    idx = torch.tensor(np.vstack([s, d]), dtype=torch.long)
    return torch.sparse_coo_tensor(idx, torch.tensor(w, dtype=torch.float32), (n, n)).coalesce()


def train_lightgcn(n_nodes: int, dp: np.ndarray, other: np.ndarray, drug_ids: np.ndarray,
                   pt_ids: np.ndarray, seed: int = config.RANDOM_SEED):
    """dp: (E, 2) drug-PT edges (node ids); other: (E', 2) fixed edges. Returns final node vectors."""
    import torch

    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    emb = torch.nn.Parameter(torch.randn(n_nodes, DIM) * 0.1)
    opt = torch.optim.Adam([emb], lr=LR)

    def propagate(adj):
        e, out = emb, emb
        for _ in range(LAYERS):
            e = torch.sparse.mm(adj, e)
            out = out + e
        return out / (LAYERS + 1)

    if len(dp) == 0:
        return emb.detach().numpy()
    for _ in range(EPOCHS):
        hide = rng.random(len(dp)) < HIDE_SHARE
        if not hide.any():
            hide[rng.integers(len(dp))] = True
        keep = np.concatenate([dp[~hide], other]) if len(other) else dp[~hide]
        z = propagate(_norm_adj(torch, n_nodes, keep[:, 0], keep[:, 1]))
        pos = dp[hide]
        neg = np.column_stack([np.repeat(pos[:, 0], NEG_PER_POS),
                               rng.choice(pt_ids, len(pos) * NEG_PER_POS)])
        pairs = torch.tensor(np.vstack([pos, neg]), dtype=torch.long)
        y = torch.cat([torch.ones(len(pos)), torch.zeros(len(neg))])
        logit = (z[pairs[:, 0]] * z[pairs[:, 1]]).sum(1)
        loss = torch.nn.functional.binary_cross_entropy_with_logits(logit, y) + L2 * emb.pow(2).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        allx = np.concatenate([dp, other]) if len(other) else dp
        return propagate(_norm_adj(torch, n_nodes, allx[:, 0], allx[:, 1])).numpy()


# ---------------------------------------------------------------------------
# Build the yearly scores
# ---------------------------------------------------------------------------
def build_scores(drugs: list[str], pts: list[str], sider: pd.DataFrame, atc: pd.DataFrame,
                 pt_hlt: pd.DataFrame, labels: pd.DataFrame, years=YEARS) -> np.ndarray:
    """scores[year, drug, pt] (float16). labels: ingredient, pt, label_month (PT level)."""
    d_id = {d: i for i, d in enumerate(drugs)}
    p_id = {p: len(drugs) + i for i, p in enumerate(pts)}
    classes = sorted(set(atc["atc4"]))
    c_id = {c: len(drugs) + len(pts) + i for i, c in enumerate(classes)}
    hlts = sorted(set(pt_hlt.loc[pt_hlt["pt_name"].isin(p_id), "hlt_name"]))
    h_id = {h: len(drugs) + len(pts) + len(classes) + i for i, h in enumerate(hlts)}
    n = len(drugs) + len(pts) + len(classes) + len(hlts)

    def pairs(df, a, ma, b, mb):
        df = df[df[a].isin(ma) & df[b].isin(mb)]
        return np.column_stack([df[a].map(ma).to_numpy(), df[b].map(mb).to_numpy()]).astype(np.int64)

    other = np.vstack([pairs(atc, "ingredient", d_id, "atc4", c_id),
                       pairs(pt_hlt, "pt_name", p_id, "hlt_name", h_id)])
    pt_ids = np.array(list(p_id.values()))
    labels = labels.copy()
    labels["label_month"] = pd.to_datetime(labels["label_month"])
    out = np.full((len(years), len(drugs), len(pts)), np.nan, dtype=np.float16)
    cache = {}
    for yi, y in enumerate(years):
        known = labels[labels["label_month"] <= pd.Timestamp(y - LABEL_LAG_YEARS, 12, 1)]
        dp_df = pd.concat([sider.rename(columns={"pt": "pt"}), known[["ingredient", "pt"]]]).drop_duplicates()
        key = len(known)                                   # same label set -> same graph
        if key not in cache:
            dp = pairs(dp_df, "ingredient", d_id, "pt", p_id)
            z = train_lightgcn(n, dp, other, np.arange(len(drugs)), pt_ids)
            logit = z[: len(drugs)] @ z[len(drugs): len(drugs) + len(pts)].T
            cache[key] = (1 / (1 + np.exp(-logit))).astype(np.float16)
            print(f"    year {y}: {len(dp):,} drug-PT edges ({len(known):,} from labels), "
                  f"{len(other):,} class/hierarchy edges")
        out[yi] = cache[key]
    return out


def group_scores(pt_scores: np.ndarray, pts: list[str], groups: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """Max over member PTs. groups: pt_name, group_name."""
    p_ix = {p: i for i, p in enumerate(pts)}
    g = groups[groups["pt_name"].isin(p_ix)]
    names = sorted(set(g["group_name"]))
    out = np.full(pt_scores.shape[:2] + (len(names),), np.nan, dtype=np.float16)
    for j, (name, members) in enumerate(g.groupby("group_name")["pt_name"]):
        cols = [p_ix[p] for p in members]
        out[:, :, names.index(name)] = np.nanmax(pt_scores[:, :, cols].astype(np.float32), axis=2)
    return out, names


def save(level: str, drugs, events, scores, years=YEARS) -> None:
    np.savez_compressed(out_path(level), drugs=np.array(drugs), events=np.array(events),
                        years=np.array(years), scores=scores)
    print(f"  wrote {out_path(level)}: {len(drugs)} drugs x {len(events)} events x {len(years)} years")


class FamilyLookup:
    """Adds the family score of each row's (drug, event, row year) to a frame."""

    def __init__(self, level: str):
        z = np.load(out_path(level), allow_pickle=False)
        self.d = {d: i for i, d in enumerate(z["drugs"])}
        self.e = {e: i for i, e in enumerate(z["events"])}
        self.years = z["years"]
        self.scores = z["scores"]

    def __call__(self, df: pd.DataFrame) -> np.ndarray:
        di = df["ingredient"].map(self.d).fillna(-1).astype(int).to_numpy()
        ei = df["event"].map(self.e).fillna(-1).astype(int).to_numpy()
        yi = np.clip(df["month"].dt.year.to_numpy() - self.years[0], 0, len(self.years) - 1)
        ok = (di >= 0) & (ei >= 0)
        out = np.full(len(df), np.nan, dtype=np.float32)
        out[ok] = self.scores[yi[ok], di[ok], ei[ok]]
        return out


def main():
    import duckdb

    from src.meddra import load_meddra

    kl = pd.read_csv(LEVELS_FILE, parse_dates=["label_month"])
    drugs = sorted(kl["ingredient"].unique())
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    con.register("want_df", pd.DataFrame({"ingredient": drugs}))
    pts = sorted(con.execute("""SELECT DISTINCT event FROM pair_month_full
                                WHERE level = 'PT' AND ingredient IN (SELECT ingredient FROM want_df)""")
                 .df()["event"])
    con.close()
    md = load_meddra()
    sider = sider_edges(set(drugs))
    atc = atc_classes(drugs)
    labels = kl[kl["level"] == "PT"].rename(columns={"event": "pt"})
    pts = sorted(set(pts) | set(labels["pt"]) | set(sider["pt"]))
    print(f"Graph: {len(drugs)} drugs ({sider['ingredient'].nunique()} in SIDER, "
          f"{atc['ingredient'].nunique()} with an ATC class), {len(pts):,} PTs")
    later = labels.merge(sider, on=["ingredient", "pt"])
    print(f"  note: {len(later):,} of {len(labels):,} answer-key PT label changes were already in SIDER (2015)")

    pt_scores = build_scores(drugs, pts, sider, atc, md["pt_hlt"], labels)
    save("PT", drugs, pts, pt_scores)
    for level, table, col in (("HLT", md["pt_hlt"], "hlt_name"), ("SMQ", md["pt_smq"], "smq_name")):
        if len(table):
            s, names = group_scores(pt_scores, pts, table.rename(columns={col: "group_name"}))
            save(level, drugs, names, s)


if __name__ == "__main__":
    main()
