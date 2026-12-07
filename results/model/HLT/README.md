# Learned models vs. PRR/ROR

Training sample: y_label_ANY: 37,964 positive rows, y_label_FDA: 35,227 positive rows, y_label_EMA: 3,211 positive rows

Rows: pairs with >= 3 cases at the row's month. PRR/ROR here are scored on exactly the models' rows, calib years and test years, so these baseline numbers differ from results/milestone/ (all rows, cutoffs picked on all train years).

Lead = sustained lead (see evaluate_baselines.sustained_lead). Catch rate = warning on in the 12 months before the label change. Lead and false alarms are medians over test years (min/max = spread); catch rate and test precision are pooled.

## Ranking quality on test years (mean over 2018-2022)

| target      | score      |    auprc |   precision_at_100 |   base_rate |
|:------------|:-----------|---------:|-------------------:|------------:|
| y_label_ANY | gbm        | 0.00495  |              0.002 |    0.0013   |
| y_label_ANY | gbm_no_gnn | 0.00452  |              0.014 |    0.0013   |
| y_label_ANY | hazard     | 0.00428  |              0.01  |    0.0013   |
| y_label_ANY | lstm       | 0.00496  |              0     |    0.0013   |
| y_label_ANY | lstm_nopre | 0.00529  |              0     |    0.0013   |
| y_label_ANY | prr_lo     | 0.00242  |              0     |    0.0013   |
| y_label_ANY | ror_lo     | 0.00245  |              0     |    0.0013   |
| y_label_EMA | gbm        | 0.000859 |              0     |    0.000318 |
| y_label_EMA | gbm_no_gnn | 0.00121  |              0.008 |    0.000318 |
| y_label_EMA | hazard     | 0.000909 |              0     |    0.000318 |
| y_label_EMA | lstm       | 0.000465 |              0     |    0.000318 |
| y_label_EMA | lstm_nopre | 0.000464 |              0     |    0.000318 |
| y_label_EMA | prr_lo     | 0.000727 |              0     |    0.000318 |
| y_label_EMA | ror_lo     | 0.000736 |              0     |    0.000318 |
| y_label_FDA | gbm        | 0.00591  |              0.008 |    0.00153  |
| y_label_FDA | gbm_no_gnn | 0.00519  |              0.006 |    0.00153  |
| y_label_FDA | hazard     | 0.00499  |              0.004 |    0.00153  |
| y_label_FDA | lstm       | 0.00596  |              0     |    0.00153  |
| y_label_FDA | lstm_nopre | 0.00623  |              0     |    0.00153  |
| y_label_FDA | prr_lo     | 0.00288  |              0     |    0.00153  |
| y_label_FDA | ror_lo     | 0.00292  |              0.002 |    0.00153  |

## Lead time at 5% target precision (cutoff picked on calib year)

`target_precision` is what the cutoff was chosen for on calib rows; `test_precision` is what it actually achieved on test rows. Read the second one.

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |    fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|----------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |               0.05 |            2248 |         3.58e+04 |   4.77e+03 |                  7   |        4.5 |        9   |                       0.661  |   0.00887 |   4.76   |       4 |     0.0369   |          0.0118  |
| y_label_ANY | gbm_no_gnn |               0.05 |            2248 |       143        |  38        |                nan   |      nan   |      nan   |                       0.0488 |   0.0488  |   0.0488 |       1 |     0        |          0       |
| y_label_ANY | hazard     |               0.05 |            2248 |         1.17e+04 | 867        |                 11   |        1   |       19   |                       0.291  |   0.202   |   0.608  |       3 |     0.0129   |          0.0171  |
| y_label_ANY | lstm       |               0.05 |            2248 |         6.44e+04 |   1.48e+03 |                 22   |       18   |       26   |                       0.94   |   0.0892  |   1.79   |       2 |     0.0387   |          0.0131  |
| y_label_ANY | lstm_nopre |               0.05 |            2248 |         6.62e+04 |   1.9e+03  |                 19   |       19   |       19   |                       1.22   |   0.0127  |   2.42   |       2 |     0.0387   |          0.0136  |
| y_label_ANY | prr_lo     |               0.05 |            2248 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_ANY | ror_lo     |               0.05 |            2248 |         1.26e+03 |  54        |                 15   |       15   |       15   |                       0.07   |   0.07    |   0.07   |       1 |     0.000445 |          0.00633 |
| y_label_EMA | gbm        |               0.05 |             286 |         1.32e+04 |   2.24e+03 |                  7   |        2   |       18   |                       1.16   |   0.718   |   5.02   |       4 |     0.0175   |          0.00228 |
| y_label_EMA | gbm_no_gnn |               0.05 |             286 |         1.04e+04 |   1.61e+03 |                 15   |       15   |       15   |                       0.603  |   0.238   |   4.35   |       4 |     0.014    |          0.00144 |
| y_label_EMA | hazard     |               0.05 |             286 |         8.76e+03 |   1.08e+03 |                 16   |        8   |       24   |                       0.75   |   0.161   |   2.23   |       4 |     0.0175   |          0.00228 |
| y_label_EMA | lstm       |               0.05 |             286 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_EMA | lstm_nopre |               0.05 |             286 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_EMA | prr_lo     |               0.05 |             286 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_EMA | ror_lo     |               0.05 |             286 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_FDA | gbm        |               0.05 |            2001 |         3.84e+04 |   4.64e+03 |                  7   |        5   |       10   |                       0.136  |   0.0291  |   6.47   |       5 |     0.0575   |          0.0155  |
| y_label_FDA | gbm_no_gnn |               0.05 |            2001 |         1.12e+03 | 290        |                 31   |        2   |       60   |                       0.232  |   0.217   |   0.248  |       2 |     0.002    |          0.0242  |
| y_label_FDA | hazard     |               0.05 |            2001 |         2.59e+04 |   2.5e+03  |                  9   |        8   |       11   |                       0.489  |   0.061   |   1.84   |       5 |     0.018    |          0.00814 |
| y_label_FDA | lstm       |               0.05 |            2001 |         6.85e+04 |   1.54e+03 |                 21   |       13   |       23   |                       0.029  |   0.0243  |   2.44   |       3 |     0.048    |          0.0142  |
| y_label_FDA | lstm_nopre |               0.05 |            2001 |         7.43e+04 |   1.95e+03 |                 12.2 |        4   |       20.5 |                       0.0372 |   0.0225  |   3.1    |       3 |     0.0545   |          0.0147  |
| y_label_FDA | prr_lo     |               0.05 |            2001 |         0        |   0        |                nan   |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |        nan       |
| y_label_FDA | ror_lo     |               0.05 |            2001 |         1.15e+03 |  52        |                 10   |       10   |       10   |                       0.0852 |   0.0852  |   0.0852 |       1 |     0.001    |          0.00698 |

