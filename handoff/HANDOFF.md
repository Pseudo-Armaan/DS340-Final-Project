# DS340 handoff: modeling stage results, fixes and current state

For: a Claude instance that already has the project outline (PROJECT_CONTEXT.md) but none of what happened after it. As of 2026-12-06. Every number below is copied from the CSVs in `results/`; the figures are in `handoff/figures/` (embedded in HANDOFF.pdf).

## 1. Summary

- The partner's original modeling stage (LightGBM only, commit ac81eb8) had no test-year leakage, but its evaluation was broken in four ways (section 3). All are fixed.
- All planned models now exist and were run at PT, HLT and SMQ for ANY, FDA and EMA targets: LightGBM (with and without the GNN feature), a discrete-time survival model, an LSTM (GRU) with and without `y_signal` pretraining, and the GNN family score.
- The planned headline ("at 50% precision, model X warns N months earlier than PRR") cannot be supported: no method reaches even 2% precision on test. Label changes are about 1 in 2,000 rows at PT.
- What the numbers do support: learned models rank label changes 4-6x better than chance at PT vs 1.5x for PRR/ROR; at matched test precision (about 0.2%) LightGBM catches 39-46% of PT label changes vs 5-19% for PRR with similar sustained lead, but with many more warning onsets; at HLT the LSTM catches more label changes than PRR with fewer false alarms.
- A write-up for humans exists as a private Claude Doc: https://claude.ai/artifact/2hPH2S6FqCLWE2XEtW6tbB ("Modeling results: forecasting label changes from FAERS"). It is only visible to Ariya until shared.

## 2. Things in PROJECT_CONTEXT.md that are now out of date

- It says `sustained_lead()` was implemented in `evaluate_baselines.py`. It was not (not in the repo or its git history). It is now, and everything uses it.
- It describes the 50% cutoff as the headline. No train-year cutoff reaches 50% for PRR at any level (`results/milestone/target_precision.csv` has no cutoff in any row), and no model gets close. The model reports use precision targets 0.5%, 1%, 2%, 5%, 10%, 20%, 30%, 50%, with 5% as the README's headline row.
- The split for learned models is no longer "train = months <= Dec Y-2" for everything. See section 4: fit and calib are split by drug, and the survival model may also use year Y-1 with censoring.
- The GNN uses ATC classes from RxNav RxClass instead of ChEMBL (same ATC hierarchy, already keyed by RxNorm ingredient names).
- The baseline rerun with sustained lead has now happened (`results/milestone/`, 2026-12-05).

## 3. Review of the original modeling stage: problems found and fixed

| Problem | Evidence | Fix |
| --- | --- | --- |
| Lead time still used the earliest-warning definition | `lead.max()` in evaluate_baselines.py, streaming_eval.py and train_gbm.py; PRR medians 45-51 months, flat across cutoffs | New `sustained_lead()` in evaluate_baselines.py, used by the baseline, the streaming eval and every model |
| Model never computed false alarms per drug-year | Its `warnings` column counted warning-months, not onsets | Cutoffs are fixed in a separate calib pass; test onsets are counted with the baseline's `alarm_onsets()` |
| Fit (<= Dec Y-3) and calib (Y-2) shared label changes | 44-61% of calib positive rows came from label changes that also had positive fit rows; a cutoff picked for 5% precision gave 0.38% on test; rows scored 0.94 were positive 0.2-0.6% of the time | Calib = 25% of drugs held out by a fixed hash, so no label change is in both. A time-based purge was tried first: it removed every fit positive for test year 2018 |
| Early stopping on average precision stopped after 1-14 trees | Quick real-data run | Early stopping on weighted log-loss (trees and GRU) |
| `drug_age` looked ahead | Measured from the first row of pairs kept only because they reach 3 cases later | First month any pair of the drug had >= 3 cases |
| EMA target, HLT/SMQ levels, LSTM, survival model and GNN missing | Only PT x ANY/FDA LightGBM existed | Built, tested, run |

Things checked and found fine: features only look backwards (test `test_no_future_leak`); `shift`/`cummax`/`cumsum` directions; pair_month_full is dense by month where a > 0, so trend features line up; `months_signal_on` counts rows, which equals months because missing months have a = 0 and cannot be signals; test-year label changes never appear in fit or calib (one label change per pair, calib targets end Dec Y-1); seed 340 and config.py paths are used.

## 4. Current design (src/train_gbm.py is the shared harness)

For each test year Y in 2018-2022:

