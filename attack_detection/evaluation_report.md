# CIC-IDS2017 Model Comparison — Evaluation Report

> Generated: 2026-11-08T08:00:24+00:00
> Profile: `full` · Split: `random_stratified, time_based` · Features: `66`
> Dataset rows loaded: **2,234,367**

## Evaluation protocol

- Models: LogisticRegression, RandomForest, LightGBM, XGBoost, CatBoost; IsolationForest is anomaly baseline.
- Cross-day validation uses the final 20% of each training day with a 5-minute gap before validation.
- Thresholds are calibrated on benign validation scores at target FPR 2%, 1%, 0.5%, and 0.1%; the strictest target meeting validation recall >=70% is selected.
- The fitted model and selected threshold are frozen before test scoring. Test is not used for calibration or threshold search.
- Validation recall target does not guarantee the same recall on unseen test attacks; report test metrics as measured.

## Test metrics at frozen threshold

| split | display_name | threshold | validation_target_fpr | validation_fpr | validation_recall | validation_target_met | recall | fpr | precision | pr_auc | fit_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | Dummy | 0.5000 | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.1511 | n/a |
| random_stratified | CatBoost | 0.6248 | 0.0010 | 0.0010 | 0.9988 | True | 0.9985 | 0.0010 | 0.9944 | 0.9997 | 68.0000 |
| random_stratified | LightGBM | 0.4880 | 0.0010 | 0.0010 | 0.9990 | True | 0.9986 | 0.0010 | 0.9944 | 0.9998 | 39.4000 |
| random_stratified | LogisticRegression | 0.9898 | 0.0010 | 0.0010 | 0.7042 | True | 0.7031 | 0.0012 | 0.9909 | 0.9718 | 61.9000 |
| random_stratified | RandomForest | 0.3879 | 0.0010 | 0.0010 | 0.9967 | True | 0.9965 | 0.0010 | 0.9946 | 0.9998 | 329.7000 |
| random_stratified | XGBoost | 0.4441 | 0.0010 | 0.0010 | 0.9990 | True | 0.9986 | 0.0010 | 0.9945 | 0.9998 | 46.5000 |
| random_stratified | IsolationForest | 0.6226 | n/a | n/a | n/a | n/a | 0.0125 | 0.0093 | 0.1933 | 0.4917 | 21.4000 |
| time_based | Dummy | 0.5000 | n/a | n/a | n/a | n/a | 0.0000 | 0.0000 | 0.0000 | 0.1645 | n/a |
| time_based | CatBoost | 0.0093 | 0.0200 | 0.0200 | 0.6364 | False | 0.6429 | 0.0171 | 0.8808 | 0.9249 | 66.6000 |
| time_based | LightGBM | 0.0002 | 0.0200 | 0.0200 | 0.7273 | True | 0.7209 | 0.0386 | 0.7863 | 0.8892 | 41.4000 |
| time_based | LogisticRegression | 0.5467 | 0.0200 | 0.0200 | 0.0000 | False | 0.6141 | 0.0192 | 0.8631 | 0.7863 | 57.9000 |
| time_based | RandomForest | 0.0133 | 0.0200 | 0.0200 | 0.3636 | False | 0.8729 | 0.0486 | 0.7796 | 0.8972 | 315.0000 |
| time_based | XGBoost | 0.0005 | 0.0200 | 0.0200 | 0.7273 | True | 0.7458 | 0.0394 | 0.7886 | 0.9004 | 47.9000 |
| time_based | IsolationForest | 0.6106 | n/a | n/a | n/a | n/a | 0.0021 | 0.0425 | 0.0095 | 0.4161 | 14.3000 |

## Per-attack recall

