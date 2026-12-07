# Forecasting Drug Safety Label Changes from Adverse Event Reports

**DS340 Final Project, Fall 2026, Boston University**
Ariya Chang and Armaan Suden

---

## What this project is about

When a new drug goes on sale, nobody knows all of its side effects yet. Clinical trials are too small and too short to catch rare or slow-developing problems. So after a drug is on the market, doctors, patients and drug companies send reports of possible side effects to the **FDA Adverse Event Reporting System (FAERS)**. That database now holds millions of reports.

When enough evidence builds up, the regulator adds a new warning to the drug's official label (the information sheet that comes with the medicine). This is called a **safety label change**. It often happens years after the first reports came in.

**Our question:** can we look at the reports coming into FAERS each month and predict which drug + side effect pairs will get a new label warning in the next 12 months? And how early can we know?

## What we found, in short

- New label warnings are **very rare**: about 1 in every 2,000 drug + side effect + month combinations. That makes them hard to predict with high certainty, and no method we tried, old or new, got above 2% precision.
- Even so, our machine learning models are **much better at ranking** which pairs are likely to get a warning. They rank future label changes **4–6 times better than random guessing**. The standard method used today (PRR/ROR) manages about **1.5 times**.
- When side effects are grouped into broader categories, our recurrent neural network (a GRU) **caught 62–67% of label changes, compared with 43–50% for the standard method**, and it raised *fewer* false alarms.
- So the models are most useful for **putting the most likely problems at the top of a safety reviewer's list**, not for sending automatic alerts.

The full write-up is in the paper (`paper/paper.tex`).

---

## Key words you'll see

| Term | What it means |
| --- | --- |
| **FAERS** | The FDA's database of reported drug side effects. |
| **Label change** | When the FDA (US) or EMA (Europe) adds a new safety warning to a drug's official label. This is what we try to predict. |
| **SrLC** | The FDA's public list of safety label changes. We use it to know when real label changes happened. |
| **EMA / PRAC** | The European Medicines Agency and its drug-safety committee. Their meeting documents are our second source of label changes. |
| **PRR / ROR** | The standard math used today to spot drug safety problems. They check whether a side effect is reported more often with one drug than with all other drugs. These are our **baselines**: the methods we try to beat. |
| **MedDRA** | The official dictionary of medical terms used to name side effects. It has levels, from specific to broad: **PT** (one specific term, e.g. "rhabdomyolysis"), **HLT** (a small group of related terms) and **SMQ** (a larger group describing one condition). |
| **RxNorm** | A standard naming system for drugs. We use it to turn messy drug names ("LIPITOR 20MG TAB") into clean ingredient names ("atorvastatin"). |
| **Pair-month** | One drug + one side effect in one month. Every method gives each pair-month a score. |
| **Lead time** | How many months before the label change a warning started. |
| **False alarm** | A warning that was *not* followed by a label change within 12 months. |

---

## How it works (the big picture)

The project has two halves that come together at the end.

**Half 1: what was reported (FAERS).**
1. Load all FAERS reports from late 2012 to the end of 2023.
2. Clean up drug names into standard ingredients (RxNorm), and group side effects into categories (MedDRA).
3. For every drug + side effect pair, count how many reports existed **each month**. Each count only uses reports the FDA had received by that month, so the models never see the future.
4. Calculate the standard PRR/ROR scores for every pair-month.