- **Fit rows**: fit drugs (75%), months 2015-01 .. Dec Y-2, rows with >= 3 cases at the row's month (`MIN_ROW_CASES`). Year Y-1 unused, as for the baselines.
- **Survival fit rows**: the same plus fit drugs' rows in Y-1; periods after Dec Y-1 are censored (left out). Row selection uses only labels known by Dec Y-1 (`target_sample(..., censor=...)`), so the 1/neg_rate weights stay unbiased.
- **Calib rows**: calib drugs (25%, `is_calib_drug()`: md5 of "340:<ingredient>" < 0.25), months of Y-2. Used for early stopping and to pick every cutoff, PRR/ROR included.
- **Test rows**: all drugs, months of Y.
- Training sample: every positive row + 1% of negatives (weight 100), one shared random draw per row across targets. LSTM pretraining keeps 25% of `y_signal` positives (weight 4).
- Three passes over the data, one drug group at a time: pass 1 builds the sample and trains; pass 2 scores calib rows and fixes one cutoff per (target, year, score, precision target) with `cutoff_from_hist`; pass 3 scores test rows and accumulates AUPRC histograms, top-100, calibration bins, warning onsets (`alarm_onsets`, also scoring Dec Y-1 so a warning already on is not a new onset) and the score history before each test label change (for `sustained_lead`).
- Metrics: catch rate = share of test-year label changes with a warning on in the 12 months before; sustained lead = length of the unbroken warning run reaching back from the last warning before the change, capped at 60; false alarms per drug-year = (onsets - onsets followed by a label change within 12 months) / drugs with usable test rows. Lead and false alarms are medians over test years (with min-max); catch rate and test precision are pooled.

Models (`--models`):

- `gbm`: LightGBM on 30 features + `gnn_score`. `gbm_no_gnn`: the same without `gnn_score`.
- `hazard`: LightGBM on person-period rows (row x month k = 1..12, k as a feature); 12-month risk = 1 - prod(1 - h_k).
- `lstm` / `lstm_nopre` (src/train_lstm.py): GRU(hidden 32) over the pair's last 24 rows of 16 current-month features plus a mask channel; inputs standardised with the first split's fit rows. `lstm` is pretrained 3 epochs on `y_signal` (fit drugs, fit window only), then fine-tuned on `y_label`; `lstm_nopre` is trained on `y_label` only.
- GNN family score (src/gnn_family.py): LightGCN (32 dims, 2 layers, 150 epochs) link prediction on drug-PT edges, with drug-ATC4 and PT-HLT edges for message passing. Drug-PT edges = SIDER 4.1 (Oct 2015) + answer-key labels with label_month <= Dec(row year - 2). One graph per row year 2013-2023 (graphs before 2018 are identical), so no row sees its own future label and test year Y only sees labels before Dec Y-2. HLT/SMQ scores = max over member PTs. 821 drugs (426 matched in SIDER by exact name, 669 with an ATC class), 15,355 PTs.

Training sample sizes (positive rows): PT 35,918 ANY / 33,884 FDA / 2,509 EMA; HLT 37,964 / 35,227 / 3,211; SMQ 32,654 / 28,987 / 4,341. LSTM pretraining for 2022 used 347,194 `y_signal` rows at PT (211,068 positive). Data: PT 77.3M rows / 795 drugs, HLT 33.1M / 795, SMQ 9.8M / 793.

## 5. Results

### 5.1 Baselines (results/milestone, fixed PRR/ROR rules over all years, sustained lead)

![Baselines: sustained lead vs false alarms per drug-year for fixed PRR/ROR rules, PT level](figures/milestone_lead_vs_false_alarms.png)

| reg | rule | cutoff | catch rate | median sustained lead | false alarms/drug-yr |
| --- | --- | --- | --- | --- | --- |
| EMA | PRR | 1.5 | 44.4% | 42.0 | 93.8 |
| EMA | PRR | 2.0 | 42.6% | 41.0 | 89.0 |
| EMA | PRR | 3.0 | 39.2% | 34.0 | 77.7 |
| EMA | PRR | 5.0 | 32.6% | 31.0 | 59.7 |
| EMA | PRR | 8.0 | 26.7% | 24.0 | 44.8 |
| EMA | ROR | 1.0 | 46.3% | 43.5 | 102.6 |
| EMA | ROR | 1.5 | 42.6% | 40.5 | 85.9 |
| EMA | ROR | 2.0 | 39.5% | 33.0 | 74.0 |
| EMA | ROR | 3.0 | 34.0% | 31.5 | 58.4 |
| EMA | ROR | 5.0 | 28.1% | 26.0 | 42.3 |
| FDA | PRR | 1.5 | 42.7% | 45.0 | 60.9 |
| FDA | PRR | 2.0 | 39.8% | 44.0 | 58.1 |
| FDA | PRR | 3.0 | 33.8% | 43.0 | 51.5 |
| FDA | PRR | 5.0 | 25.4% | 41.0 | 40.5 |
| FDA | PRR | 8.0 | 18.5% | 40.0 | 31.0 |
| FDA | ROR | 1.0 | 45.6% | 46.0 | 66.1 |
| FDA | ROR | 1.5 | 39.6% | 44.0 | 56.1 |
| FDA | ROR | 2.0 | 34.7% | 43.0 | 49.0 |
| FDA | ROR | 3.0 | 27.7% | 41.0 | 39.6 |
| FDA | ROR | 5.0 | 19.9% | 39.0 | 29.2 |
| ANY | PRR | 1.5 | 42.5% | 44.0 | 64.6 |
| ANY | PRR | 2.0 | 39.6% | 43.5 | 61.6 |
| ANY | PRR | 3.0 | 33.8% | 42.0 | 54.4 |
| ANY | PRR | 5.0 | 25.6% | 39.0 | 42.4 |
| ANY | PRR | 8.0 | 18.9% | 39.0 | 32.2 |
| ANY | ROR | 1.0 | 45.3% | 46.0 | 70.4 |
| ANY | ROR | 1.5 | 39.4% | 44.0 | 59.5 |
| ANY | ROR | 2.0 | 34.7% | 42.0 | 51.6 |
| ANY | ROR | 3.0 | 27.8% | 40.0 | 41.3 |
| ANY | ROR | 5.0 | 20.2% | 38.0 | 30.3 |

