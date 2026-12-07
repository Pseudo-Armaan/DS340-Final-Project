"""
Smoke tests on fake data: checks every step after the DuckDB counting works
end to end, without internet, an API key, or the real FAERS files.

    python tests/test_pipeline.py

What it does:
  1. unit checks for drug cleaning, side effect matching, and PRAC dates
  2. FDA + EMA extraction with a fake LLM that returns canned JSON
  3. a fake pair_month table (60 drugs x 25 side effects x 135 months) with a few
     planted "real" side effects whose reports rise before their label change
  4. the full milestone analysis on it, writing plots and tables to outputs/test_milestone/
"""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402

# Point every data path at a temporary folder so the test never touches real data.
TMP = Path(tempfile.mkdtemp())
config.RXNORM_CACHE = TMP / "rxnorm_map.csv"
config.LLM_CACHE = TMP / "llm_cache.jsonl"
config.SRLC_DIR = TMP / "srlc"

from src.answer_key_ema import extract_ema, meeting_end_date  # noqa: E402
from src.answer_key_fda import changes_to_read, chunk_in_range, extract_fda  # noqa: E402
from src.srlc_pages import html_to_text, parse_changes, read_srlc_list  # noqa: E402
from src.evaluate_baselines import alarm_onsets, lead_times, sustained_lead  # noqa: E402
from src.handcheck import make_sample  # noqa: E402
from src.llm_extract import LLM, parse_json_list  # noqa: E402
from src.milestone_report import plot_example, plot_sweep, run_level, write_readme  # noqa: E402
from src.rxnorm_map import clean_drug_string, strip_salts  # noqa: E402
from src.signals import add_disproportionality  # noqa: E402
from src.targets import add_label_targets, add_signal_target  # noqa: E402
from src.term_matching import TermMatcher, add_matches, to_level_rows  # noqa: E402


# ---------------------------------------------------------------------------
# 1. Unit checks
# ---------------------------------------------------------------------------
def test_rxnav_logic():
    """RxNorm lookup with a fake RxNav: ingredient names, brand names, and combinations."""
    import src.rxnorm_map as rx
    fake = {
        ("rxcui.json", "ATORVASTATIN"): {"idGroup": {"rxnormId": ["83367"]}},
        ("rxcui.json", "LIPITOR"): {"idGroup": {"rxnormId": ["153165"]}},
        ("rxcui.json", "METFORMIN"): {"idGroup": {"rxnormId": ["6809"]}},
        ("rxcui.json", "PIOGLITAZONE"): {"idGroup": {"rxnormId": ["33738"]}},
        "rxcui/83367/properties.json": {"properties": {"tty": "IN", "name": "atorvastatin"}},
        "rxcui/6809/properties.json": {"properties": {"tty": "IN", "name": "metformin"}},
        "rxcui/33738/properties.json": {"properties": {"tty": "IN", "name": "pioglitazone"}},
        "rxcui/153165/properties.json": {"properties": {"tty": "BN", "name": "Lipitor"}},
        "rxcui/153165/related.json": {"relatedGroup": {"conceptGroup": [
            {"tty": "IN", "conceptProperties": [{"name": "atorvastatin"}]}]}},
    }

    # Approximate matches, with decimal scores like the real RxNav returns.
    fake[("approx", "ATORVASTATN")] = {"approximateGroup": {"candidate": [
        {"rxcui": "83367", "score": "17.33513750920296", "rank": "1", "name": "atorvastatin"}]}}
    fake[("approx", "ZZQX")] = {"approximateGroup": {"candidate": [
        {"rxcui": "999", "score": "3.1", "rank": "1", "name": "zinc oxide"}]}}

    def fake_get(path, params):
        if path == "rxcui.json":
            return fake.get((path, params["name"]), {})
        if path == "approximateTerm.json":
            return fake.get(("approx", params["term"]), {})
        return fake.get(path, {})

    real_get, rx._get = rx._get, fake_get
    try:
        assert rx.lookup("ATORVASTATIN")[0] == "ATORVASTATIN"          # the bug this fixes
        assert rx.lookup("LIPITOR")[0] == "ATORVASTATIN"               # brand -> ingredient
        assert rx.lookup("METFORMIN / PIOGLITAZONE")[0] == "METFORMIN / PIOGLITAZONE"
        assert rx.lookup("NOT A DRUG")[0] == ""
        assert rx.lookup("ATORVASTATN")[0] == "ATORVASTATIN"          # typo, decimal score
        assert rx.lookup("ZZQX")[0] == ""                             # unrelated suggestion rejected
        assert rx.similar("ATORVASTATIN", "atorvastatin calcium 20 MG Oral Tablet")
        rx.check_rxnav()
    finally:
        rx._get = real_get
    print("rxnav logic ok")


