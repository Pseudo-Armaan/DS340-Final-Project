# Learned models vs. PRR/ROR

Training sample: y_label_ANY: 35,918 positive rows, y_label_FDA: 33,884 positive rows, y_label_EMA: 2,509 positive rows

Rows: pairs with >= 3 cases at the row's month. PRR/ROR here are scored on exactly the models' rows, calib years and test years, so these baseline numbers differ from results/milestone/ (all rows, cutoffs picked on all train years).

Lead = sustained lead (see evaluate_baselines.sustained_lead). Catch rate = warning on in the 12 months before the label change. Lead and false alarms are medians over test years (min/max = spread); catch rate and test precision are pooled.

## Ranking quality on test years (mean over 2018-2022)

| target      | score      |    auprc |   precision_at_100 |   base_rate |
|:------------|:-----------|---------:|-------------------:|------------:|
| y_label_ANY | gbm        | 0.00287  |              0.016 |    0.000548 |
| y_label_ANY | gbm_no_gnn | 0.00219  |              0     |    0.000548 |
| y_label_ANY | hazard     | 0.0028   |              0.006 |    0.000548 |
| y_label_ANY | lstm       | 0.00318  |              0.006 |    0.000548 |
| y_label_ANY | lstm_nopre | 0.00326  |              0     |    0.000548 |
| y_label_ANY | prr_lo     | 0.000834 |              0     |    0.000548 |
| y_label_ANY | ror_lo     | 0.00084  |              0     |    0.000548 |
| y_label_EMA | gbm        | 0.000353 |              0     |    0.000105 |
| y_label_EMA | gbm_no_gnn | 0.000369 |              0     |    0.000105 |
| y_label_EMA | hazard     | 0.000633 |              0     |    0.000105 |
| y_label_EMA | lstm       | 0.000215 |              0     |    0.000105 |
| y_label_EMA | lstm_nopre | 0.000165 |              0     |    0.000105 |
| y_label_EMA | prr_lo     | 0.000238 |              0     |    0.000105 |
| y_label_EMA | ror_lo     | 0.00024  |              0     |    0.000105 |
| y_label_FDA | gbm        | 0.00373  |              0.066 |    0.000672 |
| y_label_FDA | gbm_no_gnn | 0.00271  |              0     |    0.000672 |
| y_label_FDA | hazard     | 0.00306  |              0     |    0.000672 |
| y_label_FDA | lstm       | 0.00396  |              0.002 |    0.000672 |
| y_label_FDA | lstm_nopre | 0.00401  |              0.014 |    0.000672 |
| y_label_FDA | prr_lo     | 0.000989 |              0     |    0.000672 |
| y_label_FDA | ror_lo     | 0.000996 |              0     |    0.000672 |

## Lead time at 5% target precision (cutoff picked on calib year)

`target_precision` is what the cutoff was chosen for on calib rows; `test_precision` is what it actually achieved on test rows. Read the second one.

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |   fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|---------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |               0.05 |            2538 |         2.68e+03 | 282        |                 16   |       15   |       17   |                       0.18   |   0.117  |   0.242  |       2 |     0.00118  |          0.00559 |
| y_label_ANY | gbm_no_gnn |               0.05 |            2538 |         4.64e+03 | 381        |                nan   |      nan   |      nan   |                       0.484  |   0.484  |   0.484  |       1 |     0        |          0       |
| y_label_ANY | hazard     |               0.05 |            2538 |         1.13e+04 |   1.3e+03  |                 10   |        9   |       11   |                       0.231  |   0.229  |   1.21   |       3 |     0.00867  |          0.00664 |
| y_label_ANY | lstm       |               0.05 |            2538 |         1.74e+03 |  27        |                  7   |        7   |        7   |                       0.0172 |   0.0127 |   0.0217 |       2 |     0.000394 |          0.00459 |
| y_label_ANY | lstm_nopre |               0.05 |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_ANY | prr_lo     |               0.05 |            2538 |         2.02e+03 |  54        |                  8   |        8   |        8   |                       0.069  |   0.069  |   0.069  |       1 |     0.000394 |          0       |
| y_label_ANY | ror_lo     |               0.05 |            2538 |         2.06e+03 |  57        |                nan   |      nan   |      nan   |                       0.0728 |   0.0728 |   0.0728 |       1 |     0        |          0       |
| y_label_EMA | gbm        |               0.05 |             297 |       598        | 152        |                nan   |      nan   |      nan   |                       0.125  |   0.116  |   0.304  |       3 |     0        |          0       |
| y_label_EMA | gbm_no_gnn |               0.05 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_EMA | hazard     |               0.05 |             297 |         1.55e+03 | 207        |                nan   |      nan   |      nan   |                       0.373  |   0.182  |   0.563  |       2 |     0        |          0       |
| y_label_EMA | lstm       |               0.05 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |               0.05 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |               0.05 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |               0.05 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |        nan       |
| y_label_FDA | gbm        |               0.05 |            2282 |         1.46e+03 | 215        |                 10   |       10   |       10   |                       0.345  |   0.345  |   0.345  |       1 |     0.00131  |          0.0144  |
| y_label_FDA | gbm_no_gnn |               0.05 |            2282 |         3.83e+03 | 655        |                  5   |        5   |        5   |                       1.07   |   1.07   |   1.07   |       1 |     0.00131  |          0.00366 |
| y_label_FDA | hazard     |               0.05 |            2282 |         1.18e+04 |   1.09e+03 |                  7.5 |        4.5 |       12   |                       0.282  |   0.188  |   1.01   |       4 |     0.00833  |          0.00858 |
| y_label_FDA | lstm       |               0.05 |            2282 |         1.87e+04 | 519        |                 25.5 |       25.5 |       25.5 |                       0.419  |   0.0663 |   0.772  |       2 |     0.00263  |          0.00417 |
| y_label_FDA | lstm_nopre |               0.05 |            2282 |         3.14e+04 |   1.08e+03 |                 12.5 |       12.5 |       12.5 |                       1.77   |   1.77   |   1.77   |       1 |     0.0123   |          0.00771 |
| y_label_FDA | prr_lo     |               0.05 |            2282 |         1.74e+03 |  53        |                 16   |       16   |       16   |                       0.0858 |   0.0858 |   0.0858 |       1 |     0.000438 |          0.00345 |
| y_label_FDA | ror_lo     |               0.05 |            2282 |         1.74e+03 |  61        |                 16   |       16   |       16   |                       0.0987 |   0.0987 |   0.0987 |       1 |     0.000438 |          0.00344 |

