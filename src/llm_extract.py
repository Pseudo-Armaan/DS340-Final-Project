"""
LLM helper: read free text from labels and signal reports, return structured JSON.

Uses OpenAI's API (the API behind ChatGPT). The model is set in config.LLM_MODEL.

The LLM is only used to READ text (pull out drug and side effect names). It is
never used to predict anything, because it has already seen the label changes
on the internet, which would leak the answer into our test.

Every answer is saved in data/llm_cache.jsonl, keyed by a hash of the model name
and the prompt. Rerunning the pipeline costs nothing and gives the same answers.

Needs: pip install openai, and an OPENAI_API_KEY environment variable
(create one at platform.openai.com; API use is billed separately from ChatGPT Plus).
"""

import difflib
import hashlib
import json
import re

from src import config

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
FDA_PROMPT = """You are reading one safety-related labeling change for a US prescription drug, from the
FDA "Drug Safety-related Labeling Changes" database. Text the FDA marked as newly added is
shown as [NEW: ...]; removed text as [REMOVED: ...]. Often the whole text is the new wording,
or a short summary of what changed.

Drug: {drug}
Date of change: {date}
Label section: {section}
Change text:
\"\"\"{text}\"\"\"

List each DISTINCT adverse reaction or safety risk that this change NEWLY ADDS to the label.

Rules:
- One item per distinct risk. If the change describes one condition together with its
  symptoms, manifestations or complications (e.g. vasculitis presenting as rash, hematuria
  and glomerulonephritis), list ONLY the condition (vasculitis), not each manifestation.
- Do not list outcomes on their own ("death", "hospitalization", "fatal outcome"); list the
  reaction that leads to them (e.g. "fatal liver failure" -> liver failure).
- If [NEW: ...] markers appear, only list reactions whose DESCRIPTION is inside them. If only a
  heading or subheading is marked new (e.g. "[NEW: Life-threatening Respiratory Depression]")
  and the paragraph under it is not, the label is being reorganized: that risk is NOT new.
  Without markers, only list reactions this change adds, not ones it mentions as known.
- Do not list risks that are only mentioned while explaining a safety program (e.g. REMS:
  "to ensure that the benefits outweigh the risks of addiction..."), or standard class
  wording that is repeated rather than added.
- Do not list who should not take the drug ("patients with known hypersensitivity to X",
  "patients with hyperkalemia"); list only harms the drug causes.
- If the change only says WHICH PATIENTS are at higher risk of toxicities the label already
  describes (e.g. "patients with liver test abnormalities are at increased risk for severe
  neutropenia, infections..."), those toxicities are NOT new risks. List a reaction only if
  the reaction itself is being added.
- Ignore lists that only point to other parts of the label, such as "The following adverse
  reactions are described elsewhere in the labeling" or entries ending in "[see Warnings and
  Precautions (5.x)]". Those risks are already on the label; the change just refers to them.
- Do not list things that are not harms to the patient: loss of effect, treatment failure,
  drug resistance, return of symptoms, misuse, abuse or accidental exposure/ingestion,
  medication errors, or lab-value cutoffs used as rules for dosing or contraindication
  (e.g. "do not give if neutrophils < 1500 cells/mm3").
- Do not list: rewording of risks already there, dosing changes, contraception or pregnancy
  timing changes, drug interactions with no new adverse reaction, or monitoring advice with
  no new reaction.

Most changes add 0 to 3 risks. Return ONLY a JSON list. Each item:
  {{"side_effect": "<the reaction as written>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "is_new_risk": true or false,
    "evidence": "<an EXACT quote of at most 200 characters from the change text that shows
                 this risk is being added>"}}
Return [] if nothing new is added."""

# Used only if a page's layout can't be read (see srlc_pages.parse_changes).
FDA_PAGE_PROMPT = """You are reading part of the FDA "Drug Safety-related Labeling Changes" page for one
US prescription drug. The page lists label changes by date (MM/DD/YYYY) and by label section.
Text the FDA marked as newly added is shown as [NEW: ...]; removed text as [REMOVED: ...].

Drug: {drug}
Page text:
\"\"\"{text}\"\"\"

For every dated label change in this text, list each adverse reaction or safety risk that the
change NEWLY ADDS. Use the [NEW: ...] markers to tell new text from old text.
Do not list: rewording of risks already there, dosing changes, drug interactions with no new
adverse reaction, pregnancy/lactation wording, or monitoring advice with no new reaction.
Skip changes that are cut off at the start or end of the text.

Return ONLY a JSON list. Each item:
  {{"date": "<MM/DD/YYYY of that label change>",
    "section": one of "Boxed Warning", "Contraindications", "Warnings and Precautions",
               "Adverse Reactions", "Drug Interactions", "Use in Specific Populations", "PCI/PI/MG",
    "side_effect": "<the reaction as written>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "is_new_risk": true or false}}
Return [] if nothing new is added."""