def test_units():
    assert clean_drug_string("LIPITOR 20MG TABS") == "LIPITOR"
    assert clean_drug_string("atorvastatin calcium (generic)") == "ATORVASTATIN CALCIUM"
    assert strip_salts("ATORVASTATIN CALCIUM") == "ATORVASTATIN"
    assert clean_drug_string("Hydrocodone/APAP 5 mg/325 mg") == "HYDROCODONE / APAP"
    assert clean_drug_string("METFORMIN HCL ER 500 MG") == "METFORMIN HCL"
    # Combination products: SrLC uses ";", FAERS uses "\\"
    assert clean_drug_string("METFORMIN HYDROCHLORIDE; PIOGLITAZONE HYDROCHLORIDE") == \
        "METFORMIN HYDROCHLORIDE / PIOGLITAZONE HYDROCHLORIDE"
    assert clean_drug_string("HYDROCODONE BITARTRATE\\ACETAMINOPHEN") == "HYDROCODONE BITARTRATE / ACETAMINOPHEN"

    # SrLC pages: underlined = new text, struck = removed, scripts dropped
    t = html_to_text("<html><script>x=1</script><h3>Warnings and Precautions</h3>"
                     "<p>Old risk. <u>Pancreatitis has been reported.</u> <s>Gone.</s></p></html>")
    assert "[NEW: Pancreatitis has been reported.]" in t and "[REMOVED: Gone.]" in t and "x=1" not in t
    assert chunk_in_range("changed 05/10/2019") and not chunk_in_range("changed 05/10/2026")
    assert chunk_in_range("no dates here")

    m = TermMatcher(pd.DataFrame({
        "term_name": ["HEPATOTOXICITY", "LIVER INJURY", "PANCREATITIS", "ACUTE PANCREATITIS",
                      "STEVENS-JOHNSON SYNDROME"],
        "pt_name": ["HEPATOTOXICITY", "DRUG-INDUCED LIVER INJURY", "PANCREATITIS",
                    "PANCREATITIS ACUTE", "STEVENS-JOHNSON SYNDROME"]}))
    assert m.match("", "Liver injury")[0] == "DRUG-INDUCED LIVER INJURY"
    assert m.match("", "risk of pancreatitis") == ("PANCREATITIS", "exact_clean")
    assert m.match("", "Stevens Johnson syndrom")[1] == "fuzzy"
    assert m.match("", "hair loss") == ("", "none")

    assert meeting_end_date("prac-recommendations-signals-adopted-28-31-october-2024-prac_en.pdf") \
        == pd.Timestamp(2024, 10, 31)
    assert meeting_end_date("Adopted at the 31 October - 3 November 2022 PRAC meeting") \
        == pd.Timestamp(2022, 11, 3)

    from src.llm_extract import locate_evidence
    text = ("Intro text. " * 50 + "Anaphylaxis: [NEW: Cases of anaphylaxis and angioedema] have been "
            "reported. " + "More. " * 50)
    for q in ["Cases of anaphylaxis and angioedema have been reported.",          # quote without markers
              "[NEW: Cases of anaphylaxis and angioedema] have been reported",    # quote with markers
              "cases of anaphylaxis & angioedema have been reported",             # small change
              "Cases of anaphylaxis and angioedema have been reported in post-marketing use."]:  # longer
        passage, found = locate_evidence(q, text)
        assert found, q
        # The ORIGINAL text is shown, with its case and [NEW: ...] markers.
        assert "[NEW: Cases of anaphylaxis and angioedema]" in passage and len(passage) < len(text), passage
    assert locate_evidence("Something the model made up entirely, nothing like it.", text)[1] is False

    # Quotes that skip words with "..." (the Exelon / Tyvaso misfires).
    exelon = ("Postmarketing Experience: The following adverse reactions have been identified: "
              "[NEW: seizures], nightmares, [NEW: tachycardia], hallucinations and skin reactions. "
              "Because these reactions are reported voluntarily from a population of uncertain size.")
    for q in ["The following adverse reactions have been identified: seizures ... tachycardia, hallucinations",
              "adverse reactions have been identified\u2026 nightmares, tachycardia, hallucinations and skin reactions",
              "identified: seizures, nightmares, tachycardia, hallucinations"]:
        assert locate_evidence(q, exelon)[1], q

    # EMA: with after=..., the passage runs on past the heading to the recommendation.
    prac = ("Sofosbuvir - Dysglycaemia. " + "Background text. " * 20 +
            "Recommendation: the product information should be updated to add dysglycaemia.")
    passage, found = locate_evidence("Sofosbuvir - Dysglycaemia", prac, after=1800)
    assert found and "product information should be updated" in passage

    # Contraindications are not read; the harm sections are.
    from src.answer_key_fda import is_safety_section
    assert not is_safety_section("Contraindications")
    assert all(is_safety_section(x) for x in ["Boxed Warning", "Warnings and Precautions",
                                               "Adverse Reactions", "Warnings", "Precautions"])
    assert parse_json_list('Here you go:\n[{"side_effect": "x"}]') == [{"side_effect": "x"}]
    assert parse_json_list("no json") == []
    print("units ok")


