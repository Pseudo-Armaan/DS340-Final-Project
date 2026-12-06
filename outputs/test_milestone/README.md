# Halfway milestone: data, answer keys, and baselines

## Cleaned data

_not available yet_

## Answer keys

_not available yet_

## LLM extraction accuracy (hand-checked sample)

_not available yet_

## Rolling splits (rows and positives)

| level   | target      |   test_year |   train_rows |   train_pos |   test_rows |   test_pos |
|:--------|:------------|------------:|-------------:|------------:|------------:|-----------:|
| PT      | y_label_ANY |        2018 |        17497 |         103 |        8715 |         49 |
| PT      | y_label_ANY |        2019 |        26286 |         203 |        8685 |         73 |
| PT      | y_label_ANY |        2020 |        35001 |         252 |        8615 |         91 |
| PT      | y_label_ANY |        2021 |        43686 |         325 |        8524 |         54 |
| PT      | y_label_ANY |        2022 |        52301 |         416 |        8472 |         10 |
| PT      | y_label_EMA |        2018 |         9911 |          67 |        4933 |         17 |
| PT      | y_label_EMA |        2019 |        14893 |         127 |        4920 |         32 |
| PT      | y_label_EMA |        2020 |        19826 |         144 |        4888 |         42 |
| PT      | y_label_EMA |        2021 |        24746 |         176 |        4846 |         22 |
| PT      | y_label_EMA |        2022 |        29634 |         218 |        4826 |          0 |
| PT      | y_label_FDA |        2018 |        11012 |          36 |        5558 |         32 |
| PT      | y_label_FDA |        2019 |        16592 |          76 |        5541 |         41 |
| PT      | y_label_FDA |        2020 |        22150 |         108 |        5503 |         49 |
| PT      | y_label_FDA |        2021 |        27691 |         149 |        5454 |         32 |
| PT      | y_label_FDA |        2022 |        33194 |         198 |        5424 |         10 |
| PT      | y_signal    |        2018 |        34514 |         247 |       17552 |         96 |
| PT      | y_signal    |        2019 |        52047 |         358 |       17531 |         94 |
| PT      | y_signal    |        2020 |        69599 |         454 |       17488 |         84 |
| PT      | y_signal    |        2021 |        87130 |         548 |       17430 |         79 |
| PT      | y_signal    |        2022 |       104618 |         632 |       17380 |         13 |

## Baseline ranking quality (mean AUPRC over test years)

| level   | target      | score   |   auprc |   base_rate |   precision_at_100 |
|:--------|:------------|:--------|--------:|------------:|-------------------:|
| PT      | y_label_ANY | a       |  0.0732 |     0.00642 |             0.062  |
| PT      | y_label_ANY | prr     |  0.232  |     0.00642 |             0.25   |
| PT      | y_label_ANY | prr_lo  |  0.493  |     0.00642 |             0.312  |
| PT      | y_label_ANY | ror_lo  |  0.506  |     0.00642 |             0.312  |
| PT      | y_label_EMA | a       |  0.0816 |     0.00577 |             0.0425 |
| PT      | y_label_EMA | prr     |  0.0596 |     0.00577 |             0.075  |
| PT      | y_label_EMA | prr_lo  |  0.0988 |     0.00577 |             0.117  |
| PT      | y_label_EMA | ror_lo  |  0.101  |     0.00577 |             0.117  |
| PT      | y_label_FDA | a       |  0.0201 |     0.00595 |             0.03   |
| PT      | y_label_FDA | prr     |  0.106  |     0.00595 |             0.154  |
| PT      | y_label_FDA | prr_lo  |  0.113  |     0.00595 |             0.19   |
| PT      | y_label_FDA | ror_lo  |  0.114  |     0.00595 |             0.192  |
| PT      | y_signal    | a       |  0.059  |     0.00418 |             0.056  |
| PT      | y_signal    | prr     |  0.131  |     0.00418 |             0.178  |
| PT      | y_signal    | prr_lo  |  0.371  |     0.00418 |             0.366  |
| PT      | y_signal    | ror_lo  |  0.395  |     0.00418 |             0.366  |

## Lead time vs. false alarms (fixed rules)

![lead vs false alarms](lead_vs_false_alarms.png)