These false-alarm numbers (30-100 per drug-year) are for loose fixed rules (PRR >= 1.5 .. 8 with the Evans conditions). The model reports below pick much stricter `prr_lo` cutoffs on calib for a precision target, which is why PRR shows under 1 false alarm per drug-year there. Both are correct; they are different operating points.

![Baseline example: PRR over time for one labelled pair](figures/milestone_example_pravastatin.png)

### 5.2 Ranking quality, all levels

![Ranking lift, all levels](figures/ranking_lift_all_levels.png)

AUPRC divided by the test base rate, mean over 2018-2022:

| level | name | ANY | FDA | EMA |
| --- | --- | --- | --- | --- |
| PT | LightGBM | 5.2 | 5.6 | 3.4 |
| PT | LightGBM no GNN | 4.0 | 4.0 | 3.5 |
| PT | Survival | 5.1 | 4.6 | 6.0 |
| PT | LSTM pretrained | 5.8 | 5.9 | 2.1 |
| PT | LSTM | 6.0 | 6.0 | 1.6 |
| PT | PRR lower bound | 1.5 | 1.5 | 2.3 |
| PT | ROR lower bound | 1.5 | 1.5 | 2.3 |
| HLT | LightGBM | 3.8 | 3.9 | 2.7 |
| HLT | LightGBM no GNN | 3.5 | 3.4 | 3.8 |
| HLT | Survival | 3.3 | 3.3 | 2.9 |
| HLT | LSTM pretrained | 3.8 | 3.9 | 1.5 |
| HLT | LSTM | 4.1 | 4.1 | 1.5 |
| HLT | PRR lower bound | 1.9 | 1.9 | 2.3 |
| HLT | ROR lower bound | 1.9 | 1.9 | 2.3 |
| SMQ | LightGBM | 2.7 | 2.8 | 3.5 |
| SMQ | LightGBM no GNN | 2.4 | 2.5 | 2.8 |
| SMQ | Survival | 2.8 | 2.9 | 2.6 |
| SMQ | LSTM pretrained | 3.1 | 3.1 | 1.9 |
| SMQ | LSTM | 3.1 | 3.2 | 1.9 |
| SMQ | PRR lower bound | 1.9 | 2.1 | 1.8 |
| SMQ | ROR lower bound | 2.0 | 2.1 | 1.9 |

Test base rates:

| level | ANY | FDA | EMA |
| --- | --- | --- | --- |
| PT | 0.055% | 0.067% | 0.010% |
| HLT | 0.130% | 0.153% | 0.032% |
| SMQ | 0.425% | 0.466% | 0.197% |

PT, ANY, per test year (lift), with test rows and positives. The learned models' advantage grows over time while PRR stays at about 1.5x:

| test_year | test rows | positives | base rate | LightGBM | LightGBM no GNN | Survival | LSTM pretrained | LSTM | PRR lower bound | ROR lower bound |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2018 | 5,532,112 | 5,600 | 0.101% | 4.4 | 3.9 | 4.0 | 4.6 | 5.0 | 1.6 | 1.6 |
| 2019 | 6,386,374 | 4,059 | 0.064% | 5.6 | 3.7 | 5.6 | 5.1 | 4.8 | 1.4 | 1.5 |
| 2020 | 7,188,750 | 3,657 | 0.051% | 5.5 | 4.0 | 5.5 | 6.2 | 6.2 | 1.5 | 1.5 |
| 2021 | 7,906,892 | 2,801 | 0.035% | 6.4 | 4.9 | 6.7 | 8.7 | 8.8 | 1.4 | 1.5 |
| 2022 | 8,483,720 | 1,946 | 0.023% | 5.9 | 3.7 | 5.4 | 7.9 | 8.8 | 1.6 | 1.6 |

### 5.3 PT: warnings at matched precision

![PT: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)](figures/PT_lead_vs_precision.png)