# ---------------------------------------------------------------------------
# 2. Extraction with a fake LLM
# ---------------------------------------------------------------------------
FAKE_PAGE_HEAD = ('<div id="ex1" class="modal"><table><tr><td><u>Underlines</u></td>'
                  '<td>Warnings and Precautions</td></tr></table></div>')


class FakeClient:
    """Mimics openai.OpenAI().responses.create() with canned answers."""

    class _Msg:
        def __init__(self, text):
            self.output_text = text
            self.usage = type("U", (), {"input_tokens": 1000, "output_tokens": 100})()

    def __init__(self):
        self.responses = self
        self.calls = 0

    def create(self, model, instructions, input, max_output_tokens):
        self.calls += 1
        p = input
        if "PRAC" in p:
            return self._Msg(json.dumps([
                {"substances": ["drug07"], "signal": "Pancreatitis", "meddra_pt": "PANCREATITIS",
                 "label_update": True},
                {"substances": ["drug08"], "signal": "Headache", "meddra_pt": "HEADACHE",
                 "label_update": False},
                {"substances": ["drug09"], "signal": "Assay interference", "meddra_pt": "",
                 "label_update": True, "is_adverse_reaction": False}]))
        if "Date of change" in p:                     # one-change prompt (normal path)
            return self._Msg(json.dumps([
                {"side_effect": "liver injury", "meddra_pt": "DRUG-INDUCED LIVER INJURY", "is_new_risk": True,
                 "evidence": "Liver injury has been reported."},
                {"side_effect": "rewording", "meddra_pt": "", "is_new_risk": False}]))
        return self._Msg(json.dumps([                 # whole-page prompt (fallback path)
            {"date": "05/10/2019", "section": "Warnings and Precautions", "side_effect": "liver injury",
             "meddra_pt": "DRUG-INDUCED LIVER INJURY", "is_new_risk": True},
            {"date": "05/10/2019", "section": "Warnings and Precautions", "side_effect": "rewording",
             "meddra_pt": "", "is_new_risk": False},
            {"date": "03/01/2026", "section": "Adverse Reactions", "side_effect": "too late",
             "meddra_pt": "HEADACHE", "is_new_risk": True},
            {"date": "05/10/2019", "section": "Use in Specific Populations", "side_effect": "wrong section",
             "meddra_pt": "HEADACHE", "is_new_risk": True}]))


