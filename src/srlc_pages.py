"""
Step 6a-1: download each drug's SrLC page (the text of its label changes).

The SrLC CSV exports only list drugs: name, active ingredient, application number,
supplement date, and a Link. The actual changes (which section, what text was added)
are on the page behind each Link. This step:

  1. reads every CSV in data/srlc/ and collects the unique drug pages
     (each drug's page shows its full history, so we only need it once)
  2. downloads each page into data/srlc/pages/<DrugNameID>.html
     (already-downloaded pages are skipped, so you can stop and restart)
  3. turns a page into plain text for the LLM, marking the FDA's underlined text
     (= newly added text) as [NEW: ...] and struck-through text as [REMOVED: ...]

If the download doesn't work (the FDA site sometimes needs a browser session),
open a Link in your browser, save the page (Cmd+S, "Web Page, HTML Only") as
data/srlc/pages/<DrugNameID>.html, and the rest of the pipeline uses it the same way.

Usage (needs internet):
    python -m src.srlc_pages
"""

import re
import time
from html.parser import HTMLParser

import pandas as pd
import requests

from src import config

PAGES_DIR = config.SRLC_DIR / "pages"
BASE = "https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/"
HEADERS = {"User-Agent": "Mozilla/5.0 (DS340 student research project)"}


# ---------------------------------------------------------------------------
# 1. The list of drugs, from the CSV exports
# ---------------------------------------------------------------------------
def read_srlc_list() -> pd.DataFrame:
    """One row per unique drug page: drug_id, drug_name, active_ingredient, link."""
    files = sorted(config.SRLC_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No SrLC CSVs in {config.SRLC_DIR}.")
    df = pd.concat([pd.read_csv(f, dtype=str).assign(source_file=f.name) for f in files],
                   ignore_index=True).fillna("")
    need = {"Drug Name", "Active Ingredient", "Link"}
    if not need <= set(df.columns):
        raise ValueError(f"Expected columns {sorted(need)}, found {list(df.columns)}")

    df["drug_id"] = df["Link"].str.extract(r"DrugNameID=(\d+)", expand=False)
    df = df.dropna(subset=["drug_id"]).drop_duplicates("drug_id")
    out = pd.DataFrame({"drug_id": df["drug_id"], "drug_name": df["Drug Name"],
                        "active_ingredient": df["Active Ingredient"], "link": df["Link"]})
    print(f"  SrLC: {len(out):,} unique drug pages listed in {len(files)} CSV files")
    return out.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. Download the pages
# ---------------------------------------------------------------------------
def page_path(drug_id: str):
    return PAGES_DIR / f"{drug_id}.html"


def looks_like_drug_page(html: str, drug_name: str) -> bool:
    """The real page mentions the drug; the search form (what you get on failure) doesn't."""
    return drug_name.split()[0].upper() in html.upper() if drug_name else len(html) > 5000


def fetch_pages(drugs: pd.DataFrame, delay: float = 1.0) -> None:
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update(HEADERS)
    session.get(BASE, timeout=60)                  # opens a session, like a browser would

    todo = drugs[[not page_path(i).exists() for i in drugs["drug_id"]]]
    print(f"  {len(drugs) - len(todo):,} pages already saved, {len(todo):,} to download")
    bad = 0
    for n, r in enumerate(todo.itertuples(index=False), 1):
        try:
            html = session.get(r.link, timeout=60).text
        except requests.RequestException as e:
            print(f"    {r.drug_name}: download failed ({e})")
            continue
        if not looks_like_drug_page(html, r.drug_name):
            bad += 1
            # If the first pages all fail, the site isn't giving us drug pages: stop early.
            if bad >= 5 and bad == n:
                raise RuntimeError(
                    "The FDA site returned the search form instead of drug pages. Save a few "
                    "pages from your browser into data/srlc/pages/ (see the top of this file) "
                    "and send one to check the format.")
            continue
        page_path(r.drug_id).write_text(html, encoding="utf-8")
        time.sleep(delay)                          # be polite to the FDA server
        if n % 100 == 0:
            print(f"    {n:,}/{len(todo):,}")
    print(f"  Done. {bad} pages didn't look like drug pages and were skipped.")


# ---------------------------------------------------------------------------
# 3. HTML -> text, keeping the FDA's "new text is underlined" marking
# ---------------------------------------------------------------------------
class _TextMaker(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section"}
    SKIP = {"script", "style", "head", "nav", "noscript"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        style = dict(attrs).get("style") or ""
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "u" or "underline" in style:
            self.out.append(" [NEW: ")
        elif tag in ("s", "strike", "del") or "line-through" in style:
            self.out.append(" [REMOVED: ")
        elif tag in self.BLOCK:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in ("u", "s", "strike", "del"):
            self.out.append("] ")
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    p = _TextMaker()
    p.feed(html)
    text = "".join(p.out)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\[(NEW|REMOVED): \s*\]", "", text)        # empty markers
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def load_page_texts(drugs: pd.DataFrame) -> pd.DataFrame:
    """Add a `page_text` column for every drug whose page was saved."""
    texts = [html_to_text(page_path(i).read_text(encoding="utf-8", errors="replace"))
             if page_path(i).exists() else "" for i in drugs["drug_id"]]
    out = drugs.assign(page_text=texts)
    out = out[out["page_text"] != ""]
    print(f"  {len(out):,} drug pages ready to read")
    return out


def main():
    fetch_pages(read_srlc_list())


if __name__ == "__main__":
    main()