| reg | calib target | method | test precision | catch rate | median lead (min-max over yrs) | false alarms/drug-yr | yrs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ANY | 0.5% | LightGBM | 0.21% | 39.4% | 38.5 (9.5-50.5) | 34.78 | 5 |
| ANY | 0.5% | LightGBM no GNN | 0.21% | 34.4% | 28.0 (6.0-42.0) | 27.48 | 5 |
| ANY | 0.5% | Survival | 0.24% | 37.4% | 38.0 (8.0-55.0) | 21.94 | 5 |
| ANY | 0.5% | LSTM pretrained | 0.21% | 37.5% | 55.0 (49.0-60.0) | 16.49 | 4 |
| ANY | 0.5% | LSTM | 0.21% | 38.9% | 55.0 (49.0-60.0) | 17.52 | 4 |
| ANY | 0.5% | PRR lower bound | 0.16% | 5.3% | 42.0 (32.0-46.0) | 0.63 | 4 |
| ANY | 0.5% | ROR lower bound | 0.16% | 5.4% | 41.5 (32.0-46.0) | 0.63 | 4 |
| ANY | 1.0% | LightGBM | 0.41% | 17.4% | 20.0 (6.0-27.5) | 7.55 | 5 |
| ANY | 1.0% | LightGBM no GNN | 0.43% | 12.1% | 17.5 (11.0-24.0) | 1.33 | 3 |
| ANY | 1.0% | Survival | 0.43% | 17.0% | 16.5 (10.0-29.0) | 8.59 | 4 |
| ANY | 1.0% | LSTM pretrained | 0.40% | 20.4% | 41.8 (11.0-60.0) | 4.83 | 4 |
| ANY | 1.0% | LSTM | 0.39% | 21.8% | 42.0 (35.5-59.5) | 6.81 | 3 |
| ANY | 1.0% | PRR lower bound | 0.04% | 0.0% | 60.0 (60.0-60.0) | 0.23 | 2 |
| ANY | 1.0% | ROR lower bound | 0.04% | 0.0% | 60.0 (60.0-60.0) | 0.23 | 2 |
| ANY | 2.0% | LightGBM | 0.67% | 3.2% | 15.0 (11.0-17.0) | 0.59 | 3 |
| ANY | 2.0% | LightGBM no GNN | 0.48% | 1.8% | 9.5 (9.0-10.0) | 4.53 | 2 |
| ANY | 2.0% | Survival | 0.67% | 4.2% | 10.5 (2.0-13.0) | 0.68 | 4 |
| ANY | 2.0% | LSTM pretrained | 0.68% | 5.3% | 26.8 (8.5-40.0) | 1.12 | 4 |
| ANY | 2.0% | LSTM | 0.65% | 5.6% | 22.8 (19.0-26.5) | 3.64 | 2 |
| ANY | 2.0% | PRR lower bound | 0.17% | 0.0% | 58.0 (58.0-58.0) | 0.13 | 1 |
| ANY | 2.0% | ROR lower bound | 0.16% | 0.0% | 60.0 (60.0-60.0) | 0.14 | 1 |
| FDA | 0.5% | LightGBM | 0.20% | 46.2% | 43.0 (7.0-52.0) | 32.29 | 5 |
| FDA | 0.5% | LightGBM no GNN | 0.19% | 41.0% | 41.8 (3.5-49.0) | 53.71 | 4 |
| FDA | 0.5% | Survival | 0.26% | 42.2% | 42.0 (21.0-48.0) | 31.06 | 5 |
| FDA | 0.5% | LSTM pretrained | 0.20% | 44.3% | 59.8 (52.0-60.0) | 22.37 | 4 |
| FDA | 0.5% | LSTM | 0.19% | 44.1% | 59.0 (53.0-60.0) | 20.79 | 4 |
| FDA | 0.5% | PRR lower bound | 0.16% | 19.3% | 42.2 (21.5-60.0) | 0.92 | 4 |
| FDA | 0.5% | ROR lower bound | 0.16% | 19.3% | 42.2 (21.5-60.0) | 0.90 | 4 |
| FDA | 1.0% | LightGBM | 0.38% | 27.6% | 15.8 (7.0-35.0) | 28.01 | 4 |
| FDA | 1.0% | LightGBM no GNN | 0.43% | 20.6% | 14.0 (2.0-29.0) | 25.59 | 3 |
| FDA | 1.0% | Survival | 0.45% | 18.8% | 21.0 (14.5-29.0) | 10.25 | 5 |
| FDA | 1.0% | LSTM pretrained | 0.41% | 26.5% | 44.0 (41.0-60.0) | 6.52 | 4 |
| FDA | 1.0% | LSTM | 0.39% | 27.3% | 44.5 (44.0-60.0) | 7.55 | 3 |
| FDA | 1.0% | PRR lower bound | 0.07% | 0.1% | 35.2 (31.5-39.0) | 0.41 | 3 |
| FDA | 1.0% | ROR lower bound | 0.19% | 0.3% | 31.5 (25.0-39.0) | 0.45 | 4 |
| FDA | 2.0% | LightGBM | 0.74% | 8.3% | 12.5 (10.0-15.0) | 13.92 | 2 |
| FDA | 2.0% | LightGBM no GNN | 0.67% | 6.0% | 12.0 (12.0-12.0) | 11.39 | 2 |
| FDA | 2.0% | Survival | 0.62% | 3.2% | 5.5 (3.0-21.5) | 0.98 | 4 |
| FDA | 2.0% | LSTM pretrained | 0.63% | 12.3% | 35.0 (34.5-40.5) | 2.65 | 3 |
| FDA | 2.0% | LSTM | 0.63% | 13.1% | 34.0 (34.0-51.0) | 2.24 | 3 |
| FDA | 2.0% | PRR lower bound | 0.10% | 0.0% | 60.0 (60.0-60.0) | 0.14 | 2 |
| FDA | 2.0% | ROR lower bound | 0.14% | 0.0% | 60.0 (60.0-60.0) | 0.20 | 1 |