def test_extraction():
    client = FakeClient()
    llm = LLM(client=client)
    page = (FAKE_PAGE_HEAD +
            '<h3 class="background_text accordion-header ui-accordion-header">05/10/2019</a> <small>(SUPPL-7)</small></h3>'
            '<div class="ui-accordion-content"><h4> 5 Warnings and Precautions </h4><strong>Hepatotoxicity</strong>'
            '<div style="background-color:#fff; margin-left:15px;"><p><u>Liver injury has been reported.</u></p></div>'
            '<h4> 6 Adverse Reactions </h4><strong>Postmarketing</strong>'
            '<div style="background-color:#fff;"><p><u>Liver injury has been reported.</u></p></div>'
            '<h4> 8 Use in Specific Populations </h4><strong>Pregnancy</strong>'
            '<div style="background-color:#fff;"><p>Not a safety section.</p></div></div>'
            '<h3 class="accordion-header">03/01/2026</a></h3><div class="ui-accordion-content">'
            '<h4> 6 Adverse Reactions </h4><div style="background-color:#fff;"><p>Too late.</p></div></div>')
    todo = changes_to_read(page)
    assert len(todo) == 2 and todo.iloc[0]["section"] == "Warnings and Precautions", todo
    assert "[NEW: Liver injury has been reported.]" in todo.iloc[0]["text"]
    pages = pd.DataFrame({"drug_id": ["1"], "drug_name": ["BRANDX"], "active_ingredient": ["drug03"],
                          "html": [page]})
    calls_before = client.calls
    fda = extract_fda(llm, pages)
    assert client.calls - calls_before == 2, "only the two in-range safety changes should be sent"
    # Same risk in Warnings and Adverse Reactions on one date -> one row, the more serious section.
    assert len(fda) == 1 and fda.iloc[0]["section"] == "Warnings and Precautions", fda
    assert fda.iloc[0]["evidence_found"] and "[NEW: Liver injury has been reported.]" in fda.iloc[0]["source_text"]
    # Only the 2019, safety-section, new-risk item survives the filters.
    assert len(fda) == 1 and fda.iloc[0]["side_effect_text"] == "liver injury", fda
    assert fda.iloc[0]["label_date"] == pd.Timestamp(2019, 5, 10)

    ema = extract_ema(llm, docs=[("prac-recommendations-signals-adopted-8-11-june-2020-prac_en.pdf",
                                  "Signal of pancreatitis with drug07 ...")])
    assert len(ema) == 1 and ema.iloc[0]["label_date"] == pd.Timestamp(2020, 6, 11)

    # Cost tracking: 1,000 input + 100 output tokens per fake call at $1 / $5 per million.
    assert llm.calls >= 2 and abs(llm.cost() - llm.calls * (1000 * 1 + 100 * 5) / 1e6) < 1e-12
    assert "API calls" in llm.report()

    # The cache means a second run makes no new API calls.
    n = client.calls
    extract_fda(LLM(client=client), pages)
    assert client.calls == n, "cache not used"

    # Drug matching offline from a tiny RxNorm cache, then MedDRA levels.
    pd.DataFrame({"drug_string": ["DRUG03", "DRUG07"], "ingredient": ["DRUG03", "DRUG07"],
                  "rxcui": ["1", "2"]}).to_csv(config.RXNORM_CACHE, index=False)
    meddra = {
        "term_pt": pd.DataFrame({"term_name": ["DRUG-INDUCED LIVER INJURY", "PANCREATITIS"],
                                 "pt_name": ["DRUG-INDUCED LIVER INJURY", "PANCREATITIS"]}),
        "pt_hlt": pd.DataFrame({"pt_name": ["DRUG-INDUCED LIVER INJURY", "PANCREATITIS"],
                                "hlt_name": ["HEPATIC INJURIES", "ACUTE AND CHRONIC PANCREATITIS"]}),
        "pt_smq": pd.DataFrame({"pt_name": ["DRUG-INDUCED LIVER INJURY", "DRUG-INDUCED LIVER INJURY"],
                                "smq_name": ["DRUG RELATED HEPATIC DISORDERS", "LIVER RELATED INVESTIGATIONS"]}),
    }
    key = add_matches(pd.concat([fda, ema]), TermMatcher(meddra["term_pt"]), meddra, online=False)
    assert (key["ingredient"] != "").all() and (key["pt"] != "").all()
    lv = to_level_rows(key, ["PT", "HLT", "SMQ"])
    assert set(lv["level"]) == {"PT", "HLT", "SMQ"} and (lv["level"] == "SMQ").sum() == 2
    assert len(make_sample(key, n=2)) == 2
    print("extraction ok")


