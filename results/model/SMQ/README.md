# Learned models vs. PRR/ROR

Training sample: y_label_ANY: 32,654 positive rows, y_label_FDA: 28,987 positive rows, y_label_EMA: 4,341 positive rows

Rows: pairs with >= 3 cases at the row's month. PRR/ROR here are scored on exactly the models' rows, calib years and test years, so these baseline numbers differ from results/milestone/ (all rows, cutoffs picked on all train years).

Lead = sustained lead (see evaluate_baselines.sustained_lead). Catch rate = warning on in the 12 months before the label change. Lead and false alarms are medians over test years (min/max = spread); catch rate and test precision are pooled.

## Ranking quality on test years (mean over 2018-2022)

| target      | score      |   auprc |   precision_at_100 |   base_rate |
|:------------|:-----------|--------:|-------------------:|------------:|
| y_label_ANY | gbm        | 0.0114  |              0.05  |     0.00425 |
| y_label_ANY | gbm_no_gnn | 0.0103  |              0.01  |     0.00425 |
| y_label_ANY | hazard     | 0.0119  |              0.046 |     0.00425 |
| y_label_ANY | lstm       | 0.0133  |              0.04  |     0.00425 |
| y_label_ANY | lstm_nopre | 0.0133  |              0.026 |     0.00425 |
| y_label_ANY | prr_lo     | 0.00817 |              0     |     0.00425 |
| y_label_ANY | ror_lo     | 0.00839 |              0.002 |     0.00425 |
| y_label_EMA | gbm        | 0.00682 |              0.052 |     0.00197 |
| y_label_EMA | gbm_no_gnn | 0.00557 |              0.04  |     0.00197 |
| y_label_EMA | hazard     | 0.0052  |              0.02  |     0.00197 |
| y_label_EMA | lstm       | 0.00369 |              0.01  |     0.00197 |
| y_label_EMA | lstm_nopre | 0.0037  |              0     |     0.00197 |
| y_label_EMA | prr_lo     | 0.00359 |              0     |     0.00197 |
| y_label_EMA | ror_lo     | 0.00368 |              0     |     0.00197 |
| y_label_FDA | gbm        | 0.0128  |              0.01  |     0.00466 |
| y_label_FDA | gbm_no_gnn | 0.0118  |              0.006 |     0.00466 |
| y_label_FDA | hazard     | 0.0136  |              0.04  |     0.00466 |
| y_label_FDA | lstm       | 0.0146  |              0.034 |     0.00466 |
| y_label_FDA | lstm_nopre | 0.0149  |              0.048 |     0.00466 |
| y_label_FDA | prr_lo     | 0.00959 |              0.002 |     0.00466 |
| y_label_FDA | ror_lo     | 0.00984 |              0.002 |     0.00466 |

## Lead time at 5% target precision (cutoff picked on calib year)

`target_precision` is what the cutoff was chosen for on calib rows; `test_precision` is what it actually achieved on test rows. Read the second one.

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |    fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|----------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |               0.05 |            1823 |         1.19e+05 |   1.18e+04 |                 11.5 |        9   |       12   |                        0.918 |   0.568   |    13.1  |       5 |       0.167  |          0.0178  |
| y_label_ANY | gbm_no_gnn |               0.05 |            1823 |         1.17e+05 |   1.1e+04  |                 10   |        7   |       15.5 |                        3.35  |   0.25    |     9.09 |       4 |       0.142  |          0.0159  |
| y_label_ANY | hazard     |               0.05 |            1823 |         1.06e+05 |   7.79e+03 |                 20.5 |        9   |       43.5 |                        1.54  |   0.3     |     6.65 |       5 |       0.139  |          0.0193  |
| y_label_ANY | lstm       |               0.05 |            1823 |         1.4e+05  |   3.09e+03 |                 31.2 |       18   |       44.5 |                        0.303 |   0.00145 |     3.11 |       5 |       0.156  |          0.0205  |
| y_label_ANY | lstm_nopre |               0.05 |            1823 |         1.26e+05 |   2.58e+03 |                 35.8 |       33   |       37   |                        0.291 |   0       |     2.77 |       5 |       0.14   |          0.0208  |
| y_label_ANY | prr_lo     |               0.05 |            1823 |         3.96e+04 | 937        |                 40.5 |       40   |       41   |                        0.68  |   0.0824  |     1.28 |       2 |       0.0494 |          0.0184  |
| y_label_ANY | ror_lo     |               0.05 |            1823 |         3.86e+04 | 938        |                 26   |        8   |       44   |                        0.683 |   0.0382  |     1.33 |       2 |       0.0499 |          0.0192  |
| y_label_EMA | gbm        |               0.05 |             337 |         5.04e+04 |   4.88e+03 |                 16.5 |        5   |       26   |                        5.02  |   2.64    |     6.09 |       5 |       0.122  |          0.00859 |
| y_label_EMA | gbm_no_gnn |               0.05 |             337 |         3.95e+04 |   4.62e+03 |                 11   |        4   |       32   |                        5.49  |   0.645   |     6.03 |       5 |       0.0979 |          0.00769 |
| y_label_EMA | hazard     |               0.05 |             337 |         2.38e+04 |   2.29e+03 |                 14   |        8   |       27   |                        1.54  |   0.751   |     3.79 |       5 |       0.0415 |          0.00408 |
| y_label_EMA | lstm       |               0.05 |             337 |         0        |   0        |                nan   |      nan   |      nan   |                      nan     | nan       |   nan    |       0 |       0      |        nan       |
| y_label_EMA | lstm_nopre |               0.05 |             337 |         0        |   0        |                nan   |      nan   |      nan   |                      nan     | nan       |   nan    |       0 |       0      |        nan       |
| y_label_EMA | prr_lo     |               0.05 |             337 |         0        |   0        |                nan   |      nan   |      nan   |                      nan     | nan       |   nan    |       0 |       0      |        nan       |
| y_label_EMA | ror_lo     |               0.05 |             337 |         0        |   0        |                nan   |      nan   |      nan   |                      nan     | nan       |   nan    |       0 |       0      |        nan       |
| y_label_FDA | gbm        |               0.05 |            1539 |         1.55e+05 |   8.73e+03 |                  9   |        3   |       25   |                        1.43  |   0.599   |    10.9  |       5 |       0.205  |          0.0173  |
| y_label_FDA | gbm_no_gnn |               0.05 |            1539 |         1.74e+05 |   1.03e+04 |                 11   |        3   |       25   |                        1.55  |   0.15    |    10.6  |       5 |       0.233  |          0.0172  |
| y_label_FDA | hazard     |               0.05 |            1539 |         1.31e+05 |   7.42e+03 |                 20.5 |       10   |       39   |                        1.6   |   0.586   |     9.6  |       4 |       0.186  |          0.0192  |
| y_label_FDA | lstm       |               0.05 |            1539 |         1.54e+05 |   3.19e+03 |                 33.5 |       25   |       39   |                        0.275 |   0.00362 |     4.42 |       5 |       0.186  |          0.0193  |
| y_label_FDA | lstm_nopre |               0.05 |            1539 |         1.53e+05 |   2.86e+03 |                 32.8 |       21   |       40   |                        0.446 |   0.00181 |     3.88 |       5 |       0.19   |          0.0194  |
| y_label_FDA | prr_lo     |               0.05 |            1539 |         5.54e+04 |   1.17e+03 |                 54.2 |       48.5 |       60   |                        0.265 |   0.00906 |     1.85 |       3 |       0.0786 |          0.0186  |
| y_label_FDA | ror_lo     |               0.05 |            1539 |         6.05e+04 |   1.29e+03 |                 54   |       48   |       60   |                        0.276 |   0.0145  |     2.06 |       3 |       0.0851 |          0.0189  |