At the loosest cutoff every method lands near 0.2% test precision. There the learned models catch 37-46% of label changes vs 5-19% for PRR, with similar sustained lead (38-43 vs 42 months), but raise 16-35 onsets per drug-year vs under 1. At the 2% target only the learned models catch anything. LSTM leads at loose cutoffs sit at the 60-month cap.

PT EMA (few positives; PRR finds no calib cutoff at all):

| reg | calib target | method | test precision | catch rate | median lead (min-max over yrs) | false alarms/drug-yr | yrs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EMA | 0.5% | LightGBM | 0.06% | 3.0% | 9.5 (7.0-12.0) | 12.97 | 5 |
| EMA | 0.5% | LightGBM no GNN | 0.09% | 5.1% | 9.0 (8.0-12.0) | 15.89 | 5 |
| EMA | 0.5% | Survival | 0.05% | 2.7% | 11.5 (10.0-16.0) | 10.87 | 3 |
| EMA | 0.5% | LSTM pretrained |  | 0.0% |  |  | 0 |
| EMA | 0.5% | LSTM | 0.01% | 0.0% |  | 1.67 | 2 |
| EMA | 0.5% | PRR lower bound |  | 0.0% |  |  | 0 |
| EMA | 0.5% | ROR lower bound |  | 0.0% |  |  | 0 |
| EMA | 1.0% | LightGBM | 0.07% | 0.7% | 8.5 (7.0-10.0) | 3.18 | 4 |
| EMA | 1.0% | LightGBM no GNN | 0.07% | 0.7% | 20.0 (17.0-23.0) | 3.11 | 3 |
| EMA | 1.0% | Survival | 0.07% | 0.7% | 10.5 (7.0-14.0) | 3.91 | 3 |
| EMA | 1.0% | LSTM pretrained |  | 0.0% |  |  | 0 |
| EMA | 1.0% | LSTM |  | 0.0% |  |  | 0 |
| EMA | 1.0% | PRR lower bound |  | 0.0% |  |  | 0 |
| EMA | 1.0% | ROR lower bound |  | 0.0% |  |  | 0 |

### 5.4 HLT and SMQ

![HLT: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)](figures/HLT_lead_vs_precision.png)

| reg | calib target | method | test precision | catch rate | median lead (min-max over yrs) | false alarms/drug-yr | yrs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ANY | 0.5% | LightGBM | 0.25% | 62.6% | 60.0 (12.0-60.0) | 20.47 | 5 |
| ANY | 0.5% | LightGBM no GNN | 0.24% | 61.0% | 56.0 (11.0-60.0) | 29.37 | 5 |
| ANY | 0.5% | Survival | 0.26% | 60.9% | 56.0 (12.0-60.0) | 22.45 | 5 |
| ANY | 0.5% | LSTM pretrained | 0.25% | 62.1% | 60.0 (56.0-60.0) | 14.56 | 5 |
| ANY | 0.5% | LSTM | 0.25% | 62.2% | 60.0 (56.0-60.0) | 14.05 | 5 |
| ANY | 0.5% | PRR lower bound | 0.24% | 42.7% | 60.0 (56.0-60.0) | 16.43 | 4 |
| ANY | 0.5% | ROR lower bound | 0.24% | 42.7% | 60.0 (56.0-60.0) | 16.38 | 4 |
| ANY | 1.0% | LightGBM | 0.43% | 45.9% | 31.0 (8.0-50.5) | 16.67 | 5 |
| ANY | 1.0% | LightGBM no GNN | 0.40% | 43.5% | 21.5 (8.0-42.0) | 24.44 | 5 |
| ANY | 1.0% | Survival | 0.47% | 39.8% | 39.0 (7.5-44.0) | 11.39 | 5 |
| ANY | 1.0% | LSTM pretrained | 0.42% | 43.7% | 53.0 (49.5-60.0) | 7.42 | 5 |
| ANY | 1.0% | LSTM | 0.42% | 44.2% | 59.0 (50.0-60.0) | 6.90 | 5 |
| ANY | 1.0% | PRR lower bound | 0.38% | 21.3% | 55.0 (40.0-60.0) | 0.63 | 4 |
| ANY | 1.0% | ROR lower bound | 0.37% | 21.4% | 47.0 (33.0-60.0) | 0.73 | 4 |
| FDA | 0.5% | LightGBM | 0.27% | 65.5% | 60.0 (20.0-60.0) | 30.16 | 5 |
| FDA | 0.5% | LightGBM no GNN | 0.26% | 64.5% | 56.0 (16.5-60.0) | 25.77 | 5 |
| FDA | 0.5% | Survival | 0.27% | 63.3% | 60.0 (28.5-60.0) | 26.09 | 5 |
| FDA | 0.5% | LSTM pretrained | 0.27% | 66.5% | 60.0 (56.0-60.0) | 16.24 | 5 |
| FDA | 0.5% | LSTM | 0.27% | 66.7% | 60.0 (56.0-60.0) | 15.72 | 5 |
| FDA | 0.5% | PRR lower bound | 0.26% | 50.1% | 58.0 (54.5-60.0) | 25.08 | 4 |
| FDA | 0.5% | ROR lower bound | 0.26% | 50.0% | 60.0 (56.0-60.0) | 25.05 | 4 |
| FDA | 1.0% | LightGBM | 0.40% | 52.9% | 43.5 (8.0-56.0) | 30.86 | 5 |
| FDA | 1.0% | LightGBM no GNN | 0.39% | 50.7% | 33.0 (12.0-52.0) | 26.99 | 5 |
| FDA | 1.0% | Survival | 0.54% | 44.3% | 43.0 (7.0-54.0) | 16.35 | 5 |
| FDA | 1.0% | LSTM pretrained | 0.41% | 50.2% | 57.0 (55.0-60.0) | 9.26 | 5 |
| FDA | 1.0% | LSTM | 0.41% | 50.8% | 60.0 (55.0-60.0) | 9.32 | 5 |
| FDA | 1.0% | PRR lower bound | 0.36% | 26.8% | 58.0 (51.0-60.0) | 1.68 | 4 |
| FDA | 1.0% | ROR lower bound | 0.36% | 27.2% | 58.0 (48.0-60.0) | 1.99 | 4 |