# ---------------------------------------------------------------------------
# 3. Fake pair_month data with planted true side effects
# ---------------------------------------------------------------------------
def fake_pair_month(seed=0, n_drugs=60, n_events=25):
    rng = np.random.default_rng(seed)
    months = pd.date_range(config.FIRST_MONTH, config.LAST_MONTH, freq="MS")
    T = len(months)
    drugs = [f"DRUG{i:02d}" for i in range(n_drugs)]
    events = [f"EVENT{j:02d}" for j in range(n_events)]

    # Each drug and event has a background reporting rate; cases pile up over time.
    drug_rate = rng.uniform(5, 60, n_drugs)
    event_share = rng.dirichlet(np.ones(n_events) * 2)
    t = np.arange(T)

    # Planted signals: from `start`, reports of this pair grow fast; label comes `lag` months later.
    planted = []
    for k in range(40):
        i, j = rng.integers(n_drugs), rng.integers(n_events)
        start = rng.integers(30, T - 40)
        lag = int(rng.integers(6, 30))
        planted.append((i, j, start, start + lag))

    monthly = drug_rate[:, None, None] * event_share[None, :, None] * np.ones(T)[None, None, :]
    for i, j, start, _ in planted:
        monthly[i, j, start:] *= 1 + 0.6 * (t[start:] - start)
    new_cases = rng.poisson(monthly * 0.3)
    a = new_cases.cumsum(axis=2)                                     # cumulative cases

    # Cases have ~1.6 side effects each. "Other drugs" add 1.5x as many cases again,
    # with the same mix of side effects, so an ordinary pair has PRR close to 1.
    drug_n = a.sum(axis=1) / 1.6
    other = 1.5 * drug_n.sum(axis=0)
    event_n = a.sum(axis=0) + event_share[:, None] * other[None, :] * 1.6
    total_n = drug_n.sum(axis=0) + other

    I, J, M = np.meshgrid(np.arange(n_drugs), np.arange(n_events), np.arange(T), indexing="ij")
    pm = pd.DataFrame({
        "ingredient": np.array(drugs)[I.ravel()], "level": "PT", "event": np.array(events)[J.ravel()],
        "month": months[M.ravel()], "a": a.ravel(),
        "drug_n": np.ceil(drug_n[I.ravel(), M.ravel()]).astype(int),
        "event_n": np.ceil(event_n[J.ravel(), M.ravel()]).astype(int),
        "total_n": np.ceil(total_n[M.ravel()]).astype(int),
    })
    pm["event_n"] = np.maximum(pm["event_n"], pm["a"])
    pm["drug_n"] = np.maximum(pm["drug_n"], pm["a"])
    pm = pm[pm["a"] > 0]
    pm["a_serious"] = (pm["a"] * 0.4).astype(int)
    pm["a_hp"] = (pm["a"] * 0.5).astype(int)
    pm["a_consumer"] = pm["a"] - pm["a_hp"]

    rows = []
    for k, (i, j, _, lab) in enumerate(planted):
        if lab < T and months[lab].year >= config.LABEL_START_YEAR:
            rows.append({"regulator": "FDA" if k % 2 == 0 else "EMA", "ingredient": drugs[i],
                         "level": "PT", "event": events[j], "label_month": months[lab]})
    key_levels = (pd.DataFrame(rows).groupby(["regulator", "ingredient", "level", "event"], as_index=False)
                  ["label_month"].min())
    return pm.reset_index(drop=True), key_levels


