"""
Step 6a-1: download each drug's SrLC page (the text of its label changes).

The SrLC CSV exports only list drugs: name, active ingredient, application number,
supplement date, and a Link. The actual changes (which section, what text was added)
are on the page behind each Link. This step:

  1. reads every CSV in data/srlc/ and collects the unique drug pages
     (each drug's page shows its full history, so we only need it once)
  2. downloads each page into data/srlc/pages/<DrugNameID>.html
     (already-downloaded pages are skipped, so you can stop and restart)
  3. reads each page's structure into one row per change:
         date (MM/DD/YYYY)  ->  section (e.g. "Warnings and Precautions")
                            ->  subheading (e.g. "Embryo-Fetal Toxicity")  ->  text
     The FDA's underlined text (= newly added text) becomes [NEW: ...] and
     struck-through text becomes [REMOVED: ...]. The "Guide" pop-up that explains
     abbreviations is skipped, since it isn't label text.

Page layout (checked on a real page, DrugNameID=115):
    <h3 class="... accordion-header ...">06/06/2016 <small>(SUPPL-1)</small></h3>
    <div class="ui-accordion-content ...">
        <h4> 5 Warnings and Precautions </h4>
        <strong>Embryo-Fetal Toxicity</strong>
        <div style="background-color:#fff; ...">  ...the change text...  </div>
        <h4> 8 Use in Specific Populations </h4> ...
    </div>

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
# 3a. Read the page structure: one row per (date, section, subheading, text)
# ---------------------------------------------------------------------------
DATE_RE = re.compile(r"\b(\d{1,2}/\d{1,2}/\d{4})\b")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


class _ChangeParser(HTMLParser):
    """Walks the page and collects each change text with its date, section and subheading."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.date = self.suppl = self.section = self.sub = ""
        self.mode = None            # what text we're collecting: "date", "section", "sub", "text"
        self.buf = []
        self.text_depth = 0         # how many <div>s deep inside a change-text box
        self.guide_depth = 0        # >0 while inside the Guide pop-up (skipped)
        self.skip = 0               # >0 inside <script>/<style>

    # -- opening tags --
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls, style = a.get("class") or "", a.get("style") or ""
        if tag in ("script", "style"):
            self.skip += 1
            return
        if self.guide_depth:
            if tag == "div":
                self.guide_depth += 1
            return
        if tag == "div" and a.get("id") == "ex1":           # the Guide pop-up
            self.guide_depth = 1
            return

        if self.text_depth:                                  # inside a change-text box
            if tag == "div":
                self.text_depth += 1
            elif tag == "u" or "underline" in style:
                self.buf.append(" [NEW: ")
            elif tag in ("s", "strike", "del") or "line-through" in style:
                self.buf.append(" [REMOVED: ")
            elif tag == "li":
                self.buf.append("\n- ")
            elif tag in ("p", "br", "tr"):
                self.buf.append("\n")
            elif tag in ("td", "th"):
                self.buf.append(" | ")
            return

        if tag == "h3" and "accordion-header" in cls:        # a new dated change
            self.mode, self.buf = "date", []
        elif tag == "h4":                                    # a label section
            self.mode, self.buf = "section", []
        elif tag == "strong" and self.section and self.mode is None:
            self.mode, self.buf = "sub", []                  # subheading under a section
        elif tag == "div" and "background-color:#fff" in style.replace(" ", "").lower():
            self.mode, self.buf, self.text_depth = "text", [], 1

    # -- closing tags --
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
            return
        if self.guide_depth:
            if tag == "div":
                self.guide_depth -= 1
            return

        if self.text_depth:
            if tag in ("u", "s", "strike", "del"):
                self.buf.append("] ")
            elif tag == "div":
                self.text_depth -= 1
                if self.text_depth == 0:                     # end of one change text
                    text = re.sub(r"\[(NEW|REMOVED): \s*\]", "", "".join(self.buf))
                    text = re.sub(r"[ \t]+", " ", text)
                    text = re.sub(r"\n\s*", "\n", text).strip()
                    if text:
                        self.rows.append({"date": self.date, "suppl": self.suppl,
                                          "section": self.section, "subheading": self.sub,
                                          "text": text})
                    self.mode, self.sub = None, ""
            return

        if tag == "h3" and self.mode == "date":
            raw = _clean("".join(self.buf))
            m = DATE_RE.search(raw)
            self.date = m.group(1) if m else ""
            s = re.search(r"\((SUPPL-\d+)\)", raw)
            self.suppl = s.group(1) if s else ""
            self.section, self.mode = "", None
        elif tag == "h4" and self.mode == "section":
            # "5 Warnings and Precautions" -> "Warnings and Precautions"
            self.section = re.sub(r"^\d+(\.\d+)*\s*", "", _clean("".join(self.buf)))
            self.mode = None
        elif tag == "strong" and self.mode == "sub":
            self.sub, self.mode = _clean("".join(self.buf)), None

    def handle_data(self, data):
        if not self.skip and not self.guide_depth and self.mode:
            self.buf.append(data)


def parse_changes(html: str) -> list[dict]:
    """All changes on one drug page: [{date, suppl, section, subheading, text}, ...]."""
    p = _ChangeParser()
    p.feed(html)
    return p.rows


# ---------------------------------------------------------------------------
# 3b. Fallback: the whole page as text (used only if the layout ever changes)
# ---------------------------------------------------------------------------
class _TextMaker(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section"}
    SKIP = {"script", "style", "head", "nav", "noscript"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        style = dict(attrs).get("style") or ""
        if tag in self.SKIP or (tag == "div" and dict(attrs).get("id") == "ex1"):
            self.skip += 1
            return
        if self.skip:                              # inside a skipped part: ignore everything
            if tag == "div":
                self.skip += 1
            return
        if tag == "u" or "underline" in style:
            self.out.append(" [NEW: ")
        elif tag in ("s", "strike", "del") or "line-through" in style:
            self.out.append(" [REMOVED: ")
        elif tag in self.BLOCK:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in self.SKIP or (self.skip and tag == "div"):
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            pass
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


def load_pages(drugs: pd.DataFrame) -> pd.DataFrame:
    """Add an `html` column for every drug whose page was saved (drops the rest)."""
    html = [page_path(i).read_text(encoding="utf-8", errors="replace")
            if page_path(i).exists() else "" for i in drugs["drug_id"]]
    out = drugs.assign(html=html)
    out = out[out["html"] != ""]
    print(f"  {len(out):,} of {len(drugs):,} drug pages saved and ready to read")
    return out


def main():
    fetch_pages(read_srlc_list())


if __name__ == "__main__":
    main()