PRAC_PROMPT = """You are reading part of a European Medicines Agency PRAC "recommendations on signals" document.

Text:
\"\"\"{text}\"\"\"

Signals in section 1 ("Recommendations for update of the product information") led to label
updates. Signals in section 2 (supplementary information) and section 3 (other
recommendations) did not, unless the text says otherwise.

For every safety signal discussed in this text, return ONE item (a signal about several
substances is still one item, with all its substances listed). The "signal" is the single
adverse reaction the signal is about, not its symptoms. Skip signals that are cut off at
the start or end of the text. If a signal covers a drug class (e.g. "DPP-4
inhibitors") and a footnote lists the substances, list those substances.

Return ONLY a JSON list. Each item:
  {{"substances": ["<active substance>", ...],
    "signal": "<the adverse reaction the signal is about>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "label_update": true if PRAC recommended updating the product information
                    (SmPC / package leaflet), otherwise false,
    "is_adverse_reaction": true if the signal is a harm to patients (a side effect or
                    safety risk); false if it is e.g. interference with lab tests, a study
                    result, or a restriction on use with no new reaction,
    "evidence": "<an EXACT quote of at most 200 characters: the sentence that gives PRAC's
                 recommendation for this signal (e.g. that the product information should be
                 updated), NOT just the signal's heading>"}}
Return [] if there are no complete signals."""

# Instructions sent with every request: keeps the model answering in plain JSON.
SYSTEM = ("You extract structured data from drug safety documents. "
          "Answer with a JSON list only, no explanation and no markdown.")


# ---------------------------------------------------------------------------
# Cache: one JSON line per answer, so a crash loses at most one call
# ---------------------------------------------------------------------------
def _key(prompt: str) -> str:
    return hashlib.sha256(f"{config.LLM_MODEL}\n{prompt}".encode()).hexdigest()


