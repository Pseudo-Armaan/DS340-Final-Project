# Learned models vs. PRR/ROR

Training sample: y_label_ANY: 1,635 positive rows, y_label_FDA: 1,455 positive rows, y_label_EMA: 180 positive rows

Rows: pairs with >= 3 cases at the row's month. PRR/ROR here are scored on exactly the models' rows, calib years and test years, so these baseline numbers differ from results/milestone/ (all rows, cutoffs picked on all train years).

Lead = sustained lead (see evaluate_baselines.sustained_lead). Catch rate = warning on in the 12 months before the label change. Lead and false alarms are medians over test years (min/max = spread); catch rate and test precision are pooled.

## Ranking quality on test years (mean over 2018-2022)

| target      | score      |    auprc |   precision_at_100 |   base_rate |
|:------------|:-----------|---------:|-------------------:|------------:|
| y_label_ANY | gbm        | 0.00063  |                  0 |    0.00013  |
| y_label_ANY | gbm_no_gnn | 0.000882 |                  0 |    0.00013  |
| y_label_ANY | hazard     | 0.000416 |                  0 |    0.00013  |
| y_label_ANY | lstm       | 0.000125 |                  0 |    0.00013  |
| y_label_ANY | lstm_nopre | 0.000418 |                  0 |    0.00013  |
| y_label_ANY | prr_lo     | 0.00032  |                  0 |    0.00013  |
| y_label_ANY | ror_lo     | 0.000323 |                  0 |    0.00013  |
| y_label_EMA | gbm        | 0.000114 |                  0 |    1.76e-05 |
| y_label_EMA | gbm_no_gnn | 9.14e-05 |                  0 |    1.76e-05 |
| y_label_EMA | hazard     | 0.000304 |                  0 |    1.76e-05 |
| y_label_EMA | lstm       | 1.46e-05 |                  0 |    1.76e-05 |
| y_label_EMA | lstm_nopre | 1.74e-05 |                  0 |    1.76e-05 |
| y_label_EMA | prr_lo     | 3.39e-05 |                  0 |    1.76e-05 |
| y_label_EMA | ror_lo     | 3.39e-05 |                  0 |    1.76e-05 |
| y_label_FDA | gbm        | 0.000396 |                  0 |    0.000147 |
| y_label_FDA | gbm_no_gnn | 0.000399 |                  0 |    0.000147 |
| y_label_FDA | hazard     | 0.000359 |                  0 |    0.000147 |
| y_label_FDA | lstm       | 0.000134 |                  0 |    0.000147 |
| y_label_FDA | lstm_nopre | 0.000778 |                  0 |    0.000147 |
| y_label_FDA | prr_lo     | 0.000399 |                  0 |    0.000147 |
| y_label_FDA | ror_lo     | 0.000402 |                  0 |    0.000147 |

## Lead time at 5% target precision (cutoff picked on calib year)

`target_precision` is what the cutoff was chosen for on calib rows; `test_precision` is what it actually achieved on test rows. Read the second one.

| target      | score      |   target_precision |   label_changes |   warning_months |   onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |   fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|---------:|---------------------:|-----------:|-----------:|-----------------------------:|---------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |               0.05 |              49 |         5        |        1 |                  nan |        nan |        nan |                       0.0667 |   0.0667 |   0.0667 |       1 |            0 |                0 |
| y_label_ANY | gbm_no_gnn |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_ANY | hazard     |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_ANY | lstm       |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_ANY | lstm_nopre |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_ANY | prr_lo     |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_ANY | ror_lo     |               0.05 |              49 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | gbm        |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | gbm_no_gnn |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | hazard     |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | lstm       |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | lstm_nopre |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | prr_lo     |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_EMA | ror_lo     |               0.05 |               4 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | gbm        |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | gbm_no_gnn |               0.05 |              37 |         1.34e+03 |       76 |                  nan |        nan |        nan |                       7.6    |   7.6    |   7.6    |       1 |            0 |                0 |
| y_label_FDA | hazard     |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | lstm       |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | lstm_nopre |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | prr_lo     |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |
| y_label_FDA | ror_lo     |               0.05 |              37 |         0        |        0 |                  nan |        nan |        nan |                     nan      | nan      | nan      |       0 |            0 |              nan |

## Lead time vs. precision and false alarms

![lead vs precision](lead_vs_precision.png)