## Lead time vs. precision and false alarms

![lead vs precision](lead_vs_precision.png)

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |    fa_min |    fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|----------:|----------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |              0.005 |            1823 |         3.4e+06  |   2.45e+04 |                60    |       60   |       60   |                      7.01    |   4.82    |  10.9     |       5 |     0.858    |          0.00479 |
| y_label_ANY | gbm        |              0.01  |            1823 |         2.03e+06 |   2.78e+04 |                60    |       60   |       60   |                      8.04    |   7.01    |   9.34    |       5 |     0.743    |          0.00676 |
| y_label_ANY | gbm        |              0.02  |            1823 |         9.86e+05 |   2.31e+04 |                39.5  |       16   |       43   |                      5.73    |   2.74    |  12.8     |       5 |     0.547    |          0.00971 |
| y_label_ANY | gbm        |              0.05  |            1823 |         1.19e+05 |   1.18e+04 |                11.5  |        9   |       12   |                      0.918   |   0.568   |  13.1     |       5 |     0.167    |          0.0178  |
| y_label_ANY | gbm        |              0.1   |            1823 |         1.62e+04 |   2.92e+03 |                 9    |        6   |       13   |                      0.205   |   0.0542  |   3.6     |       5 |     0.04     |          0.0218  |
| y_label_ANY | gbm        |              0.2   |            1823 |       887        | 241        |                 5    |        5   |        5   |                      0.0779  |   0.0508  |   0.219   |       3 |     0.00274  |          0.0169  |
| y_label_ANY | gbm        |              0.3   |            1823 |       501        | 144        |                 5    |        5   |        5   |                      0.0662  |   0.0377  |   0.102   |       3 |     0.00274  |          0.02    |
| y_label_ANY | gbm        |              0.5   |            1823 |        39        |  17        |                 4    |        4   |        4   |                      0.0222  |   0.0222  |   0.0222  |       1 |     0.00165  |          0.154   |
| y_label_ANY | gbm_no_gnn |              0.005 |            1823 |         3.38e+06 |   2.24e+04 |                60    |       60   |       60   |                      5.75    |   4.82    |   9.69    |       5 |     0.855    |          0.00479 |
| y_label_ANY | gbm_no_gnn |              0.01  |            1823 |         2.06e+06 |   2.43e+04 |                60    |       32   |       60   |                      7.2     |   5.29    |   8.35    |       5 |     0.738    |          0.00665 |
| y_label_ANY | gbm_no_gnn |              0.02  |            1823 |         8.95e+05 |   2.29e+04 |                26    |        8.5 |       40   |                      5.45    |   2.29    |  14.3     |       5 |     0.49     |          0.00975 |
| y_label_ANY | gbm_no_gnn |              0.05  |            1823 |         1.17e+05 |   1.1e+04  |                10    |        7   |       15.5 |                      3.35    |   0.25    |   9.09    |       4 |     0.142    |          0.0159  |
| y_label_ANY | gbm_no_gnn |              0.1   |            1823 |         1.54e+04 |   2.68e+03 |                 5.5  |        5   |        8   |                      0.817   |   0.0261  |   2.22    |       4 |     0.034    |          0.0161  |
| y_label_ANY | gbm_no_gnn |              0.2   |            1823 |         2.67e+03 | 632        |                 6    |        3   |       11   |                      0.225   |   0.016   |   0.437   |       4 |     0.00713  |          0.0161  |
| y_label_ANY | gbm_no_gnn |              0.3   |            1823 |       559        | 146        |                11    |       11   |       11   |                      0.0853  |   0.0116  |   0.111   |       3 |     0.00165  |          0.0107  |
| y_label_ANY | gbm_no_gnn |              0.5   |            1823 |       324        |  66        |               nan    |      nan   |      nan   |                      0.0946  |   0.0946  |   0.0946  |       1 |     0        |          0.00309 |
| y_label_ANY | hazard     |              0.005 |            1823 |         3.32e+06 |   1.95e+04 |                60    |       60   |       60   |                      5.49    |   4.82    |   7.01    |       5 |     0.845    |          0.00484 |
| y_label_ANY | hazard     |              0.01  |            1823 |         1.96e+06 |   1.99e+04 |                60    |       54   |       60   |                      6.93    |   2.92    |   8.18    |       5 |     0.726    |          0.00692 |
| y_label_ANY | hazard     |              0.02  |            1823 |         7.1e+05  |   1.45e+04 |                46    |       19   |       50   |                      3.95    |   1.08    |   7.76    |       5 |     0.459    |          0.0116  |
| y_label_ANY | hazard     |              0.05  |            1823 |         1.06e+05 |   7.79e+03 |                20.5  |        9   |       43.5 |                      1.54    |   0.3     |   6.65    |       5 |     0.139    |          0.0193  |
| y_label_ANY | hazard     |              0.1   |            1823 |         1.08e+04 |   1.76e+03 |                 8.75 |        6   |       12.5 |                      0.335   |   0.0508  |   1.42    |       5 |     0.0241   |          0.0225  |
| y_label_ANY | hazard     |              0.2   |            1823 |         1.17e+03 | 148        |                 7    |        4   |       10   |                      0.0539  |   0.0353  |   0.114   |       3 |     0.00494  |          0.0437  |
| y_label_ANY | hazard     |              0.3   |            1823 |       771        | 107        |                 6.5  |        3   |       10   |                      0.0262  |   0.0235  |   0.0963  |       3 |     0.00384  |          0.0493  |
| y_label_ANY | hazard     |              0.5   |            1823 |       110        |  22        |                11    |       11   |       11   |                      0.0139  |   0.0131  |   0.0147  |       2 |     0.0011   |          0.127   |
| y_label_ANY | lstm       |              0.005 |            1823 |         3.4e+06  |   1.76e+04 |                60    |       60   |       60   |                      4.82    |   4.04    |   7.01    |       5 |     0.85     |          0.00474 |
| y_label_ANY | lstm       |              0.01  |            1823 |         2.16e+06 |   1.59e+04 |                60    |       60   |       60   |                      5.13    |   1.76    |   7.01    |       5 |     0.754    |          0.00659 |
| y_label_ANY | lstm       |              0.02  |            1823 |         8.9e+05  |   1.14e+04 |                55    |       49   |       60   |                      1.77    |   0.164   |   9.59    |       5 |     0.497    |          0.0104  |
| y_label_ANY | lstm       |              0.05  |            1823 |         1.4e+05  |   3.09e+03 |                31.2  |       18   |       44.5 |                      0.303   |   0.00145 |   3.11    |       5 |     0.156    |          0.0205  |
| y_label_ANY | lstm       |              0.1   |            1823 |         1.89e+04 | 577        |                25.5  |       22   |       39.5 |                      0.0747  |   0.0029  |   0.499   |       5 |     0.0384   |          0.0363  |
| y_label_ANY | lstm       |              0.2   |            1823 |         2.16e+03 |  77        |                17    |        8   |       38   |                      0.0366  |   0.00437 |   0.0637  |       3 |     0.00549  |          0.0425  |
| y_label_ANY | lstm       |              0.3   |            1823 |       719        |  28        |                26.5  |       16   |       37   |                      0.0205  |   0.00146 |   0.0395  |       2 |     0.00165  |          0.0376  |
| y_label_ANY | lstm       |              0.5   |            1823 |       287        |  13        |                15    |       15   |       15   |                      0.019   |   0.019   |   0.019   |       1 |     0.000549 |          0.0662  |
| y_label_ANY | lstm_nopre |              0.005 |            1823 |         3.42e+06 |   1.74e+04 |                60    |       60   |       60   |                      4.82    |   3.98    |   7.01    |       5 |     0.851    |          0.00473 |
| y_label_ANY | lstm_nopre |              0.01  |            1823 |         2.17e+06 |   1.63e+04 |                60    |       60   |       60   |                      5.54    |   1.72    |   7.13    |       5 |     0.741    |          0.00654 |
| y_label_ANY | lstm_nopre |              0.02  |            1823 |         9.01e+05 |   1.15e+04 |                56    |       51   |       60   |                      1.77    |   0.218   |   9.39    |       5 |     0.496    |          0.0101  |
| y_label_ANY | lstm_nopre |              0.05  |            1823 |         1.26e+05 |   2.58e+03 |                35.8  |       33   |       37   |                      0.291   |   0       |   2.77    |       5 |     0.14     |          0.0208  |
| y_label_ANY | lstm_nopre |              0.1   |            1823 |         1.75e+04 | 539        |                24.5  |       14.5 |       37.5 |                      0.0615  |   0       |   0.575   |       5 |     0.0406   |          0.0396  |
| y_label_ANY | lstm_nopre |              0.2   |            1823 |         5.88e+03 | 202        |                24.8  |       16.5 |       36.5 |                      0.0162  |   0.00728 |   0.246   |       4 |     0.0187   |          0.0439  |
| y_label_ANY | lstm_nopre |              0.3   |            1823 |       292        |   6        |                19.5  |       19.5 |       19.5 |                      0.00878 |   0.00878 |   0.00878 |       1 |     0.0011   |          0.0377  |
| y_label_ANY | lstm_nopre |              0.5   |            1823 |       253        |   6        |                16.5  |       16.5 |       16.5 |                      0.00878 |   0.00878 |   0.00878 |       1 |     0.0011   |          0.0356  |
| y_label_ANY | prr_lo     |              0.005 |            1823 |         3.18e+06 |   1.86e+04 |                60    |       60   |       60   |                      5.08    |   4.82    |   7.01    |       5 |     0.806    |          0.00486 |
| y_label_ANY | prr_lo     |              0.01  |            1823 |         1.83e+06 |   1.66e+04 |                60    |       60   |       60   |                      6.11    |   1.34    |   7.85    |       5 |     0.631    |          0.00653 |
| y_label_ANY | prr_lo     |              0.02  |            1823 |         5.68e+05 |   7.71e+03 |                59    |       57   |       60   |                      0.981   |   0.0337  |   9.35    |       4 |     0.316    |          0.00952 |
| y_label_ANY | prr_lo     |              0.05  |            1823 |         3.96e+04 | 937        |                40.5  |       40   |       41   |                      0.68    |   0.0824  |   1.28    |       2 |     0.0494   |          0.0184  |
| y_label_ANY | prr_lo     |              0.1   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | prr_lo     |              0.2   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | prr_lo     |              0.3   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | prr_lo     |              0.5   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | ror_lo     |              0.005 |            1823 |         3.18e+06 |   1.86e+04 |                60    |       60   |       60   |                      5.09    |   4.8     |   7.01    |       5 |     0.806    |          0.00486 |
| y_label_ANY | ror_lo     |              0.01  |            1823 |         1.84e+06 |   1.69e+04 |                60    |       60   |       60   |                      6.11    |   1.36    |   7.91    |       5 |     0.633    |          0.00651 |
| y_label_ANY | ror_lo     |              0.02  |            1823 |         5.78e+05 |   7.86e+03 |                60    |       57   |       60   |                      1.07    |   0.101   |   9.32    |       4 |     0.324    |          0.00951 |
| y_label_ANY | ror_lo     |              0.05  |            1823 |         3.86e+04 | 938        |                26    |        8   |       44   |                      0.683   |   0.0382  |   1.33    |       2 |     0.0499   |          0.0192  |
| y_label_ANY | ror_lo     |              0.1   |            1823 |         1.26e+03 |  45        |                39    |       39   |       39   |                      0.0637  |   0.0637  |   0.0637  |       1 |     0.00329  |          0.0422  |
| y_label_ANY | ror_lo     |              0.2   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | ror_lo     |              0.3   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_ANY | ror_lo     |              0.5   |            1823 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | gbm        |              0.005 |             337 |         8.5e+05  |   2.37e+04 |                45    |       19   |       60   |                     22.6     |  11.2     |  28       |       5 |     0.748    |          0.00289 |
| y_label_EMA | gbm        |              0.01  |             337 |         3.61e+05 |   1.97e+04 |                30    |       11   |       47   |                     16.7     |   7.81    |  27.7     |       5 |     0.466    |          0.00419 |
| y_label_EMA | gbm        |              0.02  |             337 |         1.65e+05 |   1.27e+04 |                22    |        7   |       27   |                     12.6     |   5.18    |  17.9     |       5 |     0.309    |          0.0056  |
| y_label_EMA | gbm        |              0.05  |             337 |         5.04e+04 |   4.88e+03 |                16.5  |        5   |       26   |                      5.02    |   2.64    |   6.09    |       5 |     0.122    |          0.00859 |
| y_label_EMA | gbm        |              0.1   |             337 |         9.07e+03 |   1.11e+03 |                20    |        3   |       23   |                      1.55    |   0.341   |   1.65    |       4 |     0.0297   |          0.0115  |
| y_label_EMA | gbm        |              0.2   |             337 |         1.41e+03 | 236        |                10.2  |        3   |       17.5 |                      0.286   |   0.0773  |   0.704   |       3 |     0.0089   |          0.0255  |
| y_label_EMA | gbm        |              0.3   |             337 |       936        | 157        |                10.2  |        3   |       17.5 |                      0.143   |   0.0545  |   0.505   |       3 |     0.0089   |          0.0342  |
| y_label_EMA | gbm        |              0.5   |             337 |       529        |  86        |                 9.5  |        3   |       16   |                      0.194   |   0.0455  |   0.343   |       2 |     0.0089   |          0.0416  |
| y_label_EMA | gbm_no_gnn |              0.005 |             337 |         8.43e+05 |   2.97e+04 |                45    |       15   |       60   |                     31       |  10.9     |  40.9     |       5 |     0.777    |          0.00298 |
| y_label_EMA | gbm_no_gnn |              0.01  |             337 |         3.55e+05 |   2.52e+04 |                29.5  |        8   |       55.5 |                     24.1     |   6.85    |  31.8     |       5 |     0.507    |          0.00425 |
| y_label_EMA | gbm_no_gnn |              0.02  |             337 |         1.4e+05  |   1.36e+04 |                 8    |        6   |       24   |                     14.4     |   5.13    |  15.3     |       5 |     0.267    |          0.00575 |
| y_label_EMA | gbm_no_gnn |              0.05  |             337 |         3.95e+04 |   4.62e+03 |                11    |        4   |       32   |                      5.49    |   0.645   |   6.03    |       5 |     0.0979   |          0.00769 |
| y_label_EMA | gbm_no_gnn |              0.1   |             337 |         1.03e+04 |   1.72e+03 |                28    |        9.5 |       35   |                      1.88    |   0.191   |   3.07    |       5 |     0.0326   |          0.0142  |
| y_label_EMA | gbm_no_gnn |              0.2   |             337 |         1.89e+03 | 386        |                 3    |        2   |        7   |                      0.35    |   0.0818  |   0.806   |       5 |     0.0089   |          0.0212  |
| y_label_EMA | gbm_no_gnn |              0.3   |             337 |       624        | 111        |               nan    |      nan   |      nan   |                      0.248   |   0.126   |   0.37    |       2 |     0        |          0.0128  |
| y_label_EMA | gbm_no_gnn |              0.5   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | hazard     |              0.005 |             337 |         7.24e+05 |   1.37e+04 |                60    |        8.5 |       60   |                     12       |   6.18    |  24.2     |       5 |     0.653    |          0.00311 |
| y_label_EMA | hazard     |              0.01  |             337 |         3.29e+05 |   1.24e+04 |                48.5  |        6   |       60   |                     10.6     |   6.14    |  17.9     |       5 |     0.451    |          0.00448 |
| y_label_EMA | hazard     |              0.02  |             337 |         1.55e+05 |   8.94e+03 |                18    |        4   |       37   |                      8.73    |   5.12    |  11.2     |       5 |     0.231    |          0.00476 |
| y_label_EMA | hazard     |              0.05  |             337 |         2.38e+04 |   2.29e+03 |                14    |        8   |       27   |                      1.54    |   0.751   |   3.79    |       5 |     0.0415   |          0.00408 |
| y_label_EMA | hazard     |              0.1   |             337 |         6.78e+03 | 676        |                22    |       18.5 |       26   |                      0.693   |   0.414   |   1.29    |       4 |     0.0208   |          0.00825 |
| y_label_EMA | hazard     |              0.2   |             337 |         1.1e+03  | 176        |                16.5  |       11   |       22   |                      0.241   |   0.00901 |   0.556   |       3 |     0.0119   |          0.0254  |
| y_label_EMA | hazard     |              0.3   |             337 |       365        |  56        |                21    |       21   |       21   |                      0.127   |   0       |   0.255   |       2 |     0.0089   |          0.0411  |
| y_label_EMA | hazard     |              0.5   |             337 |       219        |  34        |                19.5  |       19.5 |       19.5 |                      0.157   |   0.157   |   0.157   |       1 |     0.00593  |          0.0594  |
| y_label_EMA | lstm       |              0.005 |             337 |         2.62e+05 |   4.15e+03 |                14.5  |        3.5 |       60   |                      2.82    |   0.595   |   9.14    |       5 |     0.329    |          0.00451 |
| y_label_EMA | lstm       |              0.01  |             337 |         3.08e+04 | 792        |                10    |        3.5 |       58   |                      0.301   |   0.244   |   2.78    |       4 |     0.0475   |          0.00484 |
| y_label_EMA | lstm       |              0.02  |             337 |         3.14e+03 |  70        |                 3.5  |        3.5 |        3.5 |                      0.154   |   0.0586  |   0.25    |       2 |     0.00593  |          0.00159 |
| y_label_EMA | lstm       |              0.05  |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm       |              0.1   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm       |              0.2   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm       |              0.3   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm       |              0.5   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |              0.005 |             337 |         3.52e+05 |   5.21e+03 |                60    |       39   |       60   |                      5       |   0.909   |  10.2     |       5 |     0.389    |          0.00403 |
| y_label_EMA | lstm_nopre |              0.01  |             337 |         8.84e+04 |   1.53e+03 |                44    |       18   |       53   |                      0.536   |   0.189   |   3.98    |       5 |     0.157    |          0.00588 |
| y_label_EMA | lstm_nopre |              0.02  |             337 |         1.47e+04 | 279        |                31.8  |       21.5 |       42   |                      0.638   |   0.355   |   0.921   |       2 |     0.0386   |          0.00705 |
| y_label_EMA | lstm_nopre |              0.05  |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |              0.1   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |              0.2   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |              0.3   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |              0.5   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |              0.005 |             337 |         5.95e+05 |   7.07e+03 |                58.5  |       50   |       60   |                      6.42    |   3.32    |   9       |       5 |     0.487    |          0.00297 |
| y_label_EMA | prr_lo     |              0.01  |             337 |         7.33e+04 |   1.2e+03  |                46.5  |       18   |       60   |                      1.2     |   0.55    |   2.54    |       4 |     0.16     |          0.00599 |
| y_label_EMA | prr_lo     |              0.02  |             337 |         2.01e+03 |  37        |               nan    |      nan   |      nan   |                      0.168   |   0.168   |   0.168   |       1 |     0        |          0       |
| y_label_EMA | prr_lo     |              0.05  |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |              0.1   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |              0.2   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |              0.3   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |              0.5   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |              0.005 |             337 |         5.95e+05 |   7.08e+03 |                58.5  |       50.5 |       60   |                      6.47    |   3.3     |   9.03    |       5 |     0.493    |          0.00299 |
| y_label_EMA | ror_lo     |              0.01  |             337 |         7.34e+04 |   1.22e+03 |                57    |       43   |       60   |                      1.24    |   0.577   |   2.5     |       4 |     0.166    |          0.00637 |
| y_label_EMA | ror_lo     |              0.02  |             337 |         1.35e+04 | 214        |                47    |       47   |       47   |                      0.493   |   0.25    |   0.736   |       2 |     0.0148   |          0.00408 |
| y_label_EMA | ror_lo     |              0.05  |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |              0.1   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |              0.2   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |              0.3   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |              0.5   |             337 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | gbm        |              0.005 |            1539 |         2.55e+06 |   1.94e+04 |                60    |       60   |       60   |                      6.8     |   4.67    |  10.5     |       5 |     0.848    |          0.0054  |
| y_label_FDA | gbm        |              0.01  |            1539 |         1.66e+06 |   1.96e+04 |                60    |       26   |       60   |                      6.9     |   6.17    |   7.82    |       5 |     0.739    |          0.00704 |
| y_label_FDA | gbm        |              0.02  |            1539 |         9.1e+05  |   1.64e+04 |                31.5  |        8.5 |       50   |                      6.53    |   2.49    |   8.9     |       5 |     0.557    |          0.00956 |
| y_label_FDA | gbm        |              0.05  |            1539 |         1.55e+05 |   8.73e+03 |                 9    |        3   |       25   |                      1.43    |   0.599   |  10.9     |       5 |     0.205    |          0.0173  |
| y_label_FDA | gbm        |              0.1   |            1539 |         9.91e+03 |   1.95e+03 |                12    |        7   |       13.5 |                      0.058   |   0.0271  |   3.15    |       5 |     0.0338   |          0.0225  |
| y_label_FDA | gbm        |              0.2   |            1539 |       325        |  75        |                11    |        7   |       12   |                      0.032   |   0.0127  |   0.0597  |       4 |     0.00195  |          0.00923 |
| y_label_FDA | gbm        |              0.3   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | gbm        |              0.5   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | gbm_no_gnn |              0.005 |            1539 |         2.52e+06 |   1.94e+04 |                60    |       60   |       60   |                      6.8     |   4.67    |  10.1     |       5 |     0.844    |          0.00542 |
| y_label_FDA | gbm_no_gnn |              0.01  |            1539 |         1.65e+06 |   2.06e+04 |                60    |       17   |       60   |                      7.65    |   6.1     |   8.36    |       5 |     0.728    |          0.00697 |
| y_label_FDA | gbm_no_gnn |              0.02  |            1539 |         9e+05    |   1.79e+04 |                37    |        6.5 |       42   |                      5.51    |   2.82    |   9.57    |       5 |     0.558    |          0.00947 |
| y_label_FDA | gbm_no_gnn |              0.05  |            1539 |         1.74e+05 |   1.03e+04 |                11    |        3   |       25   |                      1.55    |   0.15    |  10.6     |       5 |     0.233    |          0.0172  |
| y_label_FDA | gbm_no_gnn |              0.1   |            1539 |         6.31e+03 |   1.28e+03 |                 6    |        2   |       11   |                      0.131   |   0.00904 |   2.01    |       4 |     0.0279   |          0.0231  |
| y_label_FDA | gbm_no_gnn |              0.2   |            1539 |       720        | 147        |                 8.25 |        7.5 |        9   |                      0.132   |   0.0562  |   0.207   |       2 |     0.00455  |          0.025   |
| y_label_FDA | gbm_no_gnn |              0.3   |            1539 |       392        |  81        |                10    |       10   |       10   |                      0.0733  |   0.0181  |   0.128   |       2 |     0.0026   |          0.0332  |
| y_label_FDA | gbm_no_gnn |              0.5   |            1539 |        38        |  11        |               nan    |      nan   |      nan   |                      0.0181  |   0.0181  |   0.0181  |       1 |     0        |          0.0526  |
| y_label_FDA | hazard     |              0.005 |            1539 |         2.45e+06 |   1.7e+04  |                60    |       60   |       60   |                      6.24    |   4.67    |   7.87    |       5 |     0.841    |          0.00554 |
| y_label_FDA | hazard     |              0.01  |            1539 |         1.43e+06 |   1.55e+04 |                60    |       60   |       60   |                      6.13    |   4.28    |   6.8     |       5 |     0.699    |          0.00778 |
| y_label_FDA | hazard     |              0.02  |            1539 |         8.52e+05 |   1.12e+04 |                50.5  |        9.5 |       55   |                      4.93    |   1.44    |   9       |       4 |     0.504    |          0.00952 |
| y_label_FDA | hazard     |              0.05  |            1539 |         1.31e+05 |   7.42e+03 |                20.5  |       10   |       39   |                      1.6     |   0.586   |   9.6     |       4 |     0.186    |          0.0192  |
| y_label_FDA | hazard     |              0.1   |            1539 |         2.09e+04 |   3.72e+03 |                11.8  |        8   |       22   |                      0.322   |   0.142   |   5.9     |       4 |     0.052    |          0.0233  |
| y_label_FDA | hazard     |              0.2   |            1539 |       485        |  66        |               nan    |      nan   |      nan   |                      0.0597  |   0.00725 |   0.112   |       2 |     0        |          0.00825 |
| y_label_FDA | hazard     |              0.3   |            1539 |       186        |  29        |               nan    |      nan   |      nan   |                      0.0524  |   0.0524  |   0.0524  |       1 |     0        |          0       |
| y_label_FDA | hazard     |              0.5   |            1539 |       102        |  15        |               nan    |      nan   |      nan   |                      0.0271  |   0.0271  |   0.0271  |       1 |     0        |          0       |
| y_label_FDA | lstm       |              0.005 |            1539 |         2.54e+06 |   1.34e+04 |                60    |       60   |       60   |                      4.67    |   3.71    |   6.8     |       5 |     0.838    |          0.00536 |
| y_label_FDA | lstm       |              0.01  |            1539 |         1.79e+06 |   1.15e+04 |                60    |       60   |       60   |                      5.23    |   1.7     |   6.8     |       5 |     0.753    |          0.00681 |
| y_label_FDA | lstm       |              0.02  |            1539 |         8.8e+05  |   8.22e+03 |                60    |       58   |       60   |                      2.14    |   0.114   |   7.29    |       5 |     0.525    |          0.00965 |
| y_label_FDA | lstm       |              0.05  |            1539 |         1.54e+05 |   3.19e+03 |                33.5  |       25   |       39   |                      0.275   |   0.00362 |   4.42    |       5 |     0.186    |          0.0193  |
| y_label_FDA | lstm       |              0.1   |            1539 |         1.65e+04 | 497        |                24.5  |       19   |       39   |                      0.154   |   0.00904 |   0.558   |       4 |     0.0429   |          0.0372  |
| y_label_FDA | lstm       |              0.2   |            1539 |         2.09e+03 |  83        |                19.5  |       13   |       37.5 |                      0.0345  |   0.00542 |   0.0716  |       4 |     0.00845  |          0.0469  |
| y_label_FDA | lstm       |              0.3   |            1539 |       878        |  30        |                15    |       14.5 |       37.5 |                      0.0217  |   0.00181 |   0.0309  |       3 |     0.00455  |          0.0478  |
| y_label_FDA | lstm       |              0.5   |            1539 |       535        |  13        |                26    |       15   |       37   |                      0.0118  |   0.00542 |   0.0181  |       2 |     0.00195  |          0.0486  |
| y_label_FDA | lstm_nopre |              0.005 |            1539 |         2.56e+06 |   1.31e+04 |                60    |       60   |       60   |                      4.67    |   3.27    |   6.8     |       5 |     0.84     |          0.00532 |
| y_label_FDA | lstm_nopre |              0.01  |            1539 |         1.81e+06 |   1.14e+04 |                60    |       60   |       60   |                      5.29    |   1.49    |   6.8     |       5 |     0.752    |          0.00675 |
| y_label_FDA | lstm_nopre |              0.02  |            1539 |         8.98e+05 |   8.4e+03  |                60    |       55   |       60   |                      2.31    |   0.161   |   7.42    |       5 |     0.533    |          0.0095  |
| y_label_FDA | lstm_nopre |              0.05  |            1539 |         1.53e+05 |   2.86e+03 |                32.8  |       21   |       40   |                      0.446   |   0.00181 |   3.88    |       5 |     0.19     |          0.0194  |
| y_label_FDA | lstm_nopre |              0.1   |            1539 |         3.76e+04 | 976        |                26.8  |       18.5 |       37.5 |                      0.0543  |   0.00181 |   1.61    |       5 |     0.0695   |          0.029   |
| y_label_FDA | lstm_nopre |              0.2   |            1539 |         7.18e+03 | 229        |                19.2  |       12   |       35.5 |                      0.0272  |   0.00181 |   0.347   |       4 |     0.0253   |          0.049   |
| y_label_FDA | lstm_nopre |              0.3   |            1539 |         3.36e+03 | 140        |                22    |       18   |       26   |                      0.122   |   0.00906 |   0.235   |       2 |     0.0091   |          0.0515  |
| y_label_FDA | lstm_nopre |              0.5   |            1539 |       268        |   7        |                26    |       26   |       26   |                      0.0127  |   0.0127  |   0.0127  |       1 |     0.00065  |          0.0336  |
| y_label_FDA | prr_lo     |              0.005 |            1539 |         2.43e+06 |   1.43e+04 |                60    |       60   |       60   |                      4.89    |   4.37    |   6.8     |       5 |     0.804    |          0.00542 |
| y_label_FDA | prr_lo     |              0.01  |            1539 |         1.66e+06 |   1.19e+04 |                60    |       60   |       60   |                      5.3     |   1.14    |   6.8     |       5 |     0.678    |          0.00657 |
| y_label_FDA | prr_lo     |              0.02  |            1539 |         5.95e+05 |   5.09e+03 |                60    |       60   |       60   |                      1.71    |   0.029   |   7.54    |       3 |     0.325    |          0.00865 |
| y_label_FDA | prr_lo     |              0.05  |            1539 |         5.54e+04 |   1.17e+03 |                54.2  |       48.5 |       60   |                      0.265   |   0.00906 |   1.85    |       3 |     0.0786   |          0.0186  |
| y_label_FDA | prr_lo     |              0.1   |            1539 |       593        |   3        |               nan    |      nan   |      nan   |                      0.00545 |   0.00545 |   0.00545 |       1 |     0        |          0       |
| y_label_FDA | prr_lo     |              0.2   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | prr_lo     |              0.3   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | prr_lo     |              0.5   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | ror_lo     |              0.005 |            1539 |         2.41e+06 |   1.42e+04 |                60    |       60   |       60   |                      4.92    |   4.28    |   6.8     |       5 |     0.803    |          0.00544 |
| y_label_FDA | ror_lo     |              0.01  |            1539 |         1.66e+06 |   1.2e+04  |                60    |       60   |       60   |                      5.32    |   1.22    |   6.8     |       5 |     0.679    |          0.00656 |
| y_label_FDA | ror_lo     |              0.02  |            1539 |         6.13e+05 |   5.34e+03 |                60    |       60   |       60   |                      1.01    |   0.156   |   7.57    |       4 |     0.34     |          0.00876 |
| y_label_FDA | ror_lo     |              0.05  |            1539 |         6.05e+04 |   1.29e+03 |                54    |       48   |       60   |                      0.276   |   0.0145  |   2.06    |       3 |     0.0851   |          0.0189  |
| y_label_FDA | ror_lo     |              0.1   |            1539 |         2.32e+03 |  61        |                42    |       42   |       42   |                      0.0541  |   0.0164  |   0.0917  |       2 |     0.00455  |          0.0354  |
| y_label_FDA | ror_lo     |              0.2   |            1539 |       782        |  26        |                37.5  |       37.5 |       37.5 |                      0.0477  |   0.0477  |   0.0477  |       1 |     0.0039   |          0.046   |
| y_label_FDA | ror_lo     |              0.3   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |
| y_label_FDA | ror_lo     |              0.5   |            1539 |         0        |   0        |               nan    |      nan   |      nan   |                    nan       | nan       | nan       |       0 |     0        |        nan       |