## Lead time vs. precision and false alarms

![lead vs precision](lead_vs_precision.png)

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |    fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|----------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |              0.005 |            2248 |         5.86e+06 |   1.03e+05 |                60    |       12   |       60   |                      20.5    |  15.2     |  47.1    |       5 |     0.626    |         0.00248  |
| y_label_ANY | gbm        |              0.01  |            2248 |         2.34e+06 |   7.18e+04 |                31    |        8   |       50.5 |                      16.7    |   6.09    |  31.6    |       5 |     0.459    |         0.00426  |
| y_label_ANY | gbm        |              0.02  |            2248 |         4.61e+05 |   2.59e+04 |                 9.5  |        6.5 |       27   |                       3.72   |   0.3     |  25.6    |       4 |     0.18     |         0.00802  |
| y_label_ANY | gbm        |              0.05  |            2248 |         3.58e+04 |   4.77e+03 |                 7    |        4.5 |        9   |                       0.661  |   0.00887 |   4.76   |       4 |     0.0369   |         0.0118   |
| y_label_ANY | gbm        |              0.1   |            2248 |         1.06e+03 | 318        |                 6.75 |        5   |        8.5 |                       0.2    |   0.0518  |   0.348  |       2 |     0.00133  |         0.0255   |
| y_label_ANY | gbm        |              0.2   |            2248 |       474        | 182        |                 2    |        2   |        2   |                       0.227  |   0.227   |   0.227  |       1 |     0.000445 |         0.0316   |
| y_label_ANY | gbm        |              0.3   |            2248 |       425        | 171        |                 4    |        4   |        4   |                       0.214  |   0.214   |   0.214  |       1 |     0.000445 |         0.0188   |
| y_label_ANY | gbm        |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.005 |            2248 |         5.75e+06 |   1.05e+05 |                56    |       11   |       60   |                      29.4    |  11.1     |  39.7    |       5 |     0.61     |         0.00244  |
| y_label_ANY | gbm_no_gnn |              0.01  |            2248 |         2.32e+06 |   7.38e+04 |                21.5  |        8   |       42   |                      24.4    |   2.07    |  32      |       5 |     0.435    |         0.00396  |
| y_label_ANY | gbm_no_gnn |              0.02  |            2248 |         4.27e+05 |   1.88e+04 |                 9    |        7   |       28   |                       0.629  |   0.166   |  23.5    |       3 |     0.155    |         0.00757  |
| y_label_ANY | gbm_no_gnn |              0.05  |            2248 |       143        |  38        |               nan    |      nan   |      nan   |                       0.0488 |   0.0488  |   0.0488 |       1 |     0        |         0        |
| y_label_ANY | gbm_no_gnn |              0.1   |            2248 |        41        |   8        |               nan    |      nan   |      nan   |                       0.0103 |   0.0103  |   0.0103 |       1 |     0        |         0        |
| y_label_ANY | gbm_no_gnn |              0.2   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.3   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | gbm_no_gnn |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | hazard     |              0.005 |            2248 |         5.51e+06 |   8.24e+04 |                56    |       12   |       60   |                      22.4    |  10       |  31.6    |       5 |     0.609    |         0.00256  |
| y_label_ANY | hazard     |              0.01  |            2248 |         1.84e+06 |   4.94e+04 |                39    |        7.5 |       44   |                      11.4    |   4.47    |  20.5    |       5 |     0.398    |         0.00472  |
| y_label_ANY | hazard     |              0.02  |            2248 |         1.94e+05 |   1.22e+04 |                10    |        4   |       25   |                       3.17   |   0.938   |   5.43   |       5 |     0.0988   |         0.00923  |
| y_label_ANY | hazard     |              0.05  |            2248 |         1.17e+04 | 867        |                11    |        1   |       19   |                       0.291  |   0.202   |   0.608  |       3 |     0.0129   |         0.0171   |
| y_label_ANY | hazard     |              0.1   |            2248 |       175        |  29        |               nan    |      nan   |      nan   |                       0.0372 |   0.0372  |   0.0372 |       1 |     0        |         0        |
| y_label_ANY | hazard     |              0.2   |            2248 |       130        |  18        |               nan    |      nan   |      nan   |                       0.0231 |   0.0231  |   0.0231 |       1 |     0        |         0        |
| y_label_ANY | hazard     |              0.3   |            2248 |       130        |  18        |               nan    |      nan   |      nan   |                       0.0231 |   0.0231  |   0.0231 |       1 |     0        |         0        |
| y_label_ANY | hazard     |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.005 |            2248 |         5.81e+06 |   5.71e+04 |                60    |       56   |       60   |                      14.6    |   2.39    |  31.6    |       5 |     0.621    |         0.00252  |
| y_label_ANY | lstm       |              0.01  |            2248 |         2.41e+06 |   3.25e+04 |                53    |       49.5 |       60   |                       7.42   |   0.225   |  23.1    |       5 |     0.437    |         0.0042   |
| y_label_ANY | lstm       |              0.02  |            2248 |         6.83e+05 |   1.27e+04 |                36.5  |       10   |       58   |                       3.03   |   0.00379 |  10.1    |       5 |     0.219    |         0.00714  |
| y_label_ANY | lstm       |              0.05  |            2248 |         6.44e+04 |   1.48e+03 |                22    |       18   |       26   |                       0.94   |   0.0892  |   1.79   |       2 |     0.0387   |         0.0131   |
| y_label_ANY | lstm       |              0.1   |            2248 |         1.48e+03 |  51        |                25    |       25   |       25   |                       0.065  |   0.065   |   0.065  |       1 |     0.000445 |         0.00135  |
| y_label_ANY | lstm       |              0.2   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.3   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm       |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.005 |            2248 |         5.85e+06 |   5.58e+04 |                60    |       56   |       60   |                      14      |   1.96    |  31.6    |       5 |     0.622    |         0.00251  |
| y_label_ANY | lstm_nopre |              0.01  |            2248 |         2.47e+06 |   3.32e+04 |                59    |       50   |       60   |                       6.9    |   0.0114  |  24.6    |       5 |     0.442    |         0.0042   |
| y_label_ANY | lstm_nopre |              0.02  |            2248 |         7.69e+05 |   1.34e+04 |                36.5  |       14.5 |       47   |                       2.48   |   0.00505 |  11.2    |       5 |     0.249    |         0.00731  |
| y_label_ANY | lstm_nopre |              0.05  |            2248 |         6.62e+04 |   1.9e+03  |                19    |       19   |       19   |                       1.22   |   0.0127  |   2.42   |       2 |     0.0387   |         0.0136   |
| y_label_ANY | lstm_nopre |              0.1   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.2   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.3   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | lstm_nopre |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.005 |            2248 |         4.07e+06 |   5.09e+04 |                60    |       56   |       60   |                      16.4    |   1.07    |  31.6    |       4 |     0.427    |         0.00238  |
| y_label_ANY | prr_lo     |              0.01  |            2248 |         1.21e+06 |   2.42e+04 |                55    |       40   |       60   |                       0.634  |   0.204   |  29.9    |       4 |     0.213    |         0.00376  |
| y_label_ANY | prr_lo     |              0.02  |            2248 |         1.65e+04 | 440        |                43    |       15   |       60   |                       0.169  |   0.0968  |   0.3    |       3 |     0.00445  |         0.00546  |
| y_label_ANY | prr_lo     |              0.05  |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.1   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.2   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.3   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | prr_lo     |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.005 |            2248 |         4.06e+06 |   5.09e+04 |                60    |       56   |       60   |                      16.4    |   1.19    |  31.6    |       4 |     0.427    |         0.00238  |
| y_label_ANY | ror_lo     |              0.01  |            2248 |         1.22e+06 |   2.45e+04 |                47    |       33   |       60   |                       0.732  |   0.294   |  29.9    |       4 |     0.214    |         0.00373  |
| y_label_ANY | ror_lo     |              0.02  |            2248 |         1.67e+04 | 465        |                41.5  |       15   |       60   |                       0.176  |   0.106   |   0.315  |       3 |     0.00489  |         0.00556  |
| y_label_ANY | ror_lo     |              0.05  |            2248 |         1.26e+03 |  54        |                15    |       15   |       15   |                       0.07   |   0.07    |   0.07   |       1 |     0.000445 |         0.00633  |
| y_label_ANY | ror_lo     |              0.1   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.2   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.3   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_ANY | ror_lo     |              0.5   |            2248 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm        |              0.005 |             286 |         3.79e+05 |   3.51e+04 |                10.8  |        7   |       13   |                      31.2    |  13       |  51.6    |       4 |     0.224    |         0.00102  |
| y_label_EMA | gbm        |              0.01  |             286 |         1.48e+05 |   1.6e+04  |                12.5  |        6   |       20   |                      16.7    |   5.91    |  18.4    |       4 |     0.108    |         0.0011   |
| y_label_EMA | gbm        |              0.02  |             286 |         5.8e+04  |   6.82e+03 |                16.8  |        2   |       27   |                       5.17   |   2.67    |  11.5    |       4 |     0.0385   |         0.00138  |
| y_label_EMA | gbm        |              0.05  |             286 |         1.32e+04 |   2.24e+03 |                 7    |        2   |       18   |                       1.16   |   0.718   |   5.02   |       4 |     0.0175   |         0.00228  |
| y_label_EMA | gbm        |              0.1   |             286 |         1.94e+03 | 353        |                 2    |        2   |        2   |                       0.319  |   0.2     |   0.758  |       3 |     0.0035   |         0.00465  |
| y_label_EMA | gbm        |              0.2   |             286 |       123        |  36        |               nan    |      nan   |      nan   |                       0.129  |   0.129   |   0.129  |       1 |     0        |         0        |
| y_label_EMA | gbm        |              0.3   |             286 |        21        |   6        |               nan    |      nan   |      nan   |                       0.0214 |   0.0214  |   0.0214 |       1 |     0        |         0        |
| y_label_EMA | gbm        |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | gbm_no_gnn |              0.005 |             286 |         2.57e+05 |   2.38e+04 |                 6    |        4.5 |       12   |                      14.3    |   3.3     |  30.3    |       5 |     0.14     |         0.000891 |
| y_label_EMA | gbm_no_gnn |              0.01  |             286 |         8.54e+04 |   9.68e+03 |                12.5  |        5.5 |       15   |                       7.49   |   1.73    |  18.1    |       4 |     0.0664   |         0.00075  |
| y_label_EMA | gbm_no_gnn |              0.02  |             286 |         3.23e+04 |   4.18e+03 |                20    |       20   |       20   |                       1.8    |   0.74    |  10.7    |       4 |     0.021    |         0.00108  |
| y_label_EMA | gbm_no_gnn |              0.05  |             286 |         1.04e+04 |   1.61e+03 |                15    |       15   |       15   |                       0.603  |   0.238   |   4.35   |       4 |     0.014    |         0.00144  |
| y_label_EMA | gbm_no_gnn |              0.1   |             286 |         3.18e+03 | 568        |                12    |       12   |       12   |                       0.139  |   0.118   |   1.79   |       3 |     0.0105   |         0.00345  |
| y_label_EMA | gbm_no_gnn |              0.2   |             286 |       279        |  57        |                 4    |        4   |        4   |                       0.0794 |   0.0357  |   0.0854 |       3 |     0.0035   |         0.0143   |
| y_label_EMA | gbm_no_gnn |              0.3   |             286 |       137        |  34        |               nan    |      nan   |      nan   |                       0.0606 |   0.0393  |   0.0819 |       2 |     0        |         0        |
| y_label_EMA | gbm_no_gnn |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | hazard     |              0.005 |             286 |         3.15e+05 |   2.99e+04 |                 8.75 |        5   |       19   |                      27.5    |   3.1     |  33.9    |       5 |     0.203    |         0.00103  |
| y_label_EMA | hazard     |              0.01  |             286 |         1.34e+05 |   1.5e+04  |                10    |        6   |       19.5 |                      16      |   1.02    |  17.3    |       5 |     0.105    |         0.00135  |
| y_label_EMA | hazard     |              0.02  |             286 |         3.58e+04 |   4.39e+03 |                 7.5  |        3.5 |       26   |                       3.76   |   1.23    |   7.08   |       4 |     0.042    |         0.0017   |
| y_label_EMA | hazard     |              0.05  |             286 |         8.76e+03 |   1.08e+03 |                16    |        8   |       24   |                       0.75   |   0.161   |   2.23   |       4 |     0.0175   |         0.00228  |
| y_label_EMA | hazard     |              0.1   |             286 |         2.58e+03 | 301        |                26    |       26   |       26   |                       0.194  |   0.0571  |   0.834  |       3 |     0.0035   |         0.00272  |
| y_label_EMA | hazard     |              0.2   |             286 |       313        |  37        |               nan    |      nan   |      nan   |                       0.134  |   0.134   |   0.134  |       1 |     0        |         0        |
| y_label_EMA | hazard     |              0.3   |             286 |        84        |  10        |               nan    |      nan   |      nan   |                       0.0361 |   0.0361  |   0.0361 |       1 |     0        |         0        |
| y_label_EMA | hazard     |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.005 |             286 |         2.06e+04 | 355        |               nan    |      nan   |      nan   |                       0.632  |   0.436   |   0.829  |       2 |     0        |         0        |
| y_label_EMA | lstm       |              0.01  |             286 |         3.61e+03 |  79        |               nan    |      nan   |      nan   |                       0.282  |   0.282   |   0.282  |       1 |     0        |         0        |
| y_label_EMA | lstm       |              0.02  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.05  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.1   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.2   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.3   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm       |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.005 |             286 |         6.97e+03 | 174        |               nan    |      nan   |      nan   |                       0.621  |   0.621   |   0.621  |       1 |     0        |         0        |
| y_label_EMA | lstm_nopre |              0.01  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.02  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.05  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.1   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.2   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.3   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | lstm_nopre |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.005 |             286 |         2.57e+04 | 542        |                60    |       60   |       60   |                       0.614  |   0.194   |   1.12   |       3 |     0.0035   |         0        |
| y_label_EMA | prr_lo     |              0.01  |             286 |         3.73e+03 |  72        |               nan    |      nan   |      nan   |                       0.257  |   0.257   |   0.257  |       1 |     0        |         0        |
| y_label_EMA | prr_lo     |              0.02  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.05  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.1   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.2   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.3   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | prr_lo     |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.005 |             286 |         2.59e+04 | 542        |                60    |       60   |       60   |                       0.586  |   0.19    |   1.16   |       3 |     0.0035   |         0        |
| y_label_EMA | ror_lo     |              0.01  |             286 |         3.71e+03 |  74        |               nan    |      nan   |      nan   |                       0.264  |   0.264   |   0.264  |       1 |     0        |         0        |
| y_label_EMA | ror_lo     |              0.02  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.05  |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.1   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.2   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.3   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_EMA | ror_lo     |              0.5   |             286 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm        |              0.005 |            2001 |         5.06e+06 |   8.17e+04 |                60    |       20   |       60   |                      30.2    |   6.69    |  39.9    |       5 |     0.655    |         0.00271  |
| y_label_FDA | gbm        |              0.01  |            2001 |         2.59e+06 |   7.11e+04 |                43.5  |        8   |       56   |                      30.9    |   3.39    |  34      |       5 |     0.529    |         0.00403  |
| y_label_FDA | gbm        |              0.02  |            2001 |         6.18e+05 |   3.08e+04 |                12    |        7.5 |       31   |                       2.77   |   0.863   |  31.8    |       5 |     0.258    |         0.00734  |
| y_label_FDA | gbm        |              0.05  |            2001 |         3.84e+04 |   4.64e+03 |                 7    |        5   |       10   |                       0.136  |   0.0291  |   6.47   |       5 |     0.0575   |         0.0155   |
| y_label_FDA | gbm        |              0.1   |            2001 |         1.42e+04 |   2.21e+03 |                 4    |        4   |        4   |                       0.524  |   0.0722  |   2.94   |       3 |     0.0275   |         0.0155   |
| y_label_FDA | gbm        |              0.2   |            2001 |         2.23e+03 | 346        |                 6.25 |        3.5 |        9   |                       0.278  |   0.231   |   0.325  |       2 |     0.0035   |         0.00717  |
| y_label_FDA | gbm        |              0.3   |            2001 |         1.48e+03 | 232        |                 9    |        9   |        9   |                       0.187  |   0.148   |   0.226  |       2 |     0.0015   |         0.00676  |
| y_label_FDA | gbm        |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.005 |            2001 |         5.08e+06 |   8.03e+04 |                56    |       16.5 |       60   |                      25.8    |   8.16    |  45.5    |       5 |     0.645    |         0.00264  |
| y_label_FDA | gbm_no_gnn |              0.01  |            2001 |         2.51e+06 |   6.86e+04 |                33    |       12   |       52   |                      27      |   3.26    |  38.3    |       5 |     0.507    |         0.0039   |
| y_label_FDA | gbm_no_gnn |              0.02  |            2001 |         6.16e+05 |   2.25e+04 |                33    |       12   |       60   |                       8.64   |   0.453   |  27.6    |       3 |     0.224    |         0.0067   |
| y_label_FDA | gbm_no_gnn |              0.05  |            2001 |         1.12e+03 | 290        |                31    |        2   |       60   |                       0.232  |   0.217   |   0.248  |       2 |     0.002    |         0.0242   |
| y_label_FDA | gbm_no_gnn |              0.1   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.2   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | gbm_no_gnn |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | hazard     |              0.005 |            2001 |         4.88e+06 |   6.24e+04 |                60    |       28.5 |       60   |                      26.1    |   4.36    |  30.2    |       5 |     0.633    |         0.00273  |
| y_label_FDA | hazard     |              0.01  |            2001 |         1.65e+06 |   4.17e+04 |                43    |        7   |       54   |                      16.3    |   2.12    |  23      |       5 |     0.443    |         0.00541  |
| y_label_FDA | hazard     |              0.02  |            2001 |         3.39e+05 |   1.77e+04 |                19    |        7   |       25   |                       6.26   |   1.08    |  10.3    |       5 |     0.179    |         0.009    |
| y_label_FDA | hazard     |              0.05  |            2001 |         2.59e+04 |   2.5e+03  |                 9    |        8   |       11   |                       0.489  |   0.061   |   1.84   |       5 |     0.018    |         0.00814  |
| y_label_FDA | hazard     |              0.1   |            2001 |         8.81e+03 | 735        |                12.8  |        8.5 |       17   |                       0.592  |   0.0765  |   1.11   |       2 |     0.0085   |         0.0106   |
| y_label_FDA | hazard     |              0.2   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | hazard     |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | hazard     |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.005 |            2001 |         5.11e+06 |   4.65e+04 |                60    |       56   |       60   |                      16.2    |   2.51    |  30.2    |       5 |     0.665    |         0.00274  |
| y_label_FDA | lstm       |              0.01  |            2001 |         2.61e+06 |   3.18e+04 |                57    |       55   |       60   |                       9.26   |   0.331   |  28.6    |       5 |     0.502    |         0.00408  |
| y_label_FDA | lstm       |              0.02  |            2001 |         8.24e+05 |   1.33e+04 |                40    |       11   |       50.5 |                       3.33   |   0.00963 |  14.8    |       5 |     0.282    |         0.00699  |
| y_label_FDA | lstm       |              0.05  |            2001 |         6.85e+04 |   1.54e+03 |                21    |       13   |       23   |                       0.029  |   0.0243  |   2.44   |       3 |     0.048    |         0.0142   |
| y_label_FDA | lstm       |              0.1   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.2   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm       |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.005 |            2001 |         5.15e+06 |   4.6e+04  |                60    |       56   |       60   |                      15.7    |   1.81    |  30.2    |       5 |     0.667    |         0.00274  |
| y_label_FDA | lstm_nopre |              0.01  |            2001 |         2.68e+06 |   3.32e+04 |                60    |       55   |       60   |                       9.32   |   0.111   |  32      |       5 |     0.508    |         0.00405  |
| y_label_FDA | lstm_nopre |              0.02  |            2001 |         8.57e+05 |   1.31e+04 |                42    |       14.5 |       55   |                       3.53   |   0.0773  |  14.2    |       4 |     0.301    |         0.0072   |
| y_label_FDA | lstm_nopre |              0.05  |            2001 |         7.43e+04 |   1.95e+03 |                12.2  |        4   |       20.5 |                       0.0372 |   0.0225  |   3.1    |       3 |     0.0545   |         0.0147   |
| y_label_FDA | lstm_nopre |              0.1   |            2001 |         4.14e+03 | 241        |                 8.5  |        8.5 |        8.5 |                       0.393  |   0.393   |   0.393  |       1 |     0.002    |         0.00604  |
| y_label_FDA | lstm_nopre |              0.2   |            2001 |         3.22e+03 | 191        |                 8.5  |        8.5 |        8.5 |                       0.31   |   0.31    |   0.31   |       1 |     0.001    |         0.00744  |
| y_label_FDA | lstm_nopre |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | lstm_nopre |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.005 |            2001 |         4.1e+06  |   5e+04    |                58    |       54.5 |       60   |                      25.1    |   1.17    |  30.2    |       4 |     0.501    |         0.00257  |
| y_label_FDA | prr_lo     |              0.01  |            2001 |         1.48e+06 |   2.32e+04 |                58    |       51   |       60   |                       1.68   |   0.23    |  34.3    |       4 |     0.268    |         0.00358  |
| y_label_FDA | prr_lo     |              0.02  |            2001 |         1.26e+05 |   3.29e+03 |                41.5  |       32.5 |       60   |                       0.453  |   0.165   |   4.76   |       3 |     0.042    |         0.00595  |
| y_label_FDA | prr_lo     |              0.05  |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.1   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.2   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | prr_lo     |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.005 |            2001 |         4.1e+06  |   5e+04    |                60    |       56   |       60   |                      25      |   1.21    |  30.2    |       4 |     0.5      |         0.00257  |
| y_label_FDA | ror_lo     |              0.01  |            2001 |         1.5e+06  |   2.35e+04 |                58    |       48   |       60   |                       1.99   |   0.24    |  34.3    |       4 |     0.272    |         0.00357  |
| y_label_FDA | ror_lo     |              0.02  |            2001 |         1.29e+05 |   3.36e+03 |                41    |       26   |       60   |                       0.464  |   0.15    |   4.85   |       3 |     0.044    |         0.00606  |
| y_label_FDA | ror_lo     |              0.05  |            2001 |         1.15e+03 |  52        |                10    |       10   |       10   |                       0.0852 |   0.0852  |   0.0852 |       1 |     0.001    |         0.00698  |
| y_label_FDA | ror_lo     |              0.1   |            2001 |       536        |  23        |               nan    |      nan   |      nan   |                       0.0377 |   0.0377  |   0.0377 |       1 |     0        |         0        |
| y_label_FDA | ror_lo     |              0.2   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.3   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |
| y_label_FDA | ror_lo     |              0.5   |            2001 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan       | nan      |       0 |     0        |       nan        |