![SMQ: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)](figures/SMQ_lead_vs_precision.png)

| reg | calib target | method | test precision | catch rate | median lead (min-max over yrs) | false alarms/drug-yr | yrs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ANY | 0.5% | LightGBM | 0.48% | 85.8% | 60.0 (60.0-60.0) | 7.01 | 5 |
| ANY | 0.5% | LightGBM no GNN | 0.48% | 85.5% | 60.0 (60.0-60.0) | 5.75 | 5 |
| ANY | 0.5% | Survival | 0.48% | 84.5% | 60.0 (60.0-60.0) | 5.49 | 5 |
| ANY | 0.5% | LSTM pretrained | 0.47% | 85.0% | 60.0 (60.0-60.0) | 4.82 | 5 |
| ANY | 0.5% | LSTM | 0.47% | 85.1% | 60.0 (60.0-60.0) | 4.82 | 5 |
| ANY | 0.5% | PRR lower bound | 0.49% | 80.6% | 60.0 (60.0-60.0) | 5.08 | 5 |
| ANY | 0.5% | ROR lower bound | 0.49% | 80.6% | 60.0 (60.0-60.0) | 5.09 | 5 |
| ANY | 1.0% | LightGBM | 0.68% | 74.3% | 60.0 (60.0-60.0) | 8.04 | 5 |
| ANY | 1.0% | LightGBM no GNN | 0.66% | 73.8% | 60.0 (32.0-60.0) | 7.20 | 5 |
| ANY | 1.0% | Survival | 0.69% | 72.6% | 60.0 (54.0-60.0) | 6.93 | 5 |
| ANY | 1.0% | LSTM pretrained | 0.66% | 75.4% | 60.0 (60.0-60.0) | 5.13 | 5 |
| ANY | 1.0% | LSTM | 0.65% | 74.1% | 60.0 (60.0-60.0) | 5.54 | 5 |
| ANY | 1.0% | PRR lower bound | 0.65% | 63.1% | 60.0 (60.0-60.0) | 6.11 | 5 |
| ANY | 1.0% | ROR lower bound | 0.65% | 63.3% | 60.0 (60.0-60.0) | 6.11 | 5 |
| FDA | 0.5% | LightGBM | 0.54% | 84.8% | 60.0 (60.0-60.0) | 6.80 | 5 |
| FDA | 0.5% | LightGBM no GNN | 0.54% | 84.4% | 60.0 (60.0-60.0) | 6.80 | 5 |
| FDA | 0.5% | Survival | 0.55% | 84.1% | 60.0 (60.0-60.0) | 6.24 | 5 |
| FDA | 0.5% | LSTM pretrained | 0.54% | 83.8% | 60.0 (60.0-60.0) | 4.67 | 5 |
| FDA | 0.5% | LSTM | 0.53% | 84.0% | 60.0 (60.0-60.0) | 4.67 | 5 |
| FDA | 0.5% | PRR lower bound | 0.54% | 80.4% | 60.0 (60.0-60.0) | 4.89 | 5 |
| FDA | 0.5% | ROR lower bound | 0.54% | 80.3% | 60.0 (60.0-60.0) | 4.92 | 5 |
| FDA | 1.0% | LightGBM | 0.70% | 73.9% | 60.0 (26.0-60.0) | 6.90 | 5 |
| FDA | 1.0% | LightGBM no GNN | 0.70% | 72.8% | 60.0 (17.0-60.0) | 7.65 | 5 |
| FDA | 1.0% | Survival | 0.78% | 69.9% | 60.0 (60.0-60.0) | 6.13 | 5 |
| FDA | 1.0% | LSTM pretrained | 0.68% | 75.3% | 60.0 (60.0-60.0) | 5.23 | 5 |
| FDA | 1.0% | LSTM | 0.68% | 75.2% | 60.0 (60.0-60.0) | 5.29 | 5 |
| FDA | 1.0% | PRR lower bound | 0.66% | 67.8% | 60.0 (60.0-60.0) | 5.30 | 5 |
| FDA | 1.0% | ROR lower bound | 0.66% | 67.9% | 60.0 (60.0-60.0) | 5.32 | 5 |