| split | label_raw | n_test | LogisticRegression | RandomForest | LightGBM | XGBoost | CatBoost | IsolationForest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | DoS Hulk | 35095 | 0.7591 | 0.9981 | 1.0000 | 1.0000 | 0.9999 | 0.0025 |
| random_stratified | DDoS | 25894 | 0.7893 | 0.9996 | 0.9998 | 0.9998 | 0.9997 | 0.0000 |
| random_stratified | DoS GoldenEye | 2145 | 0.1119 | 0.9977 | 0.9995 | 0.9995 | 0.9995 | 0.0000 |
| random_stratified | FTP-Patator | 1149 | 0.0000 | 0.9991 | 0.9991 | 0.9991 | 0.9991 | 0.0000 |
| random_stratified | DoS Slowhttptest | 1088 | 0.0910 | 0.9963 | 0.9972 | 0.9963 | 0.9972 | 0.5083 |
| random_stratified | DoS slowloris | 1065 | 0.4911 | 0.9962 | 0.9962 | 0.9962 | 0.9972 | 0.1775 |
| random_stratified | SSH-Patator | 653 | 0.0000 | 0.9908 | 0.9969 | 0.9985 | 0.9923 | 0.0000 |
| random_stratified | PortScan | 445 | 0.1461 | 0.9730 | 0.9753 | 0.9798 | 0.9865 | 0.0270 |
| random_stratified | Bot | 295 | 0.0000 | 0.7559 | 0.8983 | 0.8814 | 0.8915 | 0.0000 |
| random_stratified | Web Attack – Brute Force | 284 | 0.0000 | 0.9472 | 0.9930 | 0.9859 | 0.9859 | 0.0000 |
| random_stratified | Web Attack – XSS | 136 | 0.0000 | 0.9118 | 0.9338 | 0.9485 | 0.9412 | 0.0000 |
| random_stratified | Infiltration | 27 | 0.0000 | 0.0370 | 0.0370 | 0.0370 | 0.0370 | 0.4074 |
| random_stratified | Web Attack – Sql Injection | 6 | 0.0000 | 0.1667 | 0.6667 | 0.6667 | 0.8333 | 0.0000 |
| time_based | DDoS | 128016 | 0.6333 | 0.8813 | 0.7282 | 0.7511 | 0.6483 | 0.0000 |
| time_based | PortScan | 1958 | 0.4811 | 0.8641 | 0.5107 | 0.7104 | 0.4101 | 0.1272 |
| time_based | Web Attack – Brute Force | 1470 | 0.0014 | 0.9646 | 0.9680 | 0.9694 | 0.9687 | 0.0000 |
| time_based | Bot | 1441 | 0.0014 | 0.0000 | 0.0007 | 0.0000 | 0.0000 | 0.0000 |
| time_based | Web Attack – XSS | 652 | 0.0077 | 0.9847 | 0.9739 | 0.9801 | 0.9893 | 0.0000 |
| time_based | Infiltration | 36 | 0.0000 | 0.8611 | 0.1944 | 0.0278 | 0.0556 | 0.7500 |
| time_based | Web Attack – Sql Injection | 21 | 0.3333 | 0.8571 | 1.0000 | 1.0000 | 1.0000 | 0.0000 |

## Anomaly operating points

| target_fpr | threshold | actual_fpr | recall | precision | f1 | alert_rate | tp | fp | fn | evaluation_set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.0100 | 0.6226 | 0.0100 | 0.0129 | 0.1860 | 0.0241 | 0.0104 | 865 | 3786 | 66191 | validation |
| 0.0500 | 0.5698 | 0.0500 | 0.3196 | 0.5310 | 0.3990 | 0.0906 | 21428 | 18929 | 45628 | validation |
| 0.1000 | 0.5422 | 0.1000 | 0.6372 | 0.5302 | 0.5788 | 0.1808 | 42727 | 37858 | 24329 | validation |
| 0.0100 | 0.6106 | 0.0100 | 1.0000 | 0.0040 | 0.0080 | 0.0100 | 11 | 2736 | 0 | validation |
| 0.0500 | 0.5620 | 0.0500 | 1.0000 | 0.0008 | 0.0016 | 0.0500 | 11 | 13680 | 0 | validation |
| 0.1000 | 0.5406 | 0.1000 | 1.0000 | 0.0004 | 0.0008 | 0.1000 | 11 | 27359 | 0 | validation |
