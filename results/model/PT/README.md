# Main model: gradient boosted trees vs. PRR/ROR

Training sample: y_label_ANY: 341,519 rows / 33,117 positives, y_label_FDA: 263,765 rows / 31,178 positives

## Ranking quality on test years (mean over 2018-2022)

| target      | score   |    auprc |   precision_at_100 |   base_rate |
|:------------|:--------|---------:|-------------------:|------------:|
| y_label_ANY | model   | 0.00196  |              0.002 |    0.000548 |
| y_label_ANY | prr_lo  | 0.000834 |              0     |    0.000548 |
| y_label_ANY | ror_lo  | 0.00084  |              0     |    0.000548 |
| y_label_FDA | model   | 0.00217  |              0.004 |    0.000672 |
| y_label_FDA | prr_lo  | 0.000989 |              0     |    0.000672 |
| y_label_FDA | ror_lo  | 0.000996 |              0     |    0.000672 |

## Lead time at 5% target precision (cutoff picked on calib year)

| target      | score   |   target_precision |   label_changes |   test_precision |   median_lead_months |   warnings |   catch_rate |
|:------------|:--------|-------------------:|----------------:|-----------------:|---------------------:|-----------:|-------------:|
| y_label_ANY | model   |               0.05 |            2538 |          0.00376 |                 27.5 |   4.74e+04 |       0.0512 |
| y_label_ANY | prr_lo  |               0.05 |            2538 |        nan       |                nan   |   0        |       0      |
| y_label_ANY | ror_lo  |               0.05 |            2538 |        nan       |                nan   |   0        |       0      |
| y_label_FDA | model   |               0.05 |            2282 |          0.00274 |                 37.8 |   1.13e+05 |       0.113  |
| y_label_FDA | prr_lo  |               0.05 |            2282 |        nan       |                nan   |   0        |       0      |
| y_label_FDA | ror_lo  |               0.05 |            2282 |        nan       |                nan   |   0        |       0      |

## Lead time vs. precision

![lead vs precision](lead_vs_precision.png)

| target      | score   |   target_precision |   label_changes |   test_precision |   median_lead_months |   warnings |   catch_rate |
|:------------|:--------|-------------------:|----------------:|-----------------:|---------------------:|-----------:|-------------:|
| y_label_ANY | model   |              0.005 |            2538 |         0.00157  |                 49.2 |   6.25e+06 |     0.563    |
| y_label_ANY | model   |              0.01  |            2538 |         0.00219  |                 43.7 |   2.3e+06  |     0.424    |
| y_label_ANY | model   |              0.02  |            2538 |         0.0026   |                 36.7 |   6.45e+05 |     0.255    |
| y_label_ANY | model   |              0.05  |            2538 |         0.00376  |                 27.5 |   4.74e+04 |     0.0512   |
| y_label_ANY | model   |              0.1   |            2538 |         0.00526  |                 19   |   5.42e+03 |     0.0169   |
| y_label_ANY | model   |              0.2   |            2538 |         0.00503  |                 18.8 |   1.04e+03 |     0.00276  |
| y_label_ANY | model   |              0.3   |            2538 |         0.00442  |                 27   | 311        |     0.00158  |
| y_label_ANY | model   |              0.5   |            2538 |         0        |                nan   |  19        |     0        |
| y_label_ANY | prr_lo  |              0.005 |            2538 |         0.00161  |                 49.5 |   8.1e+03  |     0.000788 |
| y_label_ANY | prr_lo  |              0.01  |            2538 |         0        |                 39   |   2.02e+03 |     0.000394 |
| y_label_ANY | prr_lo  |              0.02  |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | prr_lo  |              0.05  |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | prr_lo  |              0.1   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | prr_lo  |              0.2   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | prr_lo  |              0.3   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | prr_lo  |              0.5   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.005 |            2538 |         0.00169  |                 49.3 |   2.32e+04 |     0.00276  |
| y_label_ANY | ror_lo  |              0.01  |            2538 |         0        |                 39   |   2.07e+03 |     0.000394 |
| y_label_ANY | ror_lo  |              0.02  |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.05  |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.1   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.2   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.3   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_ANY | ror_lo  |              0.5   |            2538 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | model   |              0.005 |            2282 |         0.00177  |                 51.8 |   6.22e+06 |     0.613    |
| y_label_FDA | model   |              0.01  |            2282 |         0.00247  |                 45.8 |   2.39e+06 |     0.504    |
| y_label_FDA | model   |              0.02  |            2282 |         0.00289  |                 41.8 |   7.47e+05 |     0.32     |
| y_label_FDA | model   |              0.05  |            2282 |         0.00274  |                 37.8 |   1.13e+05 |     0.113    |
| y_label_FDA | model   |              0.1   |            2282 |         0.00444  |                 31.5 |   8.37e+03 |     0.021    |
| y_label_FDA | model   |              0.2   |            2282 |         0.000505 |                 46.5 | 901        |     0.00307  |
| y_label_FDA | model   |              0.3   |            2282 |         0        |                 52.5 | 244        |     0.00175  |
| y_label_FDA | model   |              0.5   |            2282 |         0        |                nan   |   6        |     0        |
| y_label_FDA | prr_lo  |              0.005 |            2282 |         0.000882 |                 41.7 |   1.31e+06 |     0.124    |
| y_label_FDA | prr_lo  |              0.01  |            2282 |         0.00313  |                 56   |   1.92e+03 |     0.000438 |
| y_label_FDA | prr_lo  |              0.02  |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | prr_lo  |              0.05  |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | prr_lo  |              0.1   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | prr_lo  |              0.2   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | prr_lo  |              0.3   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | prr_lo  |              0.5   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.005 |            2282 |         0.000916 |                 43.3 |   1.35e+06 |     0.128    |
| y_label_FDA | ror_lo  |              0.01  |            2282 |         0.00312  |                 56   |   1.92e+03 |     0.000438 |
| y_label_FDA | ror_lo  |              0.02  |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.05  |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.1   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.2   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.3   |            2282 |       nan        |                nan   |   0        |     0        |
| y_label_FDA | ror_lo  |              0.5   |            2282 |       nan        |                nan   |   0        |     0        |