# ---------------------------------------------------------------------------
# 4. Analysis checks
# ---------------------------------------------------------------------------
def test_targets_and_warnings():
    months = pd.date_range("2014-01-01", "2016-12-01", freq="MS")
    df = pd.DataFrame({"ingredient": "D", "level": "PT", "event": "E", "month": months,
                       "a": 5, "drug_n": 100, "event_n": 50, "total_n": 10000})
    df["signal"] = df["month"] >= "2016-03-01"
    s = add_signal_target(df)
    # Feb 2015 is 13 months before Mar 2016 -> 0; Mar 2015 is 12 months before -> 1.
    assert s.loc[s["month"] == "2015-02-01", "y_signal"].item() == 0
    assert s.loc[s["month"] == "2015-03-01", "y_signal"].item() == 1
    assert np.isnan(s.loc[s["month"] == "2016-03-01", "y_signal"].item())      # already a signal
    assert np.isnan(s.loc[s["month"] == "2014-06-01", "y_signal"].item())      # warm-up period

    key = pd.DataFrame({"regulator": ["FDA"], "ingredient": ["D"], "level": ["PT"], "event": ["E"],
                        "label_month": [pd.Timestamp("2016-06-01")]})
    lab = add_label_targets(s, key)
    assert lab.loc[lab["month"] == "2016-05-01", "y_label_FDA"].item() == 1
    assert np.isnan(lab.loc[lab["month"] == "2016-06-01", "y_label_FDA"].item())   # already labeled

    onset = alarm_onsets(lab, lab["signal"])
    assert onset.sum() == 1 and lab.loc[onset, "month"].item() == pd.Timestamp("2016-03-01")
    lt = lead_times(lab, lab["signal"], key)
    assert lt["lead"].item() == 3                                    # Mar 2016 -> Jun 2016

    # Sustained lead: an old warning that switched off does not count; a gap ends the run.
    def lead_of(on_gaps):
        fl = pd.DataFrame({"ingredient": "D", "level": "PT", "event": "E",
                           "label_month": pd.Timestamp("2020-01-01"),
                           "month": [pd.Timestamp("2020-01-01") - pd.DateOffset(months=g) for g in on_gaps]})
        out = sustained_lead(fl)["lead"]
        return out.item() if len(out) else None
    assert lead_of([1, 2, 3, 5, 6, 40]) == 3          # run 1..3, broken at 4
    assert lead_of([4, 5, 6]) == 6                    # last warning 4 months before -> caught
    assert lead_of([13, 14, 50]) is None              # nothing on in the last 12 months -> missed
    assert lead_of(list(range(1, 80))) == 60          # capped at the lookback
    print("targets and warnings ok")


def test_full_report():
    pm, key_levels = fake_pair_month()
    print(f"fake data: {len(pm):,} rows, {len(key_levels)} planted label changes")

    # Small groups on purpose, so the group-by-group method is really exercised.
    res = run_level(pm, key_levels, "PT", max_rows=20000)
    print(f"  (processed in groups of ~20,000 rows)")

    # --- the group-by-group results must match the all-at-once calculation ---
    from src.evaluate_baselines import auprc_table, rule_sweep, target_precision_table
    from src.splits import describe_splits
    full = add_label_targets(add_signal_target(add_disproportionality(pm)).reset_index(drop=True),
                             key_levels).reset_index(drop=True)
    targets = ["y_signal"] + [c for c in full.columns if c.startswith("y_label_")]

    exact = auprc_table(full, targets, "PT").set_index(["target", "test_year", "score"])
    got = res["auprc"].set_index(["target", "test_year", "score"])
    diff = (exact["auprc"] - got.loc[exact.index, "auprc"]).abs().max()
    assert diff < 0.01, f"AUPRC differs by {diff}"
    assert (exact["positives"] == got.loc[exact.index, "positives"]).all()
    p100 = (exact["precision_at_100"] - got.loc[exact.index, "precision_at_100"]).abs().max()
    assert p100 < 0.03, f"precision@100 differs by {p100}"          # ties can order differently

    exact_sw = rule_sweep(full, key_levels, "PT").set_index(["regulator", "rule", "cutoff"]).sort_index()
    got_sw = res["rule_sweep"].set_index(["regulator", "rule", "cutoff"]).sort_index()
    for c in ["label_changes", "warnings", "catch_rate", "median_lead_months", "warning_precision",
              "false_alarms_per_drug_year"]:
        a, b = exact_sw[c].astype(float), got_sw.loc[exact_sw.index, c].astype(float)
        assert ((a - b).abs().fillna(0) < 1e-9).all() and (a.isna() == b.isna()).all(), c

    exact_sp = pd.concat([describe_splits(full["month"], full[t]).assign(target=t) for t in targets])
    m = exact_sp.merge(res["splits"], on=["target", "test_year"], suffixes=("", "_g"))
    for c in ["train_rows", "train_pos", "test_rows", "test_pos"]:
        assert (m[c] == m[c + "_g"]).all(), c

    exact_tp = target_precision_table(full, key_levels, "PT")
    both = exact_tp.merge(res["target_precision"], on=["regulator", "test_year"], suffixes=("", "_g"))
    ok = both["cutoff"].notna() & both["cutoff_g"].notna()
    # The cutoff is "the lowest score with >= 50% precision". Precision goes up and down, and the
    # group-by-group version treats nearly equal scores as ties, so the crossing can land a few
    # rows apart: cutoffs agree within a few %, and the test precision they give must match.
    assert (both["cutoff"].isna() == both["cutoff_g"].isna()).all()
    assert ((both.loc[ok, "cutoff"] / both.loc[ok, "cutoff_g"] - 1).abs() < 0.05).all()
    assert ((both.loc[ok, "test_precision"] - both.loc[ok, "test_precision_g"]).abs().fillna(0) < 0.05).all()
    print(f"  group-by-group results match the all-at-once ones (max AUPRC difference {diff:.5f})")

    # --- the report files ---
    out = config.ROOT / "outputs" / "test_milestone"
    out.mkdir(parents=True, exist_ok=True)
    plot_sweep(res["rule_sweep"], out / "lead_vs_false_alarms.png")
    example = plot_example(res, key_levels, "PT", out)
    tables = {k: res[k] for k in ["splits", "auprc", "rule_sweep", "target_precision"]}
    write_readme(out, tables, example)

    sweep = res["rule_sweep"]
    prr2 = sweep[(sweep["rule"] == "PRR") & (sweep["cutoff"] == 2.0) & (sweep["regulator"] == "ANY")].iloc[0]
    print(sweep[["regulator", "rule", "cutoff", "catch_rate", "median_lead_months",
                 "warning_precision", "false_alarms_per_drug_year"]].head(10).to_string(index=False))
    auprc = res["auprc"].groupby(["target", "score"])["auprc"].mean().unstack()
    print(auprc.round(3).to_string())

    assert prr2["catch_rate"] > 0.3, prr2
    assert prr2["median_lead_months"] >= 1
    base = res["auprc"].query("target == 'y_label_ANY' and score == 'prr_lo'")
    assert (base["auprc"] > base["base_rate"] * 3).all()
    assert example and (out / example).exists()
    assert (out / "lead_vs_false_alarms.png").exists() and (out / "README.md").exists()
    print(f"report ok -> {out}")