## Calibration

![calibration](calibration.png)

## Feature importance (gbm)

![importance](feature_importance.png)

| feature        |   share_of_gain |
|:---------------|----------------:|
| gnn_score      |          0.108  |
| drug_n_signals |          0.0834 |
| log_a          |          0.0748 |
| drug_n_events  |          0.0697 |
| drug_share     |          0.0694 |
| event_share    |          0.0573 |
| log_drug_n     |          0.0544 |
| share_consumer |          0.0409 |
| log_chi2       |          0.0399 |
| drug_age       |          0.0383 |
| log_prr_lo     |          0.0347 |
| share_hp       |          0.0332 |
| log_event_n    |          0.0325 |
| max_log_prr_lo |          0.0287 |
| share_serious  |          0.0269 |

## AUPRC by test year

| level   | target      |   test_year | score      |    rows |   positives |   base_rate |    auprc |   precision_at_100 |
|:--------|:------------|------------:|:-----------|--------:|------------:|------------:|---------:|-------------------:|
| HLT     | y_label_ANY |        2018 | gbm        | 2564945 |        5921 |    0.00231  | 0.00851  |               0    |
| HLT     | y_label_ANY |        2018 | gbm_no_gnn | 2564945 |        5921 |    0.00231  | 0.0086   |               0.04 |
| HLT     | y_label_ANY |        2018 | hazard     | 2564945 |        5921 |    0.00231  | 0.00578  |               0    |
| HLT     | y_label_ANY |        2018 | lstm       | 2564945 |        5921 |    0.00231  | 0.00813  |               0    |
| HLT     | y_label_ANY |        2018 | lstm_nopre | 2564945 |        5921 |    0.00231  | 0.00853  |               0    |
| HLT     | y_label_ANY |        2018 | prr_lo     | 2564945 |        5921 |    0.00231  | 0.00425  |               0    |
| HLT     | y_label_ANY |        2018 | ror_lo     | 2564945 |        5921 |    0.00231  | 0.00431  |               0    |
| HLT     | y_label_ANY |        2019 | gbm        | 2825769 |        4268 |    0.00151  | 0.00546  |               0.01 |
| HLT     | y_label_ANY |        2019 | gbm_no_gnn | 2825769 |        4268 |    0.00151  | 0.00462  |               0    |
| HLT     | y_label_ANY |        2019 | hazard     | 2825769 |        4268 |    0.00151  | 0.005    |               0    |
| HLT     | y_label_ANY |        2019 | lstm       | 2825769 |        4268 |    0.00151  | 0.00513  |               0    |
| HLT     | y_label_ANY |        2019 | lstm_nopre | 2825769 |        4268 |    0.00151  | 0.00553  |               0    |
| HLT     | y_label_ANY |        2019 | prr_lo     | 2825769 |        4268 |    0.00151  | 0.00278  |               0    |
| HLT     | y_label_ANY |        2019 | ror_lo     | 2825769 |        4268 |    0.00151  | 0.00281  |               0    |
| HLT     | y_label_ANY |        2020 | gbm        | 3055856 |        3765 |    0.00123  | 0.00429  |               0    |
| HLT     | y_label_ANY |        2020 | gbm_no_gnn | 3055856 |        3765 |    0.00123  | 0.00375  |               0    |
| HLT     | y_label_ANY |        2020 | hazard     | 3055856 |        3765 |    0.00123  | 0.00459  |               0    |
| HLT     | y_label_ANY |        2020 | lstm       | 3055856 |        3765 |    0.00123  | 0.00457  |               0    |
| HLT     | y_label_ANY |        2020 | lstm_nopre | 3055856 |        3765 |    0.00123  | 0.00486  |               0    |
| HLT     | y_label_ANY |        2020 | prr_lo     | 3055856 |        3765 |    0.00123  | 0.00241  |               0    |
| HLT     | y_label_ANY |        2020 | ror_lo     | 3055856 |        3765 |    0.00123  | 0.00245  |               0    |
| HLT     | y_label_ANY |        2021 | gbm        | 3257546 |        2859 |    0.000878 | 0.00401  |               0    |
| HLT     | y_label_ANY |        2021 | gbm_no_gnn | 3257546 |        2859 |    0.000878 | 0.00346  |               0    |
| HLT     | y_label_ANY |        2021 | hazard     | 3257546 |        2859 |    0.000878 | 0.00359  |               0.02 |
| HLT     | y_label_ANY |        2021 | lstm       | 3257546 |        2859 |    0.000878 | 0.00415  |               0    |
| HLT     | y_label_ANY |        2021 | lstm_nopre | 3257546 |        2859 |    0.000878 | 0.00458  |               0    |
| HLT     | y_label_ANY |        2021 | prr_lo     | 3257546 |        2859 |    0.000878 | 0.00156  |               0    |
| HLT     | y_label_ANY |        2021 | ror_lo     | 3257546 |        2859 |    0.000878 | 0.00157  |               0    |
| HLT     | y_label_ANY |        2022 | gbm        | 3413240 |        1902 |    0.000557 | 0.00247  |               0    |
| HLT     | y_label_ANY |        2022 | gbm_no_gnn | 3413240 |        1902 |    0.000557 | 0.0022   |               0.03 |
| HLT     | y_label_ANY |        2022 | hazard     | 3413240 |        1902 |    0.000557 | 0.00243  |               0.03 |
| HLT     | y_label_ANY |        2022 | lstm       | 3413240 |        1902 |    0.000557 | 0.0028   |               0    |
| HLT     | y_label_ANY |        2022 | lstm_nopre | 3413240 |        1902 |    0.000557 | 0.00294  |               0    |
| HLT     | y_label_ANY |        2022 | prr_lo     | 3413240 |        1902 |    0.000557 | 0.0011   |               0    |
| HLT     | y_label_ANY |        2022 | ror_lo     | 3413240 |        1902 |    0.000557 | 0.00112  |               0    |
| HLT     | y_label_FDA |        2018 | gbm        | 1967498 |        5369 |    0.00273  | 0.0101   |               0    |
| HLT     | y_label_FDA |        2018 | gbm_no_gnn | 1967498 |        5369 |    0.00273  | 0.00858  |               0.02 |
| HLT     | y_label_FDA |        2018 | hazard     | 1967498 |        5369 |    0.00273  | 0.0066   |               0    |
| HLT     | y_label_FDA |        2018 | lstm       | 1967498 |        5369 |    0.00273  | 0.00934  |               0    |
| HLT     | y_label_FDA |        2018 | lstm_nopre | 1967498 |        5369 |    0.00273  | 0.00974  |               0    |
| HLT     | y_label_FDA |        2018 | prr_lo     | 1967498 |        5369 |    0.00273  | 0.00496  |               0    |
| HLT     | y_label_FDA |        2018 | ror_lo     | 1967498 |        5369 |    0.00273  | 0.00504  |               0    |
| HLT     | y_label_FDA |        2019 | gbm        | 2161448 |        3803 |    0.00176  | 0.00603  |               0    |
| HLT     | y_label_FDA |        2019 | gbm_no_gnn | 2161448 |        3803 |    0.00176  | 0.00538  |               0    |
| HLT     | y_label_FDA |        2019 | hazard     | 2161448 |        3803 |    0.00176  | 0.00641  |               0.02 |
| HLT     | y_label_FDA |        2019 | lstm       | 2161448 |        3803 |    0.00176  | 0.00636  |               0    |
| HLT     | y_label_FDA |        2019 | lstm_nopre | 2161448 |        3803 |    0.00176  | 0.00679  |               0    |
| HLT     | y_label_FDA |        2019 | prr_lo     | 2161448 |        3803 |    0.00176  | 0.00329  |               0    |
| HLT     | y_label_FDA |        2019 | ror_lo     | 2161448 |        3803 |    0.00176  | 0.00333  |               0.01 |
| HLT     | y_label_FDA |        2020 | gbm        | 2333147 |        3296 |    0.00141  | 0.00571  |               0.01 |
| HLT     | y_label_FDA |        2020 | gbm_no_gnn | 2333147 |        3296 |    0.00141  | 0.00462  |               0    |
| HLT     | y_label_FDA |        2020 | hazard     | 2333147 |        3296 |    0.00141  | 0.00535  |               0    |
| HLT     | y_label_FDA |        2020 | lstm       | 2333147 |        3296 |    0.00141  | 0.00563  |               0    |
| HLT     | y_label_FDA |        2020 | lstm_nopre | 2333147 |        3296 |    0.00141  | 0.00566  |               0    |
| HLT     | y_label_FDA |        2020 | prr_lo     | 2333147 |        3296 |    0.00141  | 0.00289  |               0    |
| HLT     | y_label_FDA |        2020 | ror_lo     | 2333147 |        3296 |    0.00141  | 0.00294  |               0    |
| HLT     | y_label_FDA |        2021 | gbm        | 2483040 |        2709 |    0.00109  | 0.0047   |               0.03 |
| HLT     | y_label_FDA |        2021 | gbm_no_gnn | 2483040 |        2709 |    0.00109  | 0.00404  |               0    |
| HLT     | y_label_FDA |        2021 | hazard     | 2483040 |        2709 |    0.00109  | 0.00433  |               0    |
| HLT     | y_label_FDA |        2021 | lstm       | 2483040 |        2709 |    0.00109  | 0.00514  |               0    |
| HLT     | y_label_FDA |        2021 | lstm_nopre | 2483040 |        2709 |    0.00109  | 0.00533  |               0    |
| HLT     | y_label_FDA |        2021 | prr_lo     | 2483040 |        2709 |    0.00109  | 0.00197  |               0    |
| HLT     | y_label_FDA |        2021 | ror_lo     | 2483040 |        2709 |    0.00109  | 0.00199  |               0    |
| HLT     | y_label_FDA |        2022 | gbm        | 2593420 |        1737 |    0.00067  | 0.00298  |               0    |
| HLT     | y_label_FDA |        2022 | gbm_no_gnn | 2593420 |        1737 |    0.00067  | 0.00331  |               0.01 |
| HLT     | y_label_FDA |        2022 | hazard     | 2593420 |        1737 |    0.00067  | 0.00225  |               0    |
| HLT     | y_label_FDA |        2022 | lstm       | 2593420 |        1737 |    0.00067  | 0.00334  |               0    |
| HLT     | y_label_FDA |        2022 | lstm_nopre | 2593420 |        1737 |    0.00067  | 0.00364  |               0    |
| HLT     | y_label_FDA |        2022 | prr_lo     | 2593420 |        1737 |    0.00067  | 0.00127  |               0    |
| HLT     | y_label_FDA |        2022 | ror_lo     | 2593420 |        1737 |    0.00067  | 0.0013   |               0    |
| HLT     | y_label_EMA |        2018 | gbm        | 1243282 |         667 |    0.000536 | 0.00121  |               0    |
| HLT     | y_label_EMA |        2018 | gbm_no_gnn | 1243282 |         667 |    0.000536 | 0.00148  |               0    |
| HLT     | y_label_EMA |        2018 | hazard     | 1243282 |         667 |    0.000536 | 0.00142  |               0    |
| HLT     | y_label_EMA |        2018 | lstm       | 1243282 |         667 |    0.000536 | 0.000787 |               0    |
| HLT     | y_label_EMA |        2018 | lstm_nopre | 1243282 |         667 |    0.000536 | 0.000901 |               0    |
| HLT     | y_label_EMA |        2018 | prr_lo     | 1243282 |         667 |    0.000536 | 0.00147  |               0    |
| HLT     | y_label_EMA |        2018 | ror_lo     | 1243282 |         667 |    0.000536 | 0.00149  |               0    |
| HLT     | y_label_EMA |        2019 | gbm        | 1362629 |         528 |    0.000387 | 0.00109  |               0    |
| HLT     | y_label_EMA |        2019 | gbm_no_gnn | 1362629 |         528 |    0.000387 | 0.00268  |               0.04 |
| HLT     | y_label_EMA |        2019 | hazard     | 1362629 |         528 |    0.000387 | 0.000755 |               0    |
| HLT     | y_label_EMA |        2019 | lstm       | 1362629 |         528 |    0.000387 | 0.000723 |               0    |
| HLT     | y_label_EMA |        2019 | lstm_nopre | 1362629 |         528 |    0.000387 | 0.00064  |               0    |
| HLT     | y_label_EMA |        2019 | prr_lo     | 1362629 |         528 |    0.000387 | 0.000841 |               0    |
| HLT     | y_label_EMA |        2019 | ror_lo     | 1362629 |         528 |    0.000387 | 0.000862 |               0    |
| HLT     | y_label_EMA |        2020 | gbm        | 1465319 |         560 |    0.000382 | 0.000668 |               0    |
| HLT     | y_label_EMA |        2020 | gbm_no_gnn | 1465319 |         560 |    0.000382 | 0.000679 |               0    |
| HLT     | y_label_EMA |        2020 | hazard     | 1465319 |         560 |    0.000382 | 0.000807 |               0    |
| HLT     | y_label_EMA |        2020 | lstm       | 1465319 |         560 |    0.000382 | 0.000463 |               0    |
| HLT     | y_label_EMA |        2020 | lstm_nopre | 1465319 |         560 |    0.000382 | 0.000457 |               0    |
| HLT     | y_label_EMA |        2020 | prr_lo     | 1465319 |         560 |    0.000382 | 0.000601 |               0    |
| HLT     | y_label_EMA |        2020 | ror_lo     | 1465319 |         560 |    0.000382 | 0.000601 |               0    |
| HLT     | y_label_EMA |        2021 | gbm        | 1554130 |         247 |    0.000159 | 0.000641 |               0    |
| HLT     | y_label_EMA |        2021 | gbm_no_gnn | 1554130 |         247 |    0.000159 | 0.000589 |               0    |
| HLT     | y_label_EMA |        2021 | hazard     | 1554130 |         247 |    0.000159 | 0.000669 |               0    |
| HLT     | y_label_EMA |        2021 | lstm       | 1554130 |         247 |    0.000159 | 0.00019  |               0    |
| HLT     | y_label_EMA |        2021 | lstm_nopre | 1554130 |         247 |    0.000159 | 0.000173 |               0    |
| HLT     | y_label_EMA |        2021 | prr_lo     | 1554130 |         247 |    0.000159 | 0.000309 |               0    |
| HLT     | y_label_EMA |        2021 | ror_lo     | 1554130 |         247 |    0.000159 | 0.000309 |               0    |
| HLT     | y_label_EMA |        2022 | gbm        | 1626007 |         203 |    0.000125 | 0.000685 |               0    |
| HLT     | y_label_EMA |        2022 | gbm_no_gnn | 1626007 |         203 |    0.000125 | 0.000618 |               0    |
| HLT     | y_label_EMA |        2022 | hazard     | 1626007 |         203 |    0.000125 | 0.000888 |               0    |
| HLT     | y_label_EMA |        2022 | lstm       | 1626007 |         203 |    0.000125 | 0.000162 |               0    |
| HLT     | y_label_EMA |        2022 | lstm_nopre | 1626007 |         203 |    0.000125 | 0.000147 |               0    |
| HLT     | y_label_EMA |        2022 | prr_lo     | 1626007 |         203 |    0.000125 | 0.000416 |               0    |
| HLT     | y_label_EMA |        2022 | ror_lo     | 1626007 |         203 |    0.000125 | 0.000416 |               0    |

![example_decitabine_1.png](example_decitabine_1.png)

![example_lapatinib_2.png](example_lapatinib_2.png)

![example_dapsone_3.png](example_dapsone_3.png)