| target      | score      |   target_precision |   label_changes |   warning_months |     onsets |   median_lead_months |   lead_min |   lead_max |   false_alarms_per_drug_year |   fa_min |   fa_max |   years |   catch_rate |   test_precision |
|:------------|:-----------|-------------------:|----------------:|-----------------:|-----------:|---------------------:|-----------:|-----------:|-----------------------------:|---------:|---------:|--------:|-------------:|-----------------:|
| y_label_ANY | gbm        |              0.005 |              49 |         1.38e+04 | 416        |                30    |       30   |       30   |                      13.9    |   0.467  |  27.3    |       2 |       0.0204 |         0.000723 |
| y_label_ANY | gbm        |              0.01  |              49 |         8.86e+03 | 386        |                 2    |        2   |        2   |                      12.8    |   0.0667 |  25.6    |       2 |       0.0204 |         0.000564 |
| y_label_ANY | gbm        |              0.02  |              49 |         2.78e+03 | 146        |               nan    |      nan   |      nan   |                       4.87   |   0.0667 |   9.67   |       2 |       0      |         0        |
| y_label_ANY | gbm        |              0.05  |              49 |         5        |   1        |               nan    |      nan   |      nan   |                       0.0667 |   0.0667 |   0.0667 |       1 |       0      |         0        |
| y_label_ANY | gbm        |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm        |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm        |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm        |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm_no_gnn |              0.005 |              49 |         2.04e+04 | 640        |                30    |       30   |       30   |                      21.3    |   4.33   |  38.3    |       2 |       0.0204 |         0.000491 |
| y_label_ANY | gbm_no_gnn |              0.01  |              49 |       959        |  34        |               nan    |      nan   |      nan   |                       2.27   |   2.27   |   2.27   |       1 |       0      |         0        |
| y_label_ANY | gbm_no_gnn |              0.02  |              49 |        72        |  16        |               nan    |      nan   |      nan   |                       1.07   |   1.07   |   1.07   |       1 |       0      |         0        |
| y_label_ANY | gbm_no_gnn |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm_no_gnn |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm_no_gnn |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm_no_gnn |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | gbm_no_gnn |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.005 |              49 |         5.65e+04 |   3.43e+03 |                19    |       19   |       19   |                     229      | 229      | 229      |       1 |       0.0612 |         0.000301 |
| y_label_ANY | hazard     |              0.01  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.02  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | hazard     |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.005 |              49 |         6.77e+03 | 242        |               nan    |      nan   |      nan   |                      16.1    |  16.1    |  16.1    |       1 |       0      |         0        |
| y_label_ANY | lstm       |              0.01  |              49 |         2.67e+03 | 102        |               nan    |      nan   |      nan   |                       6.8    |   6.8    |   6.8    |       1 |       0      |         0        |
| y_label_ANY | lstm       |              0.02  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm       |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.005 |              49 |         4.23e+04 |   3.42e+03 |                17.5  |       17.5 |       17.5 |                     114      |  30.4    | 197      |       2 |       0.163  |         0.00106  |
| y_label_ANY | lstm_nopre |              0.01  |              49 |         1.28e+04 |   1.21e+03 |                22    |       22   |       22   |                      80.9    |  80.9    |  80.9    |       1 |       0.102  |         0.00226  |
| y_label_ANY | lstm_nopre |              0.02  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | lstm_nopre |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.005 |              49 |         1.05e+04 | 451        |                54    |       54   |       54   |                      15      |  12.5    |  17.6    |       2 |       0.0204 |         0.000381 |
| y_label_ANY | prr_lo     |              0.01  |              49 |         2.46e+03 | 134        |                29    |       29   |       29   |                       8.93   |   8.93   |   8.93   |       1 |       0.0204 |         0.00163  |
| y_label_ANY | prr_lo     |              0.02  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | prr_lo     |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.005 |              49 |         1.05e+04 | 457        |                54    |       54   |       54   |                      15.2    |  12.7    |  17.7    |       2 |       0.0204 |         0.000381 |
| y_label_ANY | ror_lo     |              0.01  |              49 |         2.46e+03 | 135        |                29    |       29   |       29   |                       9      |   9      |   9      |       1 |       0.0204 |         0.00163  |
| y_label_ANY | ror_lo     |              0.02  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.05  |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.1   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.2   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.3   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_ANY | ror_lo     |              0.5   |              49 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm        |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | gbm_no_gnn |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | hazard     |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm       |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | lstm_nopre |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | prr_lo     |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.005 |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.01  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.02  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.05  |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.1   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.2   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.3   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_EMA | ror_lo     |              0.5   |               4 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.005 |              37 |         1.02e+05 |   2.69e+03 |                21    |       21   |       21   |                     135      |  80.3    | 189      |       2 |       0.135  |         0.000482 |
| y_label_FDA | gbm        |              0.01  |              37 |         2.2e+04  | 909        |               nan    |      nan   |      nan   |                      45.5    |  43.3    |  47.6    |       2 |       0      |         0.000544 |
| y_label_FDA | gbm        |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm        |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm_no_gnn |              0.005 |              37 |         6.51e+04 |   5.37e+03 |                 7.75 |        5   |       10.5 |                     268      | 159      | 378      |       2 |       0.189  |         0.000569 |
| y_label_FDA | gbm_no_gnn |              0.01  |              37 |         1.51e+04 |   1.07e+03 |               nan    |      nan   |      nan   |                      53.5    |  39.5    |  67.5    |       2 |       0      |         0.000464 |
| y_label_FDA | gbm_no_gnn |              0.02  |              37 |         5.07e+03 | 359        |               nan    |      nan   |      nan   |                      17.9    |   8.8    |  27      |       2 |       0      |         0.000591 |
| y_label_FDA | gbm_no_gnn |              0.05  |              37 |         1.34e+03 |  76        |               nan    |      nan   |      nan   |                       7.6    |   7.6    |   7.6    |       1 |       0      |         0        |
| y_label_FDA | gbm_no_gnn |              0.1   |              37 |         1.05e+03 |  55        |               nan    |      nan   |      nan   |                       5.5    |   5.5    |   5.5    |       1 |       0      |         0        |
| y_label_FDA | gbm_no_gnn |              0.2   |              37 |         1.05e+03 |  55        |               nan    |      nan   |      nan   |                       5.5    |   5.5    |   5.5    |       1 |       0      |         0        |
| y_label_FDA | gbm_no_gnn |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | gbm_no_gnn |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.005 |              37 |         1.53e+05 |   8.08e+03 |                23    |       23   |       23   |                     808      | 808      | 808      |       1 |       0.189  |         0.000443 |
| y_label_FDA | hazard     |              0.01  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | hazard     |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.005 |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.01  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm       |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.005 |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.01  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | lstm_nopre |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.005 |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.01  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | prr_lo     |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.005 |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.01  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.02  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.05  |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.1   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.2   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.3   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |
| y_label_FDA | ror_lo     |              0.5   |              37 |         0        |   0        |               nan    |      nan   |      nan   |                     nan      | nan      | nan      |       0 |       0      |       nan        |