## Lead time vs. precision and false alarms

![lead vs precision](lead_vs_precision.png)

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |   fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|---------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |              0.005 |            2538 |         4.7e+06  |   1.26e+05 |                 38.5 |        9.5 |       50.5 |                      34.8    |   5.51   |  73      |       5 |     0.394    |         0.00211  |
| y_label_ANY | gbm        |              0.01  |            2538 |         9.96e+05 |   5.06e+04 |                 20   |        6   |       27.5 |                       7.55   |   0.984  |  42.6    |       5 |     0.174    |         0.00406  |
| y_label_ANY | gbm        |              0.02  |            2538 |         7.63e+04 |   7.6e+03  |                 15   |       11   |       17   |                       0.591  |   0.365  |   8.84   |       3 |     0.0315   |         0.00672  |
| y_label_ANY | gbm        |              0.05  |            2538 |         2.68e+03 | 282        |                 16   |       15   |       17   |                       0.18   |   0.117  |   0.242  |       2 |     0.00118  |         0.00559  |
| y_label_ANY | gbm        |              0.1   |            2538 |       196        |  11        |                 17   |       17   |       17   |                       0.0141 |   0.0141 |   0.0141 |       1 |     0.000394 |         0.0153   |
| y_label_ANY | gbm        |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm        |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm        |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.005 |            2538 |         4.23e+06 |   1.24e+05 |                 28   |        6   |       42   |                      27.5    |   0.771  |  86.3    |       5 |     0.344    |         0.00205  |
| y_label_ANY | gbm_no_gnn |              0.01  |            2538 |         6.2e+05  |   3.8e+04  |                 17.5 |       11   |       24   |                       1.33   |   0.332  |  47.5    |       3 |     0.121    |         0.00426  |
| y_label_ANY | gbm_no_gnn |              0.02  |            2538 |         4.14e+04 |   7.02e+03 |                  9.5 |        9   |       10   |                       4.53   |   0.599  |   8.46   |       2 |     0.0177   |         0.00481  |
| y_label_ANY | gbm_no_gnn |              0.05  |            2538 |         4.64e+03 | 381        |                nan   |      nan   |      nan   |                       0.484  |   0.484  |   0.484  |       1 |     0        |         0        |
| y_label_ANY | gbm_no_gnn |              0.1   |            2538 |         4.62e+03 | 386        |                nan   |      nan   |      nan   |                       0.49   |   0.49   |   0.49   |       1 |     0        |         0        |
| y_label_ANY | gbm_no_gnn |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | hazard     |              0.005 |            2538 |         3.9e+06  |   9.98e+04 |                 38   |        8   |       55   |                      21.9    |   4.16   |  57.8    |       5 |     0.374    |         0.00242  |
| y_label_ANY | hazard     |              0.01  |            2538 |         8.83e+05 |   4.01e+04 |                 16.5 |       10   |       29   |                       8.59   |   0.556  |  33.9    |       4 |     0.17     |         0.00426  |
| y_label_ANY | hazard     |              0.02  |            2538 |         1.02e+05 |   8.55e+03 |                 10.5 |        2   |       13   |                       0.683  |   0.324  |   9.34   |       4 |     0.0418   |         0.00673  |
| y_label_ANY | hazard     |              0.05  |            2538 |         1.13e+04 |   1.3e+03  |                 10   |        9   |       11   |                       0.231  |   0.229  |   1.21   |       3 |     0.00867  |         0.00664  |
| y_label_ANY | hazard     |              0.1   |            2538 |         1.24e+03 | 169        |                 10   |       10   |       10   |                       0.108  |   0.0647 |   0.152  |       2 |     0.00197  |         0        |
| y_label_ANY | hazard     |              0.2   |            2538 |       320        |  56        |                  5   |        5   |        5   |                       0.072  |   0.072  |   0.072  |       1 |     0.00118  |         0        |
| y_label_ANY | hazard     |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | hazard     |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.005 |            2538 |         4.66e+06 |   7.35e+04 |                 55   |       49   |       60   |                      16.5    |   1.99   |  59.9    |       4 |     0.375    |         0.00214  |
| y_label_ANY | lstm       |              0.01  |            2538 |         1.33e+06 |   2.34e+04 |                 41.8 |       11   |       60   |                       4.83   |   0.0406 |  20.4    |       4 |     0.204    |         0.00405  |
| y_label_ANY | lstm       |              0.02  |            2538 |         1.96e+05 |   4.91e+03 |                 26.8 |        8.5 |       40   |                       1.12   |   0.0305 |   4.03   |       4 |     0.0528   |         0.00685  |
| y_label_ANY | lstm       |              0.05  |            2538 |         1.74e+03 |  27        |                  7   |        7   |        7   |                       0.0172 |   0.0127 |   0.0217 |       2 |     0.000394 |         0.00459  |
| y_label_ANY | lstm       |              0.1   |            2538 |       265        |   9        |                nan   |      nan   |      nan   |                       0.0114 |   0.0114 |   0.0114 |       1 |     0        |         0        |
| y_label_ANY | lstm       |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.005 |            2538 |         5.08e+06 |   7.85e+04 |                 55   |       49   |       60   |                      17.5    |   1.31   |  65      |       4 |     0.389    |         0.00206  |
| y_label_ANY | lstm_nopre |              0.01  |            2538 |         1.46e+06 |   2.68e+04 |                 42   |       35.5 |       59.5 |                       6.81   |   4.04   |  23.8    |       3 |     0.218    |         0.00394  |
| y_label_ANY | lstm_nopre |              0.02  |            2538 |         2.19e+05 |   5.65e+03 |                 22.8 |       19   |       26.5 |                       3.64   |   2.15   |   5.12   |       2 |     0.0563   |         0.00651  |
| y_label_ANY | lstm_nopre |              0.05  |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.1   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.005 |            2538 |         7.65e+05 |   2.41e+04 |                 42   |       32   |       46   |                       0.629  |   0.135  |  29.9    |       4 |     0.0532   |         0.00159  |
| y_label_ANY | prr_lo     |              0.01  |            2538 |         1.35e+04 | 354        |                 60   |       60   |       60   |                       0.226  |   0.0838 |   0.368  |       2 |     0.000394 |         0.000444 |
| y_label_ANY | prr_lo     |              0.02  |            2538 |         3.52e+03 | 103        |                 58   |       58   |       58   |                       0.132  |   0.132  |   0.132  |       1 |     0.000394 |         0.0017   |
| y_label_ANY | prr_lo     |              0.05  |            2538 |         2.02e+03 |  54        |                  8   |        8   |        8   |                       0.069  |   0.069  |   0.069  |       1 |     0.000394 |         0        |
| y_label_ANY | prr_lo     |              0.1   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.005 |            2538 |         7.76e+05 |   2.44e+04 |                 41.5 |       32   |       46   |                       0.634  |   0.148  |  30.2    |       4 |     0.0544   |         0.00158  |
| y_label_ANY | ror_lo     |              0.01  |            2538 |         1.38e+04 | 359        |                 60   |       60   |       60   |                       0.229  |   0.0799 |   0.378  |       2 |     0.000394 |         0.000436 |
| y_label_ANY | ror_lo     |              0.02  |            2538 |         3.77e+03 | 112        |                 60   |       60   |       60   |                       0.143  |   0.143  |   0.143  |       1 |     0.000394 |         0.00159  |
| y_label_ANY | ror_lo     |              0.05  |            2538 |         2.06e+03 |  57        |                nan   |      nan   |      nan   |                       0.0728 |   0.0728 |   0.0728 |       1 |     0        |         0        |
| y_label_ANY | ror_lo     |              0.1   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.2   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.3   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.5   |            2538 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm        |              0.005 |             297 |         1.02e+05 |   1.61e+04 |                  9.5 |        7   |       12   |                      13      |   4.51   |  18.5    |       5 |     0.0303   |         0.000558 |
| y_label_EMA | gbm        |              0.01  |             297 |         1.76e+04 |   3.46e+03 |                  8.5 |        7   |       10   |                       3.18   |   1.49   |   4.58   |       4 |     0.00673  |         0.000683 |
| y_label_EMA | gbm        |              0.02  |             297 |         4.37e+03 | 932        |                  5   |        5   |        5   |                       1.09   |   0.456  |   1.8    |       3 |     0.00337  |         0        |
| y_label_EMA | gbm        |              0.05  |             297 |       598        | 152        |                nan   |      nan   |      nan   |                       0.125  |   0.116  |   0.304  |       3 |     0        |         0        |
| y_label_EMA | gbm        |              0.1   |             297 |       159        |  44        |                nan   |      nan   |      nan   |                       0.157  |   0.157  |   0.157  |       1 |     0        |         0        |
| y_label_EMA | gbm        |              0.2   |             297 |        60        |  19        |                nan   |      nan   |      nan   |                       0.0679 |   0.0679 |   0.0679 |       1 |     0        |         0        |
| y_label_EMA | gbm        |              0.3   |             297 |         3        |   3        |                nan   |      nan   |      nan   |                       0.0107 |   0.0107 |   0.0107 |       1 |     0        |         0        |
| y_label_EMA | gbm        |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.005 |             297 |         1.03e+05 |   1.64e+04 |                  9   |        8   |       12   |                      15.9    |   1.99   |  18.9    |       5 |     0.0505   |         0.000894 |
| y_label_EMA | gbm_no_gnn |              0.01  |             297 |         1.78e+04 |   3.69e+03 |                 20   |       17   |       23   |                       3.11   |   2.99   |   7.29   |       3 |     0.00673  |         0.000732 |
| y_label_EMA | gbm_no_gnn |              0.02  |             297 |         4.33e+03 | 929        |                nan   |      nan   |      nan   |                       1.68   |   1.42   |   1.95   |       2 |     0        |         0.000692 |
| y_label_EMA | gbm_no_gnn |              0.05  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | hazard     |              0.005 |             297 |         7.65e+04 |   8.23e+03 |                 11.5 |       10   |       16   |                      10.9    |   3.74   |  15.1    |       3 |     0.0269   |         0.000523 |
| y_label_EMA | hazard     |              0.01  |             297 |         2.56e+04 |   2.97e+03 |                 10.5 |        7   |       14   |                       3.91   |   0.964  |   5.86   |       3 |     0.00673  |         0.000742 |
| y_label_EMA | hazard     |              0.02  |             297 |         8.35e+03 |   1.2e+03  |                 14   |       14   |       14   |                       1.93   |   0.361  |   2.05   |       3 |     0.00337  |         0.00204  |
| y_label_EMA | hazard     |              0.05  |             297 |         1.55e+03 | 207        |                nan   |      nan   |      nan   |                       0.373  |   0.182  |   0.563  |       2 |     0        |         0        |
| y_label_EMA | hazard     |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | hazard     |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | hazard     |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | hazard     |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.005 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.01  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.02  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.05  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.005 |             297 |         4.12e+04 | 938        |                nan   |      nan   |      nan   |                       1.67   |   1.01   |   2.33   |       2 |     0        |         0.000121 |
| y_label_EMA | lstm_nopre |              0.01  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.02  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.05  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.005 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.01  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.02  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.05  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.005 |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.01  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.02  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.05  |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.1   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.2   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.3   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.5   |             297 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm        |              0.005 |            2282 |         5.33e+06 |   1.39e+05 |                 43   |        7   |       52   |                      32.3    |   3.19   |  99.8    |       5 |     0.462    |         0.00197  |
| y_label_FDA | gbm        |              0.01  |            2282 |         1.6e+06  |   7.99e+04 |                 15.8 |        7   |       35   |                      28      |   1.67   |  72.5    |       4 |     0.276    |         0.00377  |
| y_label_FDA | gbm        |              0.02  |            2282 |         1.78e+05 |   1.7e+04  |                 12.5 |       10   |       15   |                      13.9    |   0.564  |  27.3    |       2 |     0.0828   |         0.00743  |
| y_label_FDA | gbm        |              0.05  |            2282 |         1.46e+03 | 215        |                 10   |       10   |       10   |                       0.345  |   0.345  |   0.345  |       1 |     0.00131  |         0.0144   |
| y_label_FDA | gbm        |              0.1   |            2282 |         1.12e+03 | 183        |                 10   |       10   |       10   |                       0.293  |   0.293  |   0.293  |       1 |     0.000876 |         0.017    |
| y_label_FDA | gbm        |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm        |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm        |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.005 |            2282 |         5.18e+06 |   1.31e+05 |                 41.8 |        3.5 |       49   |                      53.7    |   5.71   | 100      |       4 |     0.41     |         0.00186  |
| y_label_FDA | gbm_no_gnn |              0.01  |            2282 |         9.35e+05 |   5.59e+04 |                 14   |        2   |       29   |                      25.6    |   2.25   |  63.5    |       3 |     0.206    |         0.00433  |
| y_label_FDA | gbm_no_gnn |              0.02  |            2282 |         1.12e+05 |   1.4e+04  |                 12   |       12   |       12   |                      11.4    |   0.302  |  22.5    |       2 |     0.0605   |         0.00672  |
| y_label_FDA | gbm_no_gnn |              0.05  |            2282 |         3.83e+03 | 655        |                  5   |        5   |        5   |                       1.07   |   1.07   |   1.07   |       1 |     0.00131  |         0.00366  |
| y_label_FDA | gbm_no_gnn |              0.1   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | hazard     |              0.005 |            2282 |         3.65e+06 |   9.08e+04 |                 42   |       21   |       48   |                      31.1    |   3.14   |  55.8    |       5 |     0.422    |         0.00265  |
| y_label_FDA | hazard     |              0.01  |            2282 |         8.96e+05 |   3.5e+04  |                 21   |       14.5 |       29   |                      10.3    |   0.865  |  22.9    |       5 |     0.188    |         0.00455  |
| y_label_FDA | hazard     |              0.02  |            2282 |         9.35e+04 |   7.5e+03  |                  5.5 |        3   |       21.5 |                       0.984  |   0.767  |   9.5    |       4 |     0.0324   |         0.0062   |
| y_label_FDA | hazard     |              0.05  |            2282 |         1.18e+04 |   1.09e+03 |                  7.5 |        4.5 |       12   |                       0.282  |   0.188  |   1.01   |       4 |     0.00833  |         0.00858  |
| y_label_FDA | hazard     |              0.1   |            2282 |         4.84e+03 | 388        |                  5.5 |        2   |        9   |                       0.312  |   0.112  |   0.512  |       2 |     0.00438  |         0.0109   |
| y_label_FDA | hazard     |              0.2   |            2282 |       719        |  94        |                  7   |        7   |        7   |                       0.0757 |   0.053  |   0.0985 |       2 |     0.000876 |         0.00139  |
| y_label_FDA | hazard     |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | hazard     |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.005 |            2282 |         5.36e+06 |   7.89e+04 |                 59.8 |       52   |       60   |                      22.4    |   3.01   |  81.1    |       4 |     0.443    |         0.00203  |
| y_label_FDA | lstm       |              0.01  |            2282 |         1.53e+06 |   2.53e+04 |                 44   |       41   |       60   |                       6.52   |   0.0387 |  28.2    |       4 |     0.265    |         0.00414  |
| y_label_FDA | lstm       |              0.02  |            2282 |         4.4e+05  |   8.36e+03 |                 35   |       34.5 |       40.5 |                       2.65   |   1.07   |   9.9    |       3 |     0.123    |         0.00633  |
| y_label_FDA | lstm       |              0.05  |            2282 |         1.87e+04 | 519        |                 25.5 |       25.5 |       25.5 |                       0.419  |   0.0663 |   0.772  |       2 |     0.00263  |         0.00417  |
| y_label_FDA | lstm       |              0.1   |            2282 |         1.16e+03 |  23        |                nan   |      nan   |      nan   |                       0.0372 |   0.0372 |   0.0372 |       1 |     0        |         0        |
| y_label_FDA | lstm       |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.005 |            2282 |         5.7e+06  |   8.55e+04 |                 59   |       53   |       60   |                      20.8    |   1.83   |  96.4    |       4 |     0.441    |         0.00191  |
| y_label_FDA | lstm_nopre |              0.01  |            2282 |         1.65e+06 |   2.55e+04 |                 44.5 |       44   |       60   |                       7.55   |   4.5    |  29.6    |       3 |     0.273    |         0.00395  |
| y_label_FDA | lstm_nopre |              0.02  |            2282 |         4.43e+05 |   8.3e+03  |                 34   |       34   |       51   |                       2.24   |   0.21   |  11.1    |       3 |     0.131    |         0.00635  |
| y_label_FDA | lstm_nopre |              0.05  |            2282 |         3.14e+04 |   1.08e+03 |                 12.5 |       12.5 |       12.5 |                       1.77   |   1.77   |   1.77   |       1 |     0.0123   |         0.00771  |
| y_label_FDA | lstm_nopre |              0.1   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.005 |            2282 |         2.87e+06 |   5.78e+04 |                 42.2 |       21.5 |       60   |                       0.921  |   0.743  |  92.2    |       4 |     0.193    |         0.00158  |
| y_label_FDA | prr_lo     |              0.01  |            2282 |         2.24e+04 | 616        |                 35.2 |       31.5 |       39   |                       0.409  |   0.102  |   0.489  |       3 |     0.00131  |         0.000715 |
| y_label_FDA | prr_lo     |              0.02  |            2282 |         6.05e+03 | 167        |                 60   |       60   |       60   |                       0.135  |   0.0613 |   0.209  |       2 |     0.000438 |         0.000991 |
| y_label_FDA | prr_lo     |              0.05  |            2282 |         1.74e+03 |  53        |                 16   |       16   |       16   |                       0.0858 |   0.0858 |   0.0858 |       1 |     0.000438 |         0.00345  |
| y_label_FDA | prr_lo     |              0.1   |            2282 |         1.23e+03 |  42        |                nan   |      nan   |      nan   |                       0.068  |   0.068  |   0.068  |       1 |     0        |         0        |
| y_label_FDA | prr_lo     |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.005 |            2282 |         2.87e+06 |   5.78e+04 |                 42.2 |       21.5 |       60   |                       0.902  |   0.726  |  92.3    |       4 |     0.193    |         0.00158  |
| y_label_FDA | ror_lo     |              0.01  |            2282 |         3.11e+04 | 985        |                 31.5 |       25   |       39   |                       0.447  |   0.103  |   0.606  |       4 |     0.00307  |         0.00193  |
| y_label_FDA | ror_lo     |              0.02  |            2282 |         4.27e+03 | 125        |                 60   |       60   |       60   |                       0.202  |   0.202  |   0.202  |       1 |     0.000438 |         0.00141  |
| y_label_FDA | ror_lo     |              0.05  |            2282 |         1.74e+03 |  61        |                 16   |       16   |       16   |                       0.0987 |   0.0987 |   0.0987 |       1 |     0.000438 |         0.00344  |
| y_label_FDA | ror_lo     |              0.1   |            2282 |         1.2e+03  |  41        |                nan   |      nan   |      nan   |                       0.0663 |   0.0663 |   0.0663 |       1 |     0        |         0        |
| y_label_FDA | ror_lo     |              0.2   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.3   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.5   |            2282 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan      | nan      |       0 |     0        |       nan        |