At HLT the LSTM catches 62-67% of label changes vs 43-50% for PRR with fewer false alarms (14.6-16.2 vs 16.4-25.1 per drug-year). At SMQ all methods catch about 80-86%. Median sustained lead is 56-60 months for every method at these levels (the cap), so lead does not separate methods there.

### 5.5 Calibration and feature importance (PT)

![PT: calibration on test years (ANY)](figures/PT_calibration.png)

LightGBM, ANY, test years pooled. The trees are badly overconfident; ranking and the precision-based cutoffs do not depend on calibration, but the scores are not probabilities:

| bin | rows | mean predicted | observed rate |
| --- | --- | --- | --- |
| 0 | 35,480,303 | 0.001 | 0.05% |
| 1 | 6,516 | 0.140 | 0.37% |
| 2 | 3,605 | 0.249 | 0.39% |
| 3 | 2,832 | 0.343 | 0.49% |
| 4 | 1,853 | 0.446 | 0.70% |
| 5 | 1,156 | 0.546 | 0.95% |
| 6 | 601 | 0.639 | 0.33% |
| 7 | 468 | 0.754 | 1.28% |
| 8 | 350 | 0.844 | 0.00% |
| 9 | 164 | 0.934 | 0.00% |

![PT: LightGBM feature importance (share of split gain)](figures/PT_feature_importance.png)

| feature | share_of_gain |
| --- | --- |
| gnn_score | 12.3% |
| drug_n_signals | 8.2% |
| log_a | 7.9% |
| drug_share | 7.8% |
| drug_n_events | 6.8% |
| log_drug_n | 6.0% |
| event_share | 6.0% |
| drug_age | 4.6% |
| share_serious | 3.8% |
| log_chi2 | 3.7% |

![HLT: calibration on test years (ANY)](figures/HLT_calibration.png)

![HLT: LightGBM feature importance (share of split gain)](figures/HLT_feature_importance.png)

![SMQ: calibration on test years (ANY)](figures/SMQ_calibration.png)

![SMQ: LightGBM feature importance (share of split gain)](figures/SMQ_feature_importance.png)

### 5.6 Example plots

![PT example: model probability and PRR lower bound before a real label change (icosapent)](figures/PT_example_icosapent_3.png)

![PT example: model probability and PRR lower bound before a real label change (neratinib)](figures/PT_example_neratinib_1.png)

![PT example: model probability and PRR lower bound before a real label change (secnidazole)](figures/PT_example_secnidazole_2.png)

![HLT example: model probability and PRR lower bound before a real label change (dapsone)](figures/HLT_example_dapsone_3.png)

![HLT example: model probability and PRR lower bound before a real label change (decitabine)](figures/HLT_example_decitabine_1.png)

![HLT example: model probability and PRR lower bound before a real label change (lapatinib)](figures/HLT_example_lapatinib_2.png)

![SMQ example: model probability and PRR lower bound before a real label change (aspirin)](figures/SMQ_example_aspirin_1.png)

![SMQ example: model probability and PRR lower bound before a real label change (nabumetone)](figures/SMQ_example_nabumetone_2.png)

![SMQ example: model probability and PRR lower bound before a real label change (pasireotide)](figures/SMQ_example_pasireotide_3.png)

## 6. Findings per model

- GNN family score: helps at PT (LightGBM 5.2x ANY / 5.6x FDA vs 4.0x / 4.0x without; top feature with 12% of split gain), a little at HLT (3.8-3.9x vs 3.4-3.5x), not on EMA.
- LSTM pretraining on `y_signal`: no benefit (PT 5.8x vs 6.0x ANY, 5.9x vs 6.0x FDA).
- Survival model: comparable to LightGBM on ANY/FDA; best PT EMA model (6.0x), but EMA has too few positives to trust.
- LightGBM early stopping picks few trees for early test years (2-39 for 2018-2019 vs 83-368 for 2021-2022): more trees learn drug-specific patterns that do not transfer to held-out drugs.

## 7. Caveats and open issues (ranked)

1. **Answer key vs SIDER.** 1,588 of 5,272 PT answer-key label changes (30%) were already in SIDER 4.1 (2015 label text), so they are probably not new 2016-2023 risks. This fits the 78% "new risk" accuracy in the hand-check. The GNN can score them high, which flatters it. Proposed check (not done): drop those pairs' rows from training and evaluation (not just from the key, or the GNN gets penalised the other way) and rerun PT with `--models gbm gbm_no_gnn`: about 30 minutes of code plus about 1 hour of compute.
2. **Flickering warnings.** False alarms count onsets; learned scores cross the cutoff far more often than PRR, which stays on once cases pile up. A rule like "on for 2-3 consecutive months" would cut this, but it changes the metric for every method: the team's call.
3. **Cutoffs miss their target on test.** A 0.5% calib target gives about 0.2% on test. Causes: base rate falls about 4x from 2018 to 2022 (0.10% to 0.023% at PT), and picking the loosest cutoff that clears the target on a few hundred calib positives is optimistic. Always report test precision, never the target.
4. **Calibration.** Trees are overconfident (section 5.5). Likely the 100x negative weighting with rare positives; next try: larger `min_sum_hessian_in_leaf` or `max_delta_step`.
5. **EMA** results rest on 376-1,077 fit positive rows per test year.
6. The human re-check of unsure answer-key rows from the context file: status unknown; nothing in this work touched it.