## Calibration

![calibration](calibration.png)

## Feature importance (gbm)

![importance](feature_importance.png)

| feature        |   share_of_gain |
|:---------------|----------------:|
| event_share    |          0.1    |
| gnn_score      |          0.0744 |
| drug_n_signals |          0.0549 |
| share_consumer |          0.052  |
| log_chi2       |          0.0519 |
| drug_n_events  |          0.0481 |
| log_event_n    |          0.0476 |
| drug_age       |          0.0472 |
| log_a          |          0.047  |
| log_drug_n     |          0.0465 |
| drug_share     |          0.0436 |
| share_hp       |          0.0398 |
| pair_age       |          0.0359 |
| log_ror_lo     |          0.0357 |
| log_prr_lo     |          0.0356 |

## AUPRC by test year

| level   | target      |   test_year | score      |   rows |   positives |   base_rate |    auprc |   precision_at_100 |
|:--------|:------------|------------:|:-----------|-------:|------------:|------------:|---------:|-------------------:|
| SMQ     | y_label_ANY |        2018 | gbm        | 725151 |        5088 |    0.00702  | 0.0151   |               0.06 |
| SMQ     | y_label_ANY |        2018 | gbm_no_gnn | 725151 |        5088 |    0.00702  | 0.0139   |               0    |
| SMQ     | y_label_ANY |        2018 | hazard     | 725151 |        5088 |    0.00702  | 0.0126   |               0.02 |
| SMQ     | y_label_ANY |        2018 | lstm       | 725151 |        5088 |    0.00702  | 0.0189   |               0    |
| SMQ     | y_label_ANY |        2018 | lstm_nopre | 725151 |        5088 |    0.00702  | 0.0209   |               0.1  |
| SMQ     | y_label_ANY |        2018 | prr_lo     | 725151 |        5088 |    0.00702  | 0.0138   |               0    |
| SMQ     | y_label_ANY |        2018 | ror_lo     | 725151 |        5088 |    0.00702  | 0.0143   |               0    |
| SMQ     | y_label_ANY |        2019 | gbm        | 769038 |        3905 |    0.00508  | 0.0106   |               0    |
| SMQ     | y_label_ANY |        2019 | gbm_no_gnn | 769038 |        3905 |    0.00508  | 0.0114   |               0.05 |
| SMQ     | y_label_ANY |        2019 | hazard     | 769038 |        3905 |    0.00508  | 0.013    |               0.03 |
| SMQ     | y_label_ANY |        2019 | lstm       | 769038 |        3905 |    0.00508  | 0.0165   |               0.03 |
| SMQ     | y_label_ANY |        2019 | lstm_nopre | 769038 |        3905 |    0.00508  | 0.0155   |               0    |
| SMQ     | y_label_ANY |        2019 | prr_lo     | 769038 |        3905 |    0.00508  | 0.0101   |               0    |
| SMQ     | y_label_ANY |        2019 | ror_lo     | 769038 |        3905 |    0.00508  | 0.0104   |               0    |
| SMQ     | y_label_ANY |        2020 | gbm        | 806018 |        3633 |    0.00451  | 0.0146   |               0.19 |
| SMQ     | y_label_ANY |        2020 | gbm_no_gnn | 806018 |        3633 |    0.00451  | 0.0118   |               0    |
| SMQ     | y_label_ANY |        2020 | hazard     | 806018 |        3633 |    0.00451  | 0.0148   |               0.03 |
| SMQ     | y_label_ANY |        2020 | lstm       | 806018 |        3633 |    0.00451  | 0.0157   |               0.09 |
| SMQ     | y_label_ANY |        2020 | lstm_nopre | 806018 |        3633 |    0.00451  | 0.015    |               0    |
| SMQ     | y_label_ANY |        2020 | prr_lo     | 806018 |        3633 |    0.00451  | 0.00869  |               0    |
| SMQ     | y_label_ANY |        2020 | ror_lo     | 806018 |        3633 |    0.00451  | 0.00887  |               0    |
| SMQ     | y_label_ANY |        2021 | gbm        | 837062 |        2303 |    0.00275  | 0.0104   |               0    |
| SMQ     | y_label_ANY |        2021 | gbm_no_gnn | 837062 |        2303 |    0.00275  | 0.00855  |               0    |
| SMQ     | y_label_ANY |        2021 | hazard     | 837062 |        2303 |    0.00275  | 0.0124   |               0.11 |
| SMQ     | y_label_ANY |        2021 | lstm       | 837062 |        2303 |    0.00275  | 0.0098   |               0.08 |
| SMQ     | y_label_ANY |        2021 | lstm_nopre | 837062 |        2303 |    0.00275  | 0.00987  |               0.03 |
| SMQ     | y_label_ANY |        2021 | prr_lo     | 837062 |        2303 |    0.00275  | 0.00483  |               0    |
| SMQ     | y_label_ANY |        2021 | ror_lo     | 837062 |        2303 |    0.00275  | 0.0049   |               0    |
| SMQ     | y_label_ANY |        2022 | gbm        | 860689 |        1636 |    0.0019   | 0.00633  |               0    |
| SMQ     | y_label_ANY |        2022 | gbm_no_gnn | 860689 |        1636 |    0.0019   | 0.0056   |               0    |
| SMQ     | y_label_ANY |        2022 | hazard     | 860689 |        1636 |    0.0019   | 0.00671  |               0.04 |
| SMQ     | y_label_ANY |        2022 | lstm       | 860689 |        1636 |    0.0019   | 0.00554  |               0    |
| SMQ     | y_label_ANY |        2022 | lstm_nopre | 860689 |        1636 |    0.0019   | 0.00532  |               0    |
| SMQ     | y_label_ANY |        2022 | prr_lo     | 860689 |        1636 |    0.0019   | 0.00347  |               0    |
| SMQ     | y_label_ANY |        2022 | ror_lo     | 860689 |        1636 |    0.0019   | 0.00348  |               0.01 |
| SMQ     | y_label_FDA |        2018 | gbm        | 565990 |        4408 |    0.00779  | 0.0168   |               0    |
| SMQ     | y_label_FDA |        2018 | gbm_no_gnn | 565990 |        4408 |    0.00779  | 0.0172   |               0    |
| SMQ     | y_label_FDA |        2018 | hazard     | 565990 |        4408 |    0.00779  | 0.0186   |               0.11 |
| SMQ     | y_label_FDA |        2018 | lstm       | 565990 |        4408 |    0.00779  | 0.0213   |               0    |
| SMQ     | y_label_FDA |        2018 | lstm_nopre | 565990 |        4408 |    0.00779  | 0.0242   |               0.21 |
| SMQ     | y_label_FDA |        2018 | prr_lo     | 565990 |        4408 |    0.00779  | 0.0157   |               0    |
| SMQ     | y_label_FDA |        2018 | ror_lo     | 565990 |        4408 |    0.00779  | 0.0163   |               0    |
| SMQ     | y_label_FDA |        2019 | gbm        | 599238 |        3231 |    0.00539  | 0.0126   |               0.01 |
| SMQ     | y_label_FDA |        2019 | gbm_no_gnn | 599238 |        3231 |    0.00539  | 0.0127   |               0    |
| SMQ     | y_label_FDA |        2019 | hazard     | 599238 |        3231 |    0.00539  | 0.0119   |               0    |
| SMQ     | y_label_FDA |        2019 | lstm       | 599238 |        3231 |    0.00539  | 0.0166   |               0.03 |
| SMQ     | y_label_FDA |        2019 | lstm_nopre | 599238 |        3231 |    0.00539  | 0.0158   |               0    |
| SMQ     | y_label_FDA |        2019 | prr_lo     | 599238 |        3231 |    0.00539  | 0.0109   |               0    |
| SMQ     | y_label_FDA |        2019 | ror_lo     | 599238 |        3231 |    0.00539  | 0.0112   |               0    |
| SMQ     | y_label_FDA |        2020 | gbm        | 627348 |        2843 |    0.00453  | 0.0143   |               0.03 |
| SMQ     | y_label_FDA |        2020 | gbm_no_gnn | 627348 |        2843 |    0.00453  | 0.0121   |               0.03 |
| SMQ     | y_label_FDA |        2020 | hazard     | 627348 |        2843 |    0.00453  | 0.0175   |               0    |
| SMQ     | y_label_FDA |        2020 | lstm       | 627348 |        2843 |    0.00453  | 0.0161   |               0.11 |
| SMQ     | y_label_FDA |        2020 | lstm_nopre | 627348 |        2843 |    0.00453  | 0.0155   |               0    |
| SMQ     | y_label_FDA |        2020 | prr_lo     | 627348 |        2843 |    0.00453  | 0.0101   |               0    |
| SMQ     | y_label_FDA |        2020 | ror_lo     | 627348 |        2843 |    0.00453  | 0.0104   |               0    |
| SMQ     | y_label_FDA |        2021 | gbm        | 650996 |        2083 |    0.0032   | 0.013    |               0    |
| SMQ     | y_label_FDA |        2021 | gbm_no_gnn | 650996 |        2083 |    0.0032   | 0.00991  |               0    |
| SMQ     | y_label_FDA |        2021 | hazard     | 650996 |        2083 |    0.0032   | 0.00976  |               0    |
| SMQ     | y_label_FDA |        2021 | lstm       | 650996 |        2083 |    0.0032   | 0.0109   |               0.03 |
| SMQ     | y_label_FDA |        2021 | lstm_nopre | 650996 |        2083 |    0.0032   | 0.0116   |               0.03 |
| SMQ     | y_label_FDA |        2021 | prr_lo     | 650996 |        2083 |    0.0032   | 0.00633  |               0    |
| SMQ     | y_label_FDA |        2021 | ror_lo     | 650996 |        2083 |    0.0032   | 0.00641  |               0    |
| SMQ     | y_label_FDA |        2022 | gbm        | 668134 |        1589 |    0.00238  | 0.0075   |               0.01 |
| SMQ     | y_label_FDA |        2022 | gbm_no_gnn | 668134 |        1589 |    0.00238  | 0.00714  |               0    |
| SMQ     | y_label_FDA |        2022 | hazard     | 668134 |        1589 |    0.00238  | 0.0101   |               0.09 |
| SMQ     | y_label_FDA |        2022 | lstm       | 668134 |        1589 |    0.00238  | 0.00785  |               0    |
| SMQ     | y_label_FDA |        2022 | lstm_nopre | 668134 |        1589 |    0.00238  | 0.00747  |               0    |
| SMQ     | y_label_FDA |        2022 | prr_lo     | 668134 |        1589 |    0.00238  | 0.00486  |               0.01 |
| SMQ     | y_label_FDA |        2022 | ror_lo     | 668134 |        1589 |    0.00238  | 0.00489  |               0.01 |
| SMQ     | y_label_EMA |        2018 | gbm        | 297114 |         815 |    0.00274  | 0.00828  |               0    |
| SMQ     | y_label_EMA |        2018 | gbm_no_gnn | 297114 |         815 |    0.00274  | 0.00776  |               0.04 |
| SMQ     | y_label_EMA |        2018 | hazard     | 297114 |         815 |    0.00274  | 0.00768  |               0.1  |
| SMQ     | y_label_EMA |        2018 | lstm       | 297114 |         815 |    0.00274  | 0.00769  |               0.04 |
| SMQ     | y_label_EMA |        2018 | lstm_nopre | 297114 |         815 |    0.00274  | 0.00688  |               0    |
| SMQ     | y_label_EMA |        2018 | prr_lo     | 297114 |         815 |    0.00274  | 0.00619  |               0    |
| SMQ     | y_label_EMA |        2018 | ror_lo     | 297114 |         815 |    0.00274  | 0.00634  |               0    |
| SMQ     | y_label_EMA |        2019 | gbm        | 313005 |         802 |    0.00256  | 0.014    |               0.16 |
| SMQ     | y_label_EMA |        2019 | gbm_no_gnn | 313005 |         802 |    0.00256  | 0.00727  |               0.06 |
| SMQ     | y_label_EMA |        2019 | hazard     | 313005 |         802 |    0.00256  | 0.00534  |               0    |
| SMQ     | y_label_EMA |        2019 | lstm       | 313005 |         802 |    0.00256  | 0.00507  |               0    |
| SMQ     | y_label_EMA |        2019 | lstm_nopre | 313005 |         802 |    0.00256  | 0.00545  |               0    |
| SMQ     | y_label_EMA |        2019 | prr_lo     | 313005 |         802 |    0.00256  | 0.00537  |               0    |
| SMQ     | y_label_EMA |        2019 | ror_lo     | 313005 |         802 |    0.00256  | 0.00557  |               0    |
| SMQ     | y_label_EMA |        2020 | gbm        | 326437 |         970 |    0.00297  | 0.0059   |               0.07 |
| SMQ     | y_label_EMA |        2020 | gbm_no_gnn | 326437 |         970 |    0.00297  | 0.00645  |               0.07 |
| SMQ     | y_label_EMA |        2020 | hazard     | 326437 |         970 |    0.00297  | 0.00566  |               0    |
| SMQ     | y_label_EMA |        2020 | lstm       | 326437 |         970 |    0.00297  | 0.00367  |               0    |
| SMQ     | y_label_EMA |        2020 | lstm_nopre | 326437 |         970 |    0.00297  | 0.00376  |               0    |
| SMQ     | y_label_EMA |        2020 | prr_lo     | 326437 |         970 |    0.00297  | 0.00404  |               0    |
| SMQ     | y_label_EMA |        2020 | ror_lo     | 326437 |         970 |    0.00297  | 0.00408  |               0    |
| SMQ     | y_label_EMA |        2021 | gbm        | 337377 |         345 |    0.00102  | 0.00359  |               0.03 |
| SMQ     | y_label_EMA |        2021 | gbm_no_gnn | 337377 |         345 |    0.00102  | 0.00393  |               0.03 |
| SMQ     | y_label_EMA |        2021 | hazard     | 337377 |         345 |    0.00102  | 0.00286  |               0    |
| SMQ     | y_label_EMA |        2021 | lstm       | 337377 |         345 |    0.00102  | 0.00133  |               0.01 |
| SMQ     | y_label_EMA |        2021 | lstm_nopre | 337377 |         345 |    0.00102  | 0.00198  |               0    |
| SMQ     | y_label_EMA |        2021 | prr_lo     | 337377 |         345 |    0.00102  | 0.00181  |               0    |
| SMQ     | y_label_EMA |        2021 | ror_lo     | 337377 |         345 |    0.00102  | 0.00186  |               0    |
| SMQ     | y_label_EMA |        2022 | gbm        | 346057 |         194 |    0.000561 | 0.0023   |               0    |
| SMQ     | y_label_EMA |        2022 | gbm_no_gnn | 346057 |         194 |    0.000561 | 0.00243  |               0    |
| SMQ     | y_label_EMA |        2022 | hazard     | 346057 |         194 |    0.000561 | 0.00445  |               0    |
| SMQ     | y_label_EMA |        2022 | lstm       | 346057 |         194 |    0.000561 | 0.000678 |               0    |
| SMQ     | y_label_EMA |        2022 | lstm_nopre | 346057 |         194 |    0.000561 | 0.000435 |               0    |
| SMQ     | y_label_EMA |        2022 | prr_lo     | 346057 |         194 |    0.000561 | 0.000541 |               0    |
| SMQ     | y_label_EMA |        2022 | ror_lo     | 346057 |         194 |    0.000561 | 0.00054  |               0    |

![example_aspirin_1.png](example_aspirin_1.png)

![example_nabumetone_2.png](example_nabumetone_2.png)

![example_pasireotide_3.png](example_pasireotide_3.png)