## Calibration

![calibration](calibration.png)

## Feature importance (gbm)

![importance](feature_importance.png)

| feature          |   share_of_gain |
|:-----------------|----------------:|
| log_a            |          0.168  |
| log_drug_n       |          0.0768 |
| drug_n_signals   |          0.0741 |
| share_consumer   |          0.0588 |
| gnn_score        |          0.051  |
| growth_12        |          0.0445 |
| event_share      |          0.0436 |
| share_serious    |          0.0405 |
| share_hp         |          0.0401 |
| log_event_n      |          0.0398 |
| below_max_prr_lo |          0.0375 |
| log_chi2         |          0.0336 |
| max_log_prr_lo   |          0.0327 |
| drug_share       |          0.0326 |
| pair_age         |          0.0321 |

## AUPRC by test year

| level   | target      |   test_year | score      |   rows |   positives |   base_rate |    auprc |   precision_at_100 |
|:--------|:------------|------------:|:-----------|-------:|------------:|------------:|---------:|-------------------:|
| PT      | y_label_ANY |        2018 | gbm        | 607965 |         140 |    0.00023  | 0.000341 |                  0 |
| PT      | y_label_ANY |        2018 | gbm_no_gnn | 607965 |         140 |    0.00023  | 0.000585 |                  0 |
| PT      | y_label_ANY |        2018 | hazard     | 607965 |         140 |    0.00023  | 0.000269 |                  0 |
| PT      | y_label_ANY |        2018 | lstm       | 607965 |         140 |    0.00023  | 0.000199 |                  0 |
| PT      | y_label_ANY |        2018 | lstm_nopre | 607965 |         140 |    0.00023  | 0.00107  |                  0 |
| PT      | y_label_ANY |        2018 | prr_lo     | 607965 |         140 |    0.00023  | 0.000567 |                  0 |
| PT      | y_label_ANY |        2018 | ror_lo     | 607965 |         140 |    0.00023  | 0.000572 |                  0 |
| PT      | y_label_ANY |        2019 | gbm        | 679772 |          81 |    0.000119 | 0.000225 |                  0 |
| PT      | y_label_ANY |        2019 | gbm_no_gnn | 679772 |          81 |    0.000119 | 0.000541 |                  0 |
| PT      | y_label_ANY |        2019 | hazard     | 679772 |          81 |    0.000119 | 0.00017  |                  0 |
| PT      | y_label_ANY |        2019 | lstm       | 679772 |          81 |    0.000119 | 9.94e-05 |                  0 |
| PT      | y_label_ANY |        2019 | lstm_nopre | 679772 |          81 |    0.000119 | 0.000203 |                  0 |
| PT      | y_label_ANY |        2019 | prr_lo     | 679772 |          81 |    0.000119 | 0.000145 |                  0 |
| PT      | y_label_ANY |        2019 | ror_lo     | 679772 |          81 |    0.000119 | 0.000145 |                  0 |
| PT      | y_label_ANY |        2020 | gbm        | 745730 |         100 |    0.000134 | 0.000968 |                  0 |
| PT      | y_label_ANY |        2020 | gbm_no_gnn | 745730 |         100 |    0.000134 | 0.00267  |                  0 |
| PT      | y_label_ANY |        2020 | hazard     | 745730 |         100 |    0.000134 | 0.0008   |                  0 |
| PT      | y_label_ANY |        2020 | lstm       | 745730 |         100 |    0.000134 | 0.000112 |                  0 |
| PT      | y_label_ANY |        2020 | lstm_nopre | 745730 |         100 |    0.000134 | 0.0002   |                  0 |
| PT      | y_label_ANY |        2020 | prr_lo     | 745730 |         100 |    0.000134 | 0.000156 |                  0 |
| PT      | y_label_ANY |        2020 | ror_lo     | 745730 |         100 |    0.000134 | 0.000155 |                  0 |
| PT      | y_label_ANY |        2021 | gbm        | 802028 |          82 |    0.000102 | 0.000171 |                  0 |
| PT      | y_label_ANY |        2021 | gbm_no_gnn | 802028 |          82 |    0.000102 | 0.000218 |                  0 |
| PT      | y_label_ANY |        2021 | hazard     | 802028 |          82 |    0.000102 | 0.000273 |                  0 |
| PT      | y_label_ANY |        2021 | lstm       | 802028 |          82 |    0.000102 | 7.55e-05 |                  0 |
| PT      | y_label_ANY |        2021 | lstm_nopre | 802028 |          82 |    0.000102 | 0.000392 |                  0 |
| PT      | y_label_ANY |        2021 | prr_lo     | 802028 |          82 |    0.000102 | 0.000498 |                  0 |
| PT      | y_label_ANY |        2021 | ror_lo     | 802028 |          82 |    0.000102 | 0.000498 |                  0 |
| PT      | y_label_ANY |        2022 | gbm        | 849496 |          54 |    6.36e-05 | 0.00144  |                  0 |
| PT      | y_label_ANY |        2022 | gbm_no_gnn | 849496 |          54 |    6.36e-05 | 0.000393 |                  0 |
| PT      | y_label_ANY |        2022 | hazard     | 849496 |          54 |    6.36e-05 | 0.000569 |                  0 |
| PT      | y_label_ANY |        2022 | lstm       | 849496 |          54 |    6.36e-05 | 0.000138 |                  0 |
| PT      | y_label_ANY |        2022 | lstm_nopre | 849496 |          54 |    6.36e-05 | 0.000229 |                  0 |
| PT      | y_label_ANY |        2022 | prr_lo     | 849496 |          54 |    6.36e-05 | 0.000236 |                  0 |
| PT      | y_label_ANY |        2022 | ror_lo     | 849496 |          54 |    6.36e-05 | 0.000244 |                  0 |
| PT      | y_label_FDA |        2018 | gbm        | 384478 |         123 |    0.00032  | 0.000682 |                  0 |
| PT      | y_label_FDA |        2018 | gbm_no_gnn | 384478 |         123 |    0.00032  | 0.00088  |                  0 |
| PT      | y_label_FDA |        2018 | hazard     | 384478 |         123 |    0.00032  | 0.000548 |                  0 |
| PT      | y_label_FDA |        2018 | lstm       | 384478 |         123 |    0.00032  | 0.000194 |                  0 |
| PT      | y_label_FDA |        2018 | lstm_nopre | 384478 |         123 |    0.00032  | 0.0011   |                  0 |
| PT      | y_label_FDA |        2018 | prr_lo     | 384478 |         123 |    0.00032  | 0.000581 |                  0 |
| PT      | y_label_FDA |        2018 | ror_lo     | 384478 |         123 |    0.00032  | 0.000586 |                  0 |
| PT      | y_label_FDA |        2019 | gbm        | 432408 |          53 |    0.000123 | 0.000198 |                  0 |
| PT      | y_label_FDA |        2019 | gbm_no_gnn | 432408 |          53 |    0.000123 | 0.000158 |                  0 |
| PT      | y_label_FDA |        2019 | hazard     | 432408 |          53 |    0.000123 | 0.000138 |                  0 |
| PT      | y_label_FDA |        2019 | lstm       | 432408 |          53 |    0.000123 | 0.000114 |                  0 |
| PT      | y_label_FDA |        2019 | lstm_nopre | 432408 |          53 |    0.000123 | 0.00024  |                  0 |
| PT      | y_label_FDA |        2019 | prr_lo     | 432408 |          53 |    0.000123 | 0.000171 |                  0 |
| PT      | y_label_FDA |        2019 | ror_lo     | 432408 |          53 |    0.000123 | 0.000171 |                  0 |
| PT      | y_label_FDA |        2020 | gbm        | 476214 |          26 |    5.46e-05 | 0.000112 |                  0 |
| PT      | y_label_FDA |        2020 | gbm_no_gnn | 476214 |          26 |    5.46e-05 | 0.000136 |                  0 |
| PT      | y_label_FDA |        2020 | hazard     | 476214 |          26 |    5.46e-05 | 0.000115 |                  0 |
| PT      | y_label_FDA |        2020 | lstm       | 476214 |          26 |    5.46e-05 | 7.25e-05 |                  0 |
| PT      | y_label_FDA |        2020 | lstm_nopre | 476214 |          26 |    5.46e-05 | 8.17e-05 |                  0 |
| PT      | y_label_FDA |        2020 | prr_lo     | 476214 |          26 |    5.46e-05 | 0.000186 |                  0 |
| PT      | y_label_FDA |        2020 | ror_lo     | 476214 |          26 |    5.46e-05 | 0.000185 |                  0 |
| PT      | y_label_FDA |        2021 | gbm        | 513051 |          72 |    0.00014  | 0.000361 |                  0 |
| PT      | y_label_FDA |        2021 | gbm_no_gnn | 513051 |          72 |    0.00014  | 0.000357 |                  0 |
| PT      | y_label_FDA |        2021 | hazard     | 513051 |          72 |    0.00014  | 0.000324 |                  0 |
| PT      | y_label_FDA |        2021 | lstm       | 513051 |          72 |    0.00014  | 0.000117 |                  0 |
| PT      | y_label_FDA |        2021 | lstm_nopre | 513051 |          72 |    0.00014  | 0.000297 |                  0 |
| PT      | y_label_FDA |        2021 | prr_lo     | 513051 |          72 |    0.00014  | 0.000729 |                  0 |
| PT      | y_label_FDA |        2021 | ror_lo     | 513051 |          72 |    0.00014  | 0.00073  |                  0 |
| PT      | y_label_FDA |        2022 | gbm        | 544610 |          54 |    9.92e-05 | 0.000624 |                  0 |
| PT      | y_label_FDA |        2022 | gbm_no_gnn | 544610 |          54 |    9.92e-05 | 0.000461 |                  0 |
| PT      | y_label_FDA |        2022 | hazard     | 544610 |          54 |    9.92e-05 | 0.000672 |                  0 |
| PT      | y_label_FDA |        2022 | lstm       | 544610 |          54 |    9.92e-05 | 0.000173 |                  0 |
| PT      | y_label_FDA |        2022 | lstm_nopre | 544610 |          54 |    9.92e-05 | 0.00218  |                  0 |
| PT      | y_label_FDA |        2022 | prr_lo     | 544610 |          54 |    9.92e-05 | 0.000329 |                  0 |
| PT      | y_label_FDA |        2022 | ror_lo     | 544610 |          54 |    9.92e-05 | 0.000338 |                  0 |
| PT      | y_label_EMA |        2021 | gbm        | 569311 |          10 |    1.76e-05 | 0.000114 |                  0 |
| PT      | y_label_EMA |        2021 | gbm_no_gnn | 569311 |          10 |    1.76e-05 | 9.14e-05 |                  0 |
| PT      | y_label_EMA |        2021 | hazard     | 569311 |          10 |    1.76e-05 | 0.000304 |                  0 |
| PT      | y_label_EMA |        2021 | lstm       | 569311 |          10 |    1.76e-05 | 1.46e-05 |                  0 |
| PT      | y_label_EMA |        2021 | lstm_nopre | 569311 |          10 |    1.76e-05 | 1.74e-05 |                  0 |
| PT      | y_label_EMA |        2021 | prr_lo     | 569311 |          10 |    1.76e-05 | 3.39e-05 |                  0 |
| PT      | y_label_EMA |        2021 | ror_lo     | 569311 |          10 |    1.76e-05 | 3.39e-05 |                  0 |