## Calibration

![calibration](calibration.png)

## Feature importance (gbm)

![importance](feature_importance.png)

| feature        |   share_of_gain |
|:---------------|----------------:|
| gnn_score      |          0.123  |
| drug_n_signals |          0.0818 |
| log_a          |          0.0794 |
| drug_share     |          0.0785 |
| drug_n_events  |          0.0676 |
| log_drug_n     |          0.0596 |
| event_share    |          0.0596 |
| drug_age       |          0.046  |
| share_serious  |          0.0382 |
| log_chi2       |          0.0372 |
| share_hp       |          0.036  |
| share_consumer |          0.0346 |
| log_event_n    |          0.0308 |
| max_log_prr_lo |          0.0291 |
| pair_age       |          0.0254 |

## AUPRC by test year

| level   | target      |   test_year | score      |    rows |   positives |   base_rate |    auprc |   precision_at_100 |
|:--------|:------------|------------:|:-----------|--------:|------------:|------------:|---------:|-------------------:|
| PT      | y_label_ANY |        2018 | gbm        | 5532112 |        5600 |    0.00101  | 0.00442  |               0.03 |
| PT      | y_label_ANY |        2018 | gbm_no_gnn | 5532112 |        5600 |    0.00101  | 0.00394  |               0    |
| PT      | y_label_ANY |        2018 | hazard     | 5532112 |        5600 |    0.00101  | 0.00402  |               0    |
| PT      | y_label_ANY |        2018 | lstm       | 5532112 |        5600 |    0.00101  | 0.00462  |               0    |
| PT      | y_label_ANY |        2018 | lstm_nopre | 5532112 |        5600 |    0.00101  | 0.00502  |               0    |
| PT      | y_label_ANY |        2018 | prr_lo     | 5532112 |        5600 |    0.00101  | 0.00161  |               0    |
| PT      | y_label_ANY |        2018 | ror_lo     | 5532112 |        5600 |    0.00101  | 0.00162  |               0    |
| PT      | y_label_ANY |        2019 | gbm        | 6386374 |        4059 |    0.000636 | 0.00354  |               0.03 |
| PT      | y_label_ANY |        2019 | gbm_no_gnn | 6386374 |        4059 |    0.000636 | 0.00237  |               0    |
| PT      | y_label_ANY |        2019 | hazard     | 6386374 |        4059 |    0.000636 | 0.00357  |               0    |
| PT      | y_label_ANY |        2019 | lstm       | 6386374 |        4059 |    0.000636 | 0.00325  |               0.03 |
| PT      | y_label_ANY |        2019 | lstm_nopre | 6386374 |        4059 |    0.000636 | 0.00304  |               0    |
| PT      | y_label_ANY |        2019 | prr_lo     | 6386374 |        4059 |    0.000636 | 0.000919 |               0    |
| PT      | y_label_ANY |        2019 | ror_lo     | 6386374 |        4059 |    0.000636 | 0.000925 |               0    |
| PT      | y_label_ANY |        2020 | gbm        | 7188750 |        3657 |    0.000509 | 0.00278  |               0.02 |
| PT      | y_label_ANY |        2020 | gbm_no_gnn | 7188750 |        3657 |    0.000509 | 0.00204  |               0    |
| PT      | y_label_ANY |        2020 | hazard     | 7188750 |        3657 |    0.000509 | 0.0028   |               0    |
| PT      | y_label_ANY |        2020 | lstm       | 7188750 |        3657 |    0.000509 | 0.00316  |               0    |
| PT      | y_label_ANY |        2020 | lstm_nopre | 7188750 |        3657 |    0.000509 | 0.00314  |               0    |
| PT      | y_label_ANY |        2020 | prr_lo     | 7188750 |        3657 |    0.000509 | 0.000774 |               0    |
| PT      | y_label_ANY |        2020 | ror_lo     | 7188750 |        3657 |    0.000509 | 0.000777 |               0    |
| PT      | y_label_ANY |        2021 | gbm        | 7906892 |        2801 |    0.000354 | 0.00227  |               0    |
| PT      | y_label_ANY |        2021 | gbm_no_gnn | 7906892 |        2801 |    0.000354 | 0.00173  |               0    |
| PT      | y_label_ANY |        2021 | hazard     | 7906892 |        2801 |    0.000354 | 0.00238  |               0    |
| PT      | y_label_ANY |        2021 | lstm       | 7906892 |        2801 |    0.000354 | 0.00308  |               0    |
| PT      | y_label_ANY |        2021 | lstm_nopre | 7906892 |        2801 |    0.000354 | 0.00311  |               0    |
| PT      | y_label_ANY |        2021 | prr_lo     | 7906892 |        2801 |    0.000354 | 0.000513 |               0    |
| PT      | y_label_ANY |        2021 | ror_lo     | 7906892 |        2801 |    0.000354 | 0.000515 |               0    |
| PT      | y_label_ANY |        2022 | gbm        | 8483720 |        1946 |    0.000229 | 0.00135  |               0    |
| PT      | y_label_ANY |        2022 | gbm_no_gnn | 8483720 |        1946 |    0.000229 | 0.000845 |               0    |
| PT      | y_label_ANY |        2022 | hazard     | 8483720 |        1946 |    0.000229 | 0.00123  |               0.03 |
| PT      | y_label_ANY |        2022 | lstm       | 8483720 |        1946 |    0.000229 | 0.00181  |               0    |
| PT      | y_label_ANY |        2022 | lstm_nopre | 8483720 |        1946 |    0.000229 | 0.00201  |               0    |
| PT      | y_label_ANY |        2022 | prr_lo     | 8483720 |        1946 |    0.000229 | 0.000359 |               0    |
| PT      | y_label_ANY |        2022 | ror_lo     | 8483720 |        1946 |    0.000229 | 0.000362 |               0    |
| PT      | y_label_FDA |        2018 | gbm        | 4179876 |        5239 |    0.00125  | 0.00789  |               0.33 |
| PT      | y_label_FDA |        2018 | gbm_no_gnn | 4179876 |        5239 |    0.00125  | 0.0048   |               0    |
| PT      | y_label_FDA |        2018 | hazard     | 4179876 |        5239 |    0.00125  | 0.0045   |               0    |
| PT      | y_label_FDA |        2018 | lstm       | 4179876 |        5239 |    0.00125  | 0.0055   |               0    |
| PT      | y_label_FDA |        2018 | lstm_nopre | 4179876 |        5239 |    0.00125  | 0.00586  |               0    |
| PT      | y_label_FDA |        2018 | prr_lo     | 4179876 |        5239 |    0.00125  | 0.00193  |               0    |
| PT      | y_label_FDA |        2018 | ror_lo     | 4179876 |        5239 |    0.00125  | 0.00195  |               0    |
| PT      | y_label_FDA |        2019 | gbm        | 4808166 |        3666 |    0.000762 | 0.00375  |               0    |
| PT      | y_label_FDA |        2019 | gbm_no_gnn | 4808166 |        3666 |    0.000762 | 0.00315  |               0    |
| PT      | y_label_FDA |        2019 | hazard     | 4808166 |        3666 |    0.000762 | 0.00351  |               0    |
| PT      | y_label_FDA |        2019 | lstm       | 4808166 |        3666 |    0.000762 | 0.00378  |               0    |
| PT      | y_label_FDA |        2019 | lstm_nopre | 4808166 |        3666 |    0.000762 | 0.00387  |               0    |
| PT      | y_label_FDA |        2019 | prr_lo     | 4808166 |        3666 |    0.000762 | 0.00105  |               0    |
| PT      | y_label_FDA |        2019 | ror_lo     | 4808166 |        3666 |    0.000762 | 0.00106  |               0    |
| PT      | y_label_FDA |        2020 | gbm        | 5396955 |        3280 |    0.000608 | 0.00269  |               0    |
| PT      | y_label_FDA |        2020 | gbm_no_gnn | 5396955 |        3280 |    0.000608 | 0.00235  |               0    |
| PT      | y_label_FDA |        2020 | hazard     | 5396955 |        3280 |    0.000608 | 0.00314  |               0    |
| PT      | y_label_FDA |        2020 | lstm       | 5396955 |        3280 |    0.000608 | 0.00392  |               0    |
| PT      | y_label_FDA |        2020 | lstm_nopre | 5396955 |        3280 |    0.000608 | 0.00385  |               0    |
| PT      | y_label_FDA |        2020 | prr_lo     | 5396955 |        3280 |    0.000608 | 0.000912 |               0    |
| PT      | y_label_FDA |        2020 | ror_lo     | 5396955 |        3280 |    0.000608 | 0.000917 |               0    |
| PT      | y_label_FDA |        2021 | gbm        | 5928243 |        2706 |    0.000456 | 0.00287  |               0    |
| PT      | y_label_FDA |        2021 | gbm_no_gnn | 5928243 |        2706 |    0.000456 | 0.00219  |               0    |
| PT      | y_label_FDA |        2021 | hazard     | 5928243 |        2706 |    0.000456 | 0.00278  |               0    |
| PT      | y_label_FDA |        2021 | lstm       | 5928243 |        2706 |    0.000456 | 0.00395  |               0.01 |
| PT      | y_label_FDA |        2021 | lstm_nopre | 5928243 |        2706 |    0.000456 | 0.00368  |               0    |
| PT      | y_label_FDA |        2021 | prr_lo     | 5928243 |        2706 |    0.000456 | 0.000642 |               0    |
| PT      | y_label_FDA |        2021 | ror_lo     | 5928243 |        2706 |    0.000456 | 0.000644 |               0    |
| PT      | y_label_FDA |        2022 | gbm        | 6337210 |        1786 |    0.000282 | 0.00147  |               0    |
| PT      | y_label_FDA |        2022 | gbm_no_gnn | 6337210 |        1786 |    0.000282 | 0.00108  |               0    |
| PT      | y_label_FDA |        2022 | hazard     | 6337210 |        1786 |    0.000282 | 0.00139  |               0    |
| PT      | y_label_FDA |        2022 | lstm       | 6337210 |        1786 |    0.000282 | 0.00267  |               0    |
| PT      | y_label_FDA |        2022 | lstm_nopre | 6337210 |        1786 |    0.000282 | 0.0028   |               0.07 |
| PT      | y_label_FDA |        2022 | prr_lo     | 6337210 |        1786 |    0.000282 | 0.000409 |               0    |
| PT      | y_label_FDA |        2022 | ror_lo     | 6337210 |        1786 |    0.000282 | 0.000413 |               0    |
| PT      | y_label_EMA |        2018 | gbm        | 2896413 |         466 |    0.000161 | 0.000415 |               0    |
| PT      | y_label_EMA |        2018 | gbm_no_gnn | 2896413 |         466 |    0.000161 | 0.000596 |               0    |
| PT      | y_label_EMA |        2018 | hazard     | 2896413 |         466 |    0.000161 | 0.000589 |               0    |
| PT      | y_label_EMA |        2018 | lstm       | 2896413 |         466 |    0.000161 | 0.000241 |               0    |
| PT      | y_label_EMA |        2018 | lstm_nopre | 2896413 |         466 |    0.000161 | 0.00024  |               0    |
| PT      | y_label_EMA |        2018 | prr_lo     | 2896413 |         466 |    0.000161 | 0.000379 |               0    |
| PT      | y_label_EMA |        2018 | ror_lo     | 2896413 |         466 |    0.000161 | 0.000383 |               0    |
| PT      | y_label_EMA |        2019 | gbm        | 3339559 |         477 |    0.000143 | 0.000518 |               0    |
| PT      | y_label_EMA |        2019 | gbm_no_gnn | 3339559 |         477 |    0.000143 | 0.000373 |               0    |
| PT      | y_label_EMA |        2019 | hazard     | 3339559 |         477 |    0.000143 | 0.000679 |               0    |
| PT      | y_label_EMA |        2019 | lstm       | 3339559 |         477 |    0.000143 | 0.000478 |               0    |
| PT      | y_label_EMA |        2019 | lstm_nopre | 3339559 |         477 |    0.000143 | 0.000194 |               0    |
| PT      | y_label_EMA |        2019 | prr_lo     | 3339559 |         477 |    0.000143 | 0.000311 |               0    |
| PT      | y_label_EMA |        2019 | ror_lo     | 3339559 |         477 |    0.000143 | 0.000315 |               0    |
| PT      | y_label_EMA |        2020 | gbm        | 3752194 |         492 |    0.000131 | 0.000339 |               0    |
| PT      | y_label_EMA |        2020 | gbm_no_gnn | 3752194 |         492 |    0.000131 | 0.000403 |               0    |
| PT      | y_label_EMA |        2020 | hazard     | 3752194 |         492 |    0.000131 | 0.00039  |               0    |
| PT      | y_label_EMA |        2020 | lstm       | 3752194 |         492 |    0.000131 | 0.000202 |               0    |
| PT      | y_label_EMA |        2020 | lstm_nopre | 3752194 |         492 |    0.000131 | 0.000151 |               0    |
| PT      | y_label_EMA |        2020 | prr_lo     | 3752194 |         492 |    0.000131 | 0.000223 |               0    |
| PT      | y_label_EMA |        2020 | ror_lo     | 3752194 |         492 |    0.000131 | 0.000224 |               0    |
| PT      | y_label_EMA |        2021 | gbm        | 4111822 |         182 |    4.43e-05 | 0.000174 |               0    |
| PT      | y_label_EMA |        2021 | gbm_no_gnn | 4111822 |         182 |    4.43e-05 | 0.000176 |               0    |
| PT      | y_label_EMA |        2021 | hazard     | 4111822 |         182 |    4.43e-05 | 0.000283 |               0    |
| PT      | y_label_EMA |        2021 | lstm       | 4111822 |         182 |    4.43e-05 | 5.53e-05 |               0    |
| PT      | y_label_EMA |        2021 | lstm_nopre | 4111822 |         182 |    4.43e-05 | 9.7e-05  |               0    |
| PT      | y_label_EMA |        2021 | prr_lo     | 4111822 |         182 |    4.43e-05 | 0.000117 |               0    |
| PT      | y_label_EMA |        2021 | ror_lo     | 4111822 |         182 |    4.43e-05 | 0.000117 |               0    |
| PT      | y_label_EMA |        2022 | gbm        | 4411630 |         196 |    4.44e-05 | 0.000317 |               0    |
| PT      | y_label_EMA |        2022 | gbm_no_gnn | 4411630 |         196 |    4.44e-05 | 0.000297 |               0    |
| PT      | y_label_EMA |        2022 | hazard     | 4411630 |         196 |    4.44e-05 | 0.00122  |               0    |
| PT      | y_label_EMA |        2022 | lstm       | 4411630 |         196 |    4.44e-05 | 9.9e-05  |               0    |
| PT      | y_label_EMA |        2022 | lstm_nopre | 4411630 |         196 |    4.44e-05 | 0.000141 |               0    |
| PT      | y_label_EMA |        2022 | prr_lo     | 4411630 |         196 |    4.44e-05 | 0.000161 |               0    |
| PT      | y_label_EMA |        2022 | ror_lo     | 4411630 |         196 |    4.44e-05 | 0.000161 |               0    |

![example_neratinib_1.png](example_neratinib_1.png)

![example_secnidazole_2.png](example_secnidazole_2.png)

![example_icosapent_3.png](example_icosapent_3.png)