def test_real_files():
    """Checks on the real SrLC CSV and PRAC PDF, if they are in tests/real_files/."""
    import shutil
    real = Path(__file__).parent / "real_files"
    csvs, pdfs = sorted(real.glob("*.csv")), sorted(real.glob("*.pdf"))
    if not csvs and not pdfs and not list(real.glob("*.html")):
        print("real files: none in tests/real_files/, skipped")
        return
    if csvs:
        config.SRLC_DIR.mkdir(parents=True, exist_ok=True)
        for f in csvs:
            shutil.copy(f, config.SRLC_DIR / f.name)
        drugs = read_srlc_list()
        assert len(drugs) > 0 and drugs["drug_id"].str.isdigit().all()
        print(f"real SrLC: {len(drugs)} drug pages, e.g. {drugs.iloc[0]['drug_name']} -> {drugs.iloc[0]['link'][-30:]}")
    for f in sorted(real.glob("*.html")):
        html = f.read_text(encoding="utf-8", errors="replace")
        changes = parse_changes(html)
        todo = changes_to_read(html)
        assert changes, f"no changes found in {f.name}"
        assert "Underlines" not in " ".join(c["text"] for c in changes), "Guide pop-up leaked in"
        print(f"real SrLC page {f.name}: {len(changes)} changes on the page, "
              f"{len(todo)} to send to the LLM -> " +
              "; ".join(f"{r.date} {r.section}" for r in todo.itertuples()))
    for f in pdfs:
        from src.answer_key_ema import chunks, meeting_end_date, pdf_text
        text = pdf_text(f)
        date = meeting_end_date(f.name) or meeting_end_date(text[:3000])
        assert date is not None and len(text) > 1000
        print(f"real PRAC: {f.name[:60]}... -> meeting {date.date()}, "
              f"{len(text):,} chars, {len(chunks(text))} chunks")


if __name__ == "__main__":
    test_real_files()
    test_rxnav_logic()
    test_units()
    test_extraction()
    test_targets_and_warnings()
    test_full_report()
    print("\nALL TESTS PASSED")
