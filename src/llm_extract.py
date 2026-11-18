"""
LLM helper: read free text from labels and signal reports, return structured JSON.

The LLM is only used to READ text (pull out drug and side effect names). It is
never used to predict anything, because it has already seen the label changes
on the internet, which would leak the answer into our test.

Every answer is saved in data/llm_cache.jsonl, keyed by a hash of the prompt.
Rerunning the pipeline costs nothing and gives the same answers.

Needs: pip install anthropic, and an ANTHROPIC_API_KEY environment variable.
"""

import hashlib
import json
import re

from src import config

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
FDA_PROMPT = """You are reading one safety-related labeling change for a US prescription drug.

Drug: {drug}
Label section: {section}
Change text:
\"\"\"{text}\"\"\"

List every adverse reaction or safety risk that this change NEWLY ADDS to the label.
Do not list: rewording of risks already there, dosing changes, drug interactions with no new
adverse reaction, pregnancy/lactation wording, or monitoring advice with no new reaction.

Return ONLY a JSON list. Each item:
  {{"side_effect": "<the reaction as written>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "is_new_risk": true or false}}
Return [] if nothing new is added."""

PRAC_PROMPT = """You are reading part of a European Medicines Agency PRAC "recommendations on signals" document.

Text:
\"\"\"{text}\"\"\"

For every safety signal discussed in this text, return one item. Skip signals that are
cut off at the start or end of the text.

Return ONLY a JSON list. Each item:
  {{"substances": ["<active substance>", ...],
    "signal": "<the adverse reaction the signal is about>",
    "meddra_pt": "<closest MedDRA Preferred Term, in English>",
    "label_update": true if PRAC recommended updating the product information
                    (SmPC / package leaflet), otherwise false}}
Return [] if there are no complete signals."""


# ---------------------------------------------------------------------------
# Cache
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


class LLM:
    """Wraps the Anthropic API with a disk cache. Pass `client=` to swap in a fake for tests."""

    def __init__(self, client=None):
        self.cache = _load_cache()
        self._client = client

    @property
    def client(self):
        if self._client is None:
            import anthropic                     # imported here so tests don't need it
            self._client = anthropic.Anthropic()
        return self._client

    def ask(self, prompt: str) -> str:
        k = _key(prompt)
        if k in self.cache:
            return self.cache[k]
        msg = self.client.messages.create(
            model=config.LLM_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        answer = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        self.cache[k] = answer
        config.LLM_CACHE.parent.mkdir(parents=True, exist_ok=True)
        with open(config.LLM_CACHE, "a", encoding="utf-8") as f:
            f.write(json.dumps({"key": k, "answer": answer}) + "\n")
        return answer

    def ask_json_list(self, prompt: str) -> list[dict]:
        """Ask, then pull the JSON list out of the answer. Bad JSON -> empty list."""
        return parse_json_list(self.ask(prompt))


def parse_json_list(answer: str) -> list[dict]:
    m = re.search(r"\[.*\]", answer, flags=re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    return [d for d in data if isinstance(d, dict)]