def _load_cache() -> dict[str, str]:
    cache = {}
    if config.LLM_CACHE.exists():
        with open(config.LLM_CACHE, encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                cache[row["key"]] = row["answer"]
    return cache


# ---------------------------------------------------------------------------
# The LLM wrapper
# ---------------------------------------------------------------------------
class LLM:
    """Wraps the OpenAI API with a disk cache. Pass `client=` to swap in a fake for tests."""

    def __init__(self, client=None):
        self.cache = _load_cache()
        self._client = client
        self.calls = self.cached = 0              # API calls made / answers taken from the cache
        self.tokens_in = self.tokens_out = 0      # tokens billed in this run

    @property
    def client(self):
        # Imported here so the tests (and every other step) run without the openai package.
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI()              # reads OPENAI_API_KEY from the environment
        return self._client

    def ask(self, prompt: str) -> str:
        """Send one prompt and return the model's text answer (from the cache if we have it)."""
        k = _key(prompt)
        if k in self.cache:
            self.cached += 1
            return self.cache[k]

        # OpenAI's Responses API: `instructions` is the system message, `input` is our prompt.
        resp = self.client.responses.create(
            model=config.LLM_MODEL,
            instructions=SYSTEM,
            input=prompt,
            max_output_tokens=config.LLM_MAX_OUTPUT_TOKENS,
        )
        answer = resp.output_text or ""
        self.calls += 1
        usage = getattr(resp, "usage", None)      # what OpenAI billed for this call
        if usage is not None:
            self.tokens_in += getattr(usage, "input_tokens", 0) or 0
            self.tokens_out += getattr(usage, "output_tokens", 0) or 0

        # Save the answer before returning it.
        self.cache[k] = answer
        config.LLM_CACHE.parent.mkdir(parents=True, exist_ok=True)
        with open(config.LLM_CACHE, "a", encoding="utf-8") as f:
            f.write(json.dumps({"key": k, "model": config.LLM_MODEL, "answer": answer}) + "\n")
        return answer

    def cost(self) -> float:
        """Estimated dollars spent in this run (cached answers are free)."""
        return (self.tokens_in * config.LLM_PRICE_IN + self.tokens_out * config.LLM_PRICE_OUT) / 1e6

    def report(self) -> str:
        return (f"LLM: {self.calls:,} API calls, {self.cached:,} answers from the cache, "
                f"{self.tokens_in:,} input + {self.tokens_out:,} output tokens, "
                f"about ${self.cost():.2f} this run")

    def ask_json_list(self, prompt: str) -> list[dict]:
        """Ask, then pull the JSON list out of the answer. Bad JSON -> empty list."""
        return parse_json_list(self.ask(prompt))


# ---------------------------------------------------------------------------
# Evidence: check the model's quote really is in the text, and show the text around it
# ---------------------------------------------------------------------------
def _simplify(text: str) -> tuple[str, list[int]]:
    """Lowercase letters and digits only (markers removed, spaces collapsed), plus where each
    kept character came from in the original text. Used to match quotes loosely while still
    being able to show the ORIGINAL text around the match."""
    text = str(text or "")
    drop = [False] * len(text)
    for m in re.finditer(r"\[(NEW|REMOVED):|\]", text, flags=re.I):   # hide the markers
        for i in range(m.start(), m.end()):
            drop[i] = True
    out, where, space = [], [], True
    for i, ch in enumerate(text):
        if drop[i] or not ch.isalnum():
            if not space:
                out.append(" ")
                where.append(i)
                space = True
            continue
        out.append(ch.lower())
        where.append(i)
        space = False
    return "".join(out), where


def locate_evidence(quote: str, text: str, width: int = 700,
                    after: int | None = None) -> tuple[str, bool]:
    """Return (original text around the quote, whether the quote was found).

    Matching ignores case, punctuation and [NEW: ...] markers, in three tries:
      1. the whole quote, or its first / last 50 characters, as one exact stretch
      2. most of the quote (60%+) as one continuous stretch (e.g. "&" written for "and")
      3. most of the quote's three-word phrases (60%+) appear in the text, which handles
         quotes that skip words with "..." or put pieces together
    The passage returned is the ORIGINAL text, with its [NEW: ...] markers: `width` characters
    around the match, or, if `after` is given, a little before and `after` characters after it.
    If nothing matches, the start of the text is returned and the row is flagged False.
    """
    text = str(text or "")
    t, where = _simplify(text)
    q = re.sub(r"\s+", " ", _simplify(re.sub(r"\.{3,}|\u2026", " ", str(quote or "")))[0]).strip()

    def passage(i: int, n: int) -> str:
        a, b = where[i], where[min(i + n, len(where)) - 1] + 1
        if after is None:
            lo, hi = max(0, a - width // 2), min(len(text), b + width // 2)
        else:
            lo, hi = max(0, a - 200), min(len(text), a + after)
        return ("..." if lo else "") + text[lo:hi] + ("..." if hi < len(text) else "")

    if len(q) < 15 or not t:
        return text[:width * 2], False
    # 1. exact stretch
    for probe in dict.fromkeys([q, q[:50].strip(), q[-50:].strip()]):
        if len(probe) >= 15:
            i = t.find(probe)
            if i >= 0:
                return passage(i, len(probe)), True
    # 2. most of it in one continuous stretch
    m = difflib.SequenceMatcher(None, t, q, autojunk=False).find_longest_match(0, len(t), 0, len(q))
    if m.size >= max(15, 0.6 * len(q)):
        return passage(m.a, m.size), True
    # 3. most of its three-word phrases appear in the text
    qw, tw = q.split(), t.split()
    if len(qw) >= 4:
        q3 = {tuple(qw[i:i + 3]) for i in range(len(qw) - 2)}
        starts, pos = {}, 0
        for i in range(len(tw) - 2):
            starts.setdefault(tuple(tw[i:i + 3]), pos)
            pos += len(tw[i]) + 1
        hits = [starts[g] for g in q3 if g in starts]
        if len(hits) >= 0.6 * len(q3):
            return passage(min(hits), len(q)), True
    return text[:width * 2], False


# ---------------------------------------------------------------------------
# Parsing: find the JSON list even if the model wraps it in extra text
# ---------------------------------------------------------------------------
def parse_json_list(answer: str) -> list[dict]:
    m = re.search(r"\[.*\]", answer, flags=re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    return [d for d in data if isinstance(d, dict)]
