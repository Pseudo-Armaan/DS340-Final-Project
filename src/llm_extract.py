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

List every adverse reaction or safety risk that this change NEWLY ADDS to the label.
Do not list: rewording of risks already there, dosing changes, contraception or pregnancy
timing changes, drug interactions with no new adverse reaction, or monitoring advice with
no new reaction.

Return ONLY a JSON list. Each item:
  {{"side_effect": "<the reaction as written>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "is_new_risk": true or false}}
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

For every safety signal discussed in this text, return one item. Skip signals that are
cut off at the start or end of the text. If a signal covers a drug class (e.g. "DPP-4
inhibitors") and a footnote lists the substances, list those substances.

Return ONLY a JSON list. Each item:
  {{"substances": ["<active substance>", ...],
    "signal": "<the adverse reaction the signal is about>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "label_update": true if PRAC recommended updating the product information
                    (SmPC / package leaflet), otherwise false,
    "is_adverse_reaction": true if the signal is a harm to patients (a side effect or
                    safety risk); false if it is e.g. interference with lab tests, a study
                    result, or a restriction on use with no new reaction}}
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