**Half 2: what regulators did (the answer key).**
1. Download the FDA's label-change pages and the EMA's safety committee documents for 2016–2023.
2. Use an AI language model (GPT, through OpenAI's API) to read each change and pull out: which drug, which new side effect, and when. The AI must quote the exact sentence it used, and the code checks that the quote really appears in the source.
3. Match everything to standard drug and side-effect names.
4. Hand-check a sample of 200 results to measure how accurate the answer key is.

**Bringing them together.**
1. For every pair-month, mark the answer: did a label change happen in the next 12 months?
2. Train models to predict that answer:
   - **LightGBM:** a model built from many small decision trees, looking at one month of numbers at a time.
   - **Survival model:** predicts *when* a label change will happen, month by month.
   - **GRU:** a recurrent neural network that reads the last 24 months of a pair's history in order. We tried it with and without "pretraining" on an easier, related task.
   - **GNN (graph neural network):** learns from drug families (drugs in the same class tend to share side effects) and gives each pair an extra "family score" for the other models.
3. Test every method, old and new, the same way. Train on earlier years, then test on a later year the model has never seen, for each of 2018 to 2022.

---

## Project layout

```
DS340-Final-Project/
├── src/                     # all the code
│   ├── config.py            # every setting and file path, in one place
│   ├── run_milestone.py     # runs the data pipeline and the baseline report
│   ├── ingest_faers.py      # loads FAERS files into a database
│   ├── rxnorm_map.py        # cleans drug names into ingredients
│   ├── meddra.py            # loads the MedDRA dictionary
│   ├── clean_faers.py       # builds clean tables of cases, drugs and side effects
│   ├── pair_counts.py       # counts reports per drug + side effect per month
│   ├── srlc_pages.py        # downloads and reads FDA label-change pages
│   ├── llm_extract.py       # the AI prompts and the evidence check
│   ├── answer_key_fda.py    # builds the FDA part of the answer key
│   ├── answer_key_ema.py    # builds the EMA part of the answer key
│   ├── term_matching.py     # matches names to standard drug and side-effect terms
│   ├── build_answer_key.py  # puts the answer key together
│   ├── handcheck.py         # makes and scores the hand-check sample
│   ├── signals.py           # PRR / ROR math
│   ├── targets.py           # marks the answers (label change in next 12 months?)
│   ├── splits.py            # splits the data into training and test years
│   ├── evaluate_baselines.py# scoring: catch rate, lead time, false alarms
│   ├── streaming_eval.py    # the same scoring, for data too big for memory
│   ├── milestone_report.py  # baseline report and plots
│   ├── gnn_family.py        # the graph neural network (family score)
│   ├── train_gbm.py         # trains and scores LightGBM and the survival model
│   └── train_lstm.py        # trains and scores the GRU
├── tests/                   # automated checks that the code works correctly
├── results/                 # output tables and plots
├── paper/                   # the final paper (LaTeX)
├── data/                    # raw and processed data (NOT in git, see below)
└── requirements.txt
```

---

## How to run it

### 1. Set up Python

We used Python with conda. **On a Mac, install LightGBM and PyTorch from conda-forge.** The regular `pip` versions crash when used together.

```bash
conda create -n ds340 python=3.11
conda activate ds340
conda install -c conda-forge lightgbm pytorch
pip install -r requirements.txt
```

### 2. Get the data

The data is **not** in this repository because it is very large, and MedDRA is licensed. You need to download:

| Data | Where to get it | Notes |
| --- | --- | --- |
| FAERS quarterly files (Q4 2012 – Q4 2023) | FDA website (FAERS public dashboard / quarterly data files) | ASCII format |
| SrLC label-change lists | FDA SrLC database | CSV exports; the code downloads each drug's page itself |
| PRAC recommendations on signals | EMA website | PDF files |
| MedDRA (v29.1) | MedDRA MSSO | Requires a license. We had access through Boston University. **Do not share or commit these files.** |
| SIDER, ATC classes | Downloaded automatically by `gnn_family.py` | |

Put each one in the folder named for it in `src/config.py`.

### 3. Set your OpenAI API key

Building the answer key uses OpenAI's API. Keep your key in an environment variable, **never in the code**:

```bash
echo 'export OPENAI_API_KEY="your-key-here"' >> ~/.zshrc
source ~/.zshrc
```

The full answer-key run cost us about **$14**. Every AI answer is saved (`llm_cache.jsonl`), so a rerun only pays for answers it doesn't already have.

### 4. Run the pipeline

Run these from the main project folder, in order. The times are from an 8 GB laptop. On a Mac, put `caffeinate -i` before a long command so the laptop doesn't fall asleep.

```bash
# Data pipeline + answer key + baseline report (the slowest part)
python -m src.run_milestone
#   You can run one step:          python -m src.run_milestone --only report
#   Or start from a step:          python -m src.run_milestone --from counts
#   Steps: ingest, rxnorm, clean, counts, srlc, answers, report
#   The report step alone takes about 40 minutes.

# Graph neural network family scores (about 10 minutes)
python -m src.gnn_family

# Train and test all models at each side-effect level
python -m src.train_gbm --level PT  --family --models gbm gbm_no_gnn hazard lstm lstm_nopre   # ~1 h 35 min
python -m src.train_gbm --level HLT --family --models gbm gbm_no_gnn hazard lstm lstm_nopre   # ~45 min
python -m src.train_gbm --level SMQ --family --models gbm gbm_no_gnn hazard lstm lstm_nopre   # ~16 min
```

To try the AI answer-key step cheaply on a small sample first:

```bash
python -m src.build_answer_key --sample 20
```

### 5. Run the tests

```bash
python -m pytest tests -q
```

All 12 tests should pass. They check, among other things, that no model can see data from the future.

---

## Where the results go

| Folder | What's inside |
| --- | --- |
| `results/milestone/` | The baseline (PRR/ROR) results: tables and the "lead time vs false alarms" plot |
| `results/model/PT/`, `HLT/`, `SMQ/` | Model results for each side-effect level: tables, ranking scores, warning results, calibration and feature-importance plots, and example plots of real label changes |

Each results folder has its own `README.md` summarizing its numbers.

---

## Important things to know

- **No peeking at the future.** Every count, feature and test only uses information available at that point in time. Models are always trained on earlier years and tested on a later year they've never seen.
- **The answer key isn't perfect.** In our hand-check of 200 rows, the drug and side-effect names were almost always right (97–98%). Whether a warning was truly *new* was right 78% of the time. Also, about 30% of the label changes we found already appear in an older side-effect database (SIDER), so some may not be genuinely new.
- **Scores are for ranking, not probabilities.** A model score of 0.8 does **not** mean an 80% chance. The scores are useful for ordering pairs from most to least likely, but they are not calibrated.
- **Europe has few examples.** The EMA results are based on far fewer label changes than the FDA results, so treat them with caution.

---

## Use of AI tools

An AI language model (GPT, via the OpenAI API) was used to read regulator documents and build the answer key. Claude was used to help write and check code, explain methods, draw diagrams, review the answer key, and edit the paper. We reviewed all code, results and text ourselves.