## Calibration

![calibration](calibration.png)

## Feature importance

![importance](feature_importance.png)

| feature          |   share_of_gain |
|:-----------------|----------------:|
| drug_share       |          0.0988 |
| drug_n_signals   |          0.0814 |
| log_a            |          0.0752 |
| drug_n_events    |          0.0647 |
| event_share      |          0.0613 |
| log_drug_n       |          0.055  |
| share_serious    |          0.0476 |
| share_consumer   |          0.0456 |
| drug_age         |          0.0454 |
| max_log_prr_lo   |          0.0434 |
| share_hp         |          0.0432 |
| log_event_n      |          0.0404 |
| log_chi2         |          0.0326 |
| pair_age         |          0.0263 |
| below_max_prr_lo |          0.0252 |

## AUPRC by test year

| level   | target      |   test_year | score   |    rows |   positives |   base_rate |    auprc |   precision_at_100 |
|:--------|:------------|------------:|:--------|--------:|------------:|------------:|---------:|-------------------:|
| PT      | y_label_ANY |        2018 | model   | 5532196 |        5600 |    0.00101  | 0.00327  |               0    |
| PT      | y_label_ANY |        2018 | prr_lo  | 5532196 |        5600 |    0.00101  | 0.0016   |               0    |
| PT      | y_label_ANY |        2018 | ror_lo  | 5532196 |        5600 |    0.00101  | 0.00162  |               0    |
| PT      | y_label_ANY |        2019 | model   | 6386468 |        4059 |    0.000636 | 0.00205  |               0    |
| PT      | y_label_ANY |        2019 | prr_lo  | 6386468 |        4059 |    0.000636 | 0.000919 |               0    |
| PT      | y_label_ANY |        2019 | ror_lo  | 6386468 |        4059 |    0.000636 | 0.000925 |               0    |
| PT      | y_label_ANY |        2020 | model   | 7188826 |        3657 |    0.000509 | 0.00238  |               0.01 |
| PT      | y_label_ANY |        2020 | prr_lo  | 7188826 |        3657 |    0.000509 | 0.000774 |               0    |
| PT      | y_label_ANY |        2020 | ror_lo  | 7188826 |        3657 |    0.000509 | 0.000777 |               0    |
| PT      | y_label_ANY |        2021 | model   | 7906949 |        2801 |    0.000354 | 0.00148  |               0    |
| PT      | y_label_ANY |        2021 | prr_lo  | 7906949 |        2801 |    0.000354 | 0.000513 |               0    |
| PT      | y_label_ANY |        2021 | ror_lo  | 7906949 |        2801 |    0.000354 | 0.000515 |               0    |
| PT      | y_label_ANY |        2022 | model   | 8483769 |        1946 |    0.000229 | 0.000608 |               0    |
| PT      | y_label_ANY |        2022 | prr_lo  | 8483769 |        1946 |    0.000229 | 0.000359 |               0    |
| PT      | y_label_ANY |        2022 | ror_lo  | 8483769 |        1946 |    0.000229 | 0.000362 |               0    |
| PT      | y_label_FDA |        2018 | model   | 4179923 |        5239 |    0.00125  | 0.00333  |               0    |
| PT      | y_label_FDA |        2018 | prr_lo  | 4179923 |        5239 |    0.00125  | 0.00193  |               0    |
| PT      | y_label_FDA |        2018 | ror_lo  | 4179923 |        5239 |    0.00125  | 0.00195  |               0    |
| PT      | y_label_FDA |        2019 | model   | 4808212 |        3666 |    0.000762 | 0.00242  |               0    |
| PT      | y_label_FDA |        2019 | prr_lo  | 4808212 |        3666 |    0.000762 | 0.00105  |               0    |
| PT      | y_label_FDA |        2019 | ror_lo  | 4808212 |        3666 |    0.000762 | 0.00106  |               0    |
| PT      | y_label_FDA |        2020 | model   | 5396994 |        3280 |    0.000608 | 0.00245  |               0.02 |
| PT      | y_label_FDA |        2020 | prr_lo  | 5396994 |        3280 |    0.000608 | 0.000912 |               0    |
| PT      | y_label_FDA |        2020 | ror_lo  | 5396994 |        3280 |    0.000608 | 0.000917 |               0    |
| PT      | y_label_FDA |        2021 | model   | 5928269 |        2706 |    0.000456 | 0.00177  |               0    |
| PT      | y_label_FDA |        2021 | prr_lo  | 5928269 |        2706 |    0.000456 | 0.000642 |               0    |
| PT      | y_label_FDA |        2021 | ror_lo  | 5928269 |        2706 |    0.000456 | 0.000644 |               0    |
| PT      | y_label_FDA |        2022 | model   | 6337235 |        1786 |    0.000282 | 0.000883 |               0    |
| PT      | y_label_FDA |        2022 | prr_lo  | 6337235 |        1786 |    0.000282 | 0.000409 |               0    |
| PT      | y_label_FDA |        2022 | ror_lo  | 6337235 |        1786 |    0.000282 | 0.000413 |               0    |

![example_methylphenidate_1.png](example_methylphenidate_1.png)

![example_methylphenidate_2.png](example_methylphenidate_2.png)

![example_methylphenidate_3.png](example_methylphenidate_3.png)