## 8. Code, commands, tests

- `src/evaluate_baselines.py`: `sustained_lead()` added; `lead_times()` uses it.
- `src/streaming_eval.py`: target-precision lead uses `sustained_lead()`.
- `src/train_gbm.py`: rewritten as the shared harness (features, `windows()`, `known_until()`, `is_calib_drug()`, `collect_sample()`, `target_sample()`, `expand_periods()`, `train_models()`, `Scorer`, reports). Name kept for continuity.
- `src/train_lstm.py`, `src/gnn_family.py`: new.
- `tests/test_model.py`: 6 tests (no future leak; hazard periods and censoring; censored sample and drug split; LSTM windows; GNN time filter; end-to-end of all five models on fake data). `tests/test_pipeline.py`: sustained-lead cases added. 12 tests pass.
- `requirements.txt`: + torch, pytest. On macOS install lightgbm and torch from conda-forge: the pip wheels each bundle OpenMP and crash together. The env used for these runs was a temporary conda env in a scratch directory; it may be gone.

Commands (repo root), with run times on Ariya's 8 GB laptop:

1. `python -m src.run_milestone --only report` (about 40 min)
2. `python -m src.gnn_family` (about 10 min; downloads SIDER to data/sider/, caches ATC classes in data/atc_classes.csv, writes data/gnn_family_{PT,HLT,SMQ}.npz)
3. `python -m src.train_gbm --level PT --family --models gbm gbm_no_gnn hazard lstm lstm_nopre` (1 h 35 min; HLT 45 min; SMQ 16 min)
4. `python -m pytest tests -q`

## 9. Repo state (as of 2026-12-06)

- Ariya committed all code and model results on `ariya-branch` as 94d5da6 ("added new logs, edited evaluation fixes"). It is NOT pushed: origin/ariya-branch is at 8762ff9.
- `results/milestone/` is in .gitignore, so the refreshed baseline results are not in git. Either un-ignore and commit, or share them separately.
- `results/model/quick/` (a 3-group smoke test, meaningless numbers) was committed by accident and should be removed. `results/model/PT/example_methylphenidate_*.png` are stale figures from the first run, not referenced by the current README.
- `data/` (FAERS DuckDB, SIDER, ATC cache, GNN scores) stays out of git by design.

## 10. Figures in this handoff

- `figures/ranking_lift_all_levels.png`: Ranking lift, all levels
- `figures/milestone_lead_vs_false_alarms.png`: Baselines: sustained lead vs false alarms per drug-year for fixed PRR/ROR rules, PT level
- `figures/milestone_example_pravastatin.png`: Baseline example: PRR over time for one labelled pair
- `figures/PT_lead_vs_precision.png`: PT: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)
- `figures/PT_calibration.png`: PT: calibration on test years (ANY)
- `figures/PT_feature_importance.png`: PT: LightGBM feature importance (share of split gain)
- `figures/PT_example_icosapent_3.png`: PT example: model probability and PRR lower bound before a real label change (icosapent)
- `figures/PT_example_neratinib_1.png`: PT example: model probability and PRR lower bound before a real label change (neratinib)
- `figures/PT_example_secnidazole_2.png`: PT example: model probability and PRR lower bound before a real label change (secnidazole)
- `figures/HLT_lead_vs_precision.png`: HLT: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)
- `figures/HLT_calibration.png`: HLT: calibration on test years (ANY)
- `figures/HLT_feature_importance.png`: HLT: LightGBM feature importance (share of split gain)
- `figures/HLT_example_dapsone_3.png`: HLT example: model probability and PRR lower bound before a real label change (dapsone)
- `figures/HLT_example_decitabine_1.png`: HLT example: model probability and PRR lower bound before a real label change (decitabine)
- `figures/HLT_example_lapatinib_2.png`: HLT example: model probability and PRR lower bound before a real label change (lapatinib)
- `figures/SMQ_lead_vs_precision.png`: SMQ: catch rate and median sustained lead vs test precision (rows 1-2), median lead vs false alarms per drug-year with min-max over test years (row 3)
- `figures/SMQ_calibration.png`: SMQ: calibration on test years (ANY)
- `figures/SMQ_feature_importance.png`: SMQ: LightGBM feature importance (share of split gain)
- `figures/SMQ_example_aspirin_1.png`: SMQ example: model probability and PRR lower bound before a real label change (aspirin)
- `figures/SMQ_example_nabumetone_2.png`: SMQ example: model probability and PRR lower bound before a real label change (nabumetone)
- `figures/SMQ_example_pasireotide_3.png`: SMQ example: model probability and PRR lower bound before a real label change (pasireotide)