| level   | regulator   | rule   |   cutoff |   catch_rate |   median_lead_months |   warning_precision |   false_alarms_per_drug_year |
|:--------|:------------|:-------|---------:|-------------:|---------------------:|--------------------:|-----------------------------:|
| PT      | FDA         | ROR    |      1   |        0.8   |                 12.5 |              0.0662 |                      0.928   |
| PT      | FDA         | PRR    |      1.5 |        0.75  |                 11   |              0.153  |                      0.329   |
| PT      | ANY         | ROR    |      1   |        0.8   |                  9.5 |              0.104  |                      0.792   |
| PT      | ANY         | PRR    |      1.5 |        0.675 |                  9   |              0.229  |                      0.267   |
| PT      | FDA         | ROR    |      1.5 |        0.55  |                  9   |              0.55   |                      0.0592  |
| PT      | EMA         | PRR    |      1.5 |        0.6   |                  8.5 |              0.2    |                      0.294   |
| PT      | EMA         | ROR    |      1   |        0.8   |                  7.5 |              0.113  |                      0.691   |
| PT      | ANY         | ROR    |      1.5 |        0.5   |                  7.5 |              0.783  |                      0.0208  |
| PT      | EMA         | ROR    |      2   |        0.25  |                  6   |              0.364  |                      0.0515  |
| PT      | FDA         | PRR    |      2   |        0.55  |                  6   |              0.323  |                      0.138   |
| PT      | EMA         | PRR    |      2   |        0.35  |                  6   |              0.4    |                      0.0662  |
| PT      | EMA         | ROR    |      1.5 |        0.45  |                  6   |              0.438  |                      0.0662  |
| PT      | ANY         | PRR    |      2   |        0.45  |                  6   |              0.533  |                      0.0583  |
| PT      | EMA         | ROR    |      3   |        0.1   |                  5.5 |              0.25   |                      0.0441  |
| PT      | FDA         | ROR    |      2   |        0.45  |                  5   |              0.562  |                      0.0461  |
| PT      | ANY         | ROR    |      2   |        0.35  |                  5   |              0.929  |                      0.00417 |
| PT      | FDA         | PRR    |      3   |        0.1   |                  3   |              0.222  |                      0.0461  |
| PT      | ANY         | PRR    |      3   |        0.125 |                  3   |              0.714  |                      0.00833 |
| PT      | EMA         | PRR    |      3   |        0.15  |                  3   |              0.273  |                      0.0588  |
| PT      | ANY         | ROR    |      3   |        0.075 |                  3   |              1      |                      0       |
| PT      | FDA         | ROR    |      3   |        0.05  |                  2   |              0.2    |                      0.0263  |
| PT      | EMA         | PRR    |      5   |        0     |                nan   |              0      |                      0.0368  |
| PT      | EMA         | PRR    |      8   |        0     |                nan   |              0      |                      0.00735 |
| PT      | EMA         | ROR    |      5   |        0     |                nan   |              0      |                      0.0368  |
| PT      | FDA         | PRR    |      5   |        0     |                nan   |              0      |                      0.0263  |
| PT      | FDA         | PRR    |      8   |        0     |                nan   |              0      |                      0.0132  |
| PT      | FDA         | ROR    |      5   |        0     |                nan   |              0      |                      0.0263  |
| PT      | ANY         | PRR    |      5   |        0     |                nan   |            nan      |                      0       |
| PT      | ANY         | PRR    |      8   |        0     |                nan   |            nan      |                      0       |
| PT      | ANY         | ROR    |      5   |        0     |                nan   |            nan      |                      0       |

## Lead time at 50% precision (cutoff picked on train years)

| level   | regulator   |   test_year | score   |   cutoff |   train_positives |   test_label_changes |   catch_rate |   median_lead_months |   test_precision |
|:--------|:------------|------------:|:--------|---------:|------------------:|---------------------:|-------------:|---------------------:|-----------------:|
| PT      | EMA         |        2018 | prr_lo  |     1.61 |                67 |                    3 |        0.667 |                    5 |           0.214  |
| PT      | EMA         |        2019 | prr_lo  |     1.25 |               127 |                    0 |      nan     |                  nan |           0.0882 |
| PT      | EMA         |        2020 | prr_lo  |     3.22 |               144 |                    5 |        0     |                  nan |           0      |
| PT      | EMA         |        2021 | prr_lo  |   nan    |               176 |                  nan |      nan     |                  nan |         nan      |
| PT      | EMA         |        2022 | prr_lo  |   nan    |               218 |                  nan |      nan     |                  nan |         nan      |
| PT      | FDA         |        2018 | prr_lo  |   nan    |                36 |                  nan |      nan     |                  nan |         nan      |
| PT      | FDA         |        2019 | prr_lo  |   nan    |                76 |                  nan |      nan     |                  nan |         nan      |
| PT      | FDA         |        2020 | prr_lo  |   nan    |               108 |                  nan |      nan     |                  nan |         nan      |
| PT      | FDA         |        2021 | prr_lo  |   nan    |               149 |                  nan |      nan     |                  nan |         nan      |
| PT      | FDA         |        2022 | prr_lo  |   nan    |               198 |                  nan |      nan     |                  nan |         nan      |
| PT      | ANY         |        2018 | prr_lo  |     2    |               103 |                    6 |        0.333 |                    3 |           1      |
| PT      | ANY         |        2019 | prr_lo  |     1.29 |               203 |                    2 |        0     |                  nan |           0.517  |
| PT      | ANY         |        2020 | prr_lo  |     1.28 |               252 |                   10 |        0.7   |                   12 |           0.547  |
| PT      | ANY         |        2021 | prr_lo  |     1.28 |               325 |                    5 |        0.6   |                    4 |           0.574  |
| PT      | ANY         |        2022 | prr_lo  |     1.26 |               416 |                    3 |        0.667 |                   12 |           0.333  |

## Example

![example](example_drug49.png)
