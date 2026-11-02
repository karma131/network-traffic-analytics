# CIC-IDS2017 Baseline v1 — Evaluation Report

> Generated: 2026-11-02T21:00:15+00:00
> Profile: `full` · Split: `random_stratified, time_based` · Features: `66`
> Dataset rows loaded: **2,830,540**

## 1. Executive summary

- Primary demo model: **RandomForest**.
- Secondary signal: **IsolationForest**, not a replacement for supervised classification.
- Primary evaluation: recall at an FPR budget, PR-AUC versus prevalence, and per-attack recall.
- Accuracy alone is not used for model selection because class prevalence changes between sample and full data.

## 2. Split summary

| split | part | rows | benign | attack | attack_pct | days |
| --- | --- | --- | --- | --- | --- | --- |
| random_stratified | train | 2264432 | 1818316 | 446116 | 19.7000 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| random_stratified | test | 566108 | 454579 | 111529 | 19.7000 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| time_based | train | 1668475 | 1401969 | 266506 | 15.9700 | 2017-07-03, 2017-07-04, 2017-07-05 |
| time_based | test | 1162065 | 870926 | 291139 | 25.0500 | 2017-07-06, 2017-07-07 |

## 3. Model comparison

| split | task | display_name | threshold | accuracy | precision | recall | f1 | f2 | roc_auc | pr_auc | pr_auc_baseline | fpr | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | baseline | Dummy | 0.5000 | 0.8030 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.1970 | 0.1970 | 0.0000 | 0.0000 |
| random_stratified | supervised | LogisticRegression | 0.8982 | 0.9603 | 0.9559 | 0.8372 | 0.8926 | 0.8586 | 0.9916 | 0.9645 | 0.1970 | 0.0095 | 0.1726 |
| random_stratified | supervised | RandomForest | 0.3207 | 0.9983 | 0.9929 | 0.9983 | 0.9956 | 0.9972 | 0.9999 | 0.9996 | 0.1970 | 0.0017 | 0.1981 |
| random_stratified | unsupervised | IsolationForest | 0.6226 | 0.7962 | 0.1509 | 0.0075 | 0.0142 | 0.0092 | 0.8322 | 0.4486 | 0.1970 | 0.0103 | 0.0097 |
| time_based | baseline | Dummy | 0.5000 | 0.7495 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.2505 | 0.2505 | 0.0000 | 0.0000 |
| time_based | supervised | LogisticRegression | 0.9305 | 0.8100 | 0.9013 | 0.2713 | 0.4170 | 0.3154 | 0.8210 | 0.6205 | 0.2505 | 0.0099 | 0.0754 |
| time_based | supervised | RandomForest | 0.4049 | 0.8189 | 0.9903 | 0.2800 | 0.4365 | 0.3268 | 0.9139 | 0.7555 | 0.2505 | 0.0009 | 0.0708 |
| time_based | unsupervised | IsolationForest | 0.6168 | 0.7248 | 0.0111 | 0.0011 | 0.0020 | 0.0014 | 0.8120 | 0.4460 | 0.2505 | 0.0332 | 0.0252 |

## 4. Per-attack recall

| split | label_raw | n_test | LogisticRegression | RandomForest | IsolationForest |
| --- | --- | --- | --- | --- | --- |
| random_stratified | DoS Hulk | 46407 | 0.7338 | 0.9994 | 0.0011 |
| random_stratified | PortScan | 31624 | 0.9930 | 0.9999 | 0.0007 |
| random_stratified | DDoS | 25586 | 0.9698 | 0.9993 | 0.0000 |
| random_stratified | DoS GoldenEye | 2085 | 0.6576 | 0.9976 | 0.0005 |
| random_stratified | FTP-Patator | 1577 | 0.0025 | 0.9968 | 0.0000 |
| random_stratified | SSH-Patator | 1191 | 0.0000 | 0.9891 | 0.0000 |
| random_stratified | DoS slowloris | 1144 | 0.8619 | 0.9965 | 0.1670 |
| random_stratified | DoS Slowhttptest | 1095 | 0.6813 | 0.9954 | 0.5105 |
| random_stratified | Bot | 382 | 0.0000 | 0.7906 | 0.0000 |
| random_stratified | Web Attack – Brute Force | 291 | 0.0000 | 0.9519 | 0.0000 |
| random_stratified | Web Attack – XSS | 131 | 0.0000 | 0.9542 | 0.0000 |
| random_stratified | Infiltration | 10 | 0.0000 | 0.1000 | 0.7000 |
| random_stratified | Heartbleed | 3 | 0.0000 | 1.0000 | 1.0000 |
| random_stratified | Web Attack – Sql Injection | 3 | 0.0000 | 1.0000 | 0.0000 |
| time_based | PortScan | 158930 | 0.0032 | 0.0009 | 0.0016 |
| time_based | DDoS | 128027 | 0.6130 | 0.6352 | 0.0004 |
| time_based | Bot | 1966 | 0.0000 | 0.0000 | 0.0000 |
| time_based | Web Attack – Brute Force | 1507 | 0.0000 | 0.0173 | 0.0000 |
| time_based | Web Attack – XSS | 652 | 0.0000 | 0.0123 | 0.0000 |
| time_based | Infiltration | 36 | 0.0000 | 0.0000 | 0.7778 |
| time_based | Web Attack – Sql Injection | 21 | 0.0000 | 0.0952 | 0.0000 |

## 5. Error analysis

### By label

| split | label_raw | kind | n_test | LogisticRegression_false_alarm | LogisticRegression_false_alarm_pct | RandomForest_false_alarm | RandomForest_false_alarm_pct | IsolationForest_false_alarm | IsolationForest_false_alarm_pct | LogisticRegression_detected | LogisticRegression_missed | LogisticRegression_recall | RandomForest_detected | RandomForest_missed | RandomForest_recall | IsolationForest_detected | IsolationForest_missed | IsolationForest_recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | BENIGN | benign | 454579 | 4310.0000 | 0.9481 | 794.0000 | 0.1747 | 4677.0000 | 1.0289 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| random_stratified | DoS Hulk | attack | 46407 | n/a | n/a | n/a | n/a | n/a | n/a | 34054.0000 | 12353.0000 | 0.7338 | 46377.0000 | 30.0000 | 0.9994 | 49.0000 | 46358.0000 | 0.0011 |
| random_stratified | PortScan | attack | 31624 | n/a | n/a | n/a | n/a | n/a | n/a | 31403.0000 | 221.0000 | 0.9930 | 31621.0000 | 3.0000 | 0.9999 | 21.0000 | 31603.0000 | 0.0007 |
| random_stratified | DDoS | attack | 25586 | n/a | n/a | n/a | n/a | n/a | n/a | 24813.0000 | 773.0000 | 0.9698 | 25569.0000 | 17.0000 | 0.9993 | 0.0000 | 25586.0000 | 0.0000 |
| random_stratified | DoS GoldenEye | attack | 2085 | n/a | n/a | n/a | n/a | n/a | n/a | 1371.0000 | 714.0000 | 0.6576 | 2080.0000 | 5.0000 | 0.9976 | 1.0000 | 2084.0000 | 0.0005 |
| random_stratified | FTP-Patator | attack | 1577 | n/a | n/a | n/a | n/a | n/a | n/a | 4.0000 | 1573.0000 | 0.0025 | 1572.0000 | 5.0000 | 0.9968 | 0.0000 | 1577.0000 | 0.0000 |
| random_stratified | SSH-Patator | attack | 1191 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 1191.0000 | 0.0000 | 1178.0000 | 13.0000 | 0.9891 | 0.0000 | 1191.0000 | 0.0000 |
| random_stratified | DoS slowloris | attack | 1144 | n/a | n/a | n/a | n/a | n/a | n/a | 986.0000 | 158.0000 | 0.8619 | 1140.0000 | 4.0000 | 0.9965 | 191.0000 | 953.0000 | 0.1670 |
| random_stratified | DoS Slowhttptest | attack | 1095 | n/a | n/a | n/a | n/a | n/a | n/a | 746.0000 | 349.0000 | 0.6813 | 1090.0000 | 5.0000 | 0.9954 | 559.0000 | 536.0000 | 0.5105 |
| random_stratified | Bot | attack | 382 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 382.0000 | 0.0000 | 302.0000 | 80.0000 | 0.7906 | 0.0000 | 382.0000 | 0.0000 |
| random_stratified | Web Attack – Brute Force | attack | 291 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 291.0000 | 0.0000 | 277.0000 | 14.0000 | 0.9519 | 0.0000 | 291.0000 | 0.0000 |
| random_stratified | Web Attack – XSS | attack | 131 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 131.0000 | 0.0000 | 125.0000 | 6.0000 | 0.9542 | 0.0000 | 131.0000 | 0.0000 |
| random_stratified | Infiltration | attack | 10 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 10.0000 | 0.0000 | 1.0000 | 9.0000 | 0.1000 | 7.0000 | 3.0000 | 0.7000 |
| random_stratified | Heartbleed | attack | 3 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 3.0000 | 0.0000 | 3.0000 | 0.0000 | 1.0000 | 3.0000 | 0.0000 | 1.0000 |
| random_stratified | Web Attack – Sql Injection | attack | 3 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 3.0000 | 0.0000 | 3.0000 | 0.0000 | 1.0000 | 0.0000 | 3.0000 | 0.0000 |
| time_based | BENIGN | benign | 870926 | 8652.0000 | 0.9934 | 800.0000 | 0.0919 | 28933.0000 | 3.3221 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| time_based | PortScan | attack | 158930 | n/a | n/a | n/a | n/a | n/a | n/a | 504.0000 | 158426.0000 | 0.0032 | 143.0000 | 158787.0000 | 0.0009 | 249.0000 | 158681.0000 | 0.0016 |
| time_based | DDoS | attack | 128027 | n/a | n/a | n/a | n/a | n/a | n/a | 78480.0000 | 49547.0000 | 0.6130 | 81328.0000 | 46699.0000 | 0.6352 | 47.0000 | 127980.0000 | 0.0004 |
| time_based | Bot | attack | 1966 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 1966.0000 | 0.0000 | 0.0000 | 1966.0000 | 0.0000 | 0.0000 | 1966.0000 | 0.0000 |
| time_based | Web Attack – Brute Force | attack | 1507 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 1507.0000 | 0.0000 | 26.0000 | 1481.0000 | 0.0173 | 0.0000 | 1507.0000 | 0.0000 |
| time_based | Web Attack – XSS | attack | 652 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 652.0000 | 0.0000 | 8.0000 | 644.0000 | 0.0123 | 0.0000 | 652.0000 | 0.0000 |
| time_based | Infiltration | attack | 36 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 36.0000 | 0.0000 | 0.0000 | 36.0000 | 0.0000 | 28.0000 | 8.0000 | 0.7778 |
| time_based | Web Attack – Sql Injection | attack | 21 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 21.0000 | 0.0000 | 2.0000 | 19.0000 | 0.0952 | 0.0000 | 21.0000 | 0.0000 |

### By protocol

| split | model | protocol | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | HOPOPT/unknown | 334 | 331 | 3 | 0 | 0 | 3 | 331 | 0.0000 | 0.0000 | n/a | 0.0000 |
| random_stratified | LogisticRegression | TCP | 365723 | 254197 | 111526 | 93377 | 4238 | 18149 | 249959 | 0.8373 | 0.0167 | 0.9566 | 0.2669 |
| random_stratified | LogisticRegression | UDP | 200051 | 200051 | 0 | 0 | 72 | 0 | 199979 | n/a | 0.0004 | 0.0000 | 0.0004 |
| random_stratified | RandomForest | HOPOPT/unknown | 334 | 331 | 3 | 0 | 2 | 3 | 329 | 0.0000 | 0.0060 | 0.0000 | 0.0060 |
| random_stratified | RandomForest | TCP | 365723 | 254197 | 111526 | 111338 | 792 | 188 | 253405 | 0.9983 | 0.0031 | 0.9929 | 0.3066 |
| random_stratified | RandomForest | UDP | 200051 | 200051 | 0 | 0 | 0 | 0 | 200051 | n/a | 0.0000 | n/a | 0.0000 |
| random_stratified | IsolationForest | HOPOPT/unknown | 334 | 331 | 3 | 2 | 234 | 1 | 97 | 0.6667 | 0.7069 | 0.0085 | 0.7066 |
| random_stratified | IsolationForest | TCP | 365723 | 254197 | 111526 | 829 | 4368 | 110697 | 249829 | 0.0074 | 0.0172 | 0.1595 | 0.0142 |
| random_stratified | IsolationForest | UDP | 200051 | 200051 | 0 | 0 | 75 | 0 | 199976 | n/a | 0.0004 | 0.0000 | 0.0004 |
| time_based | LogisticRegression | HOPOPT/unknown | 733 | 727 | 6 | 0 | 0 | 6 | 727 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | LogisticRegression | TCP | 788752 | 497620 | 291132 | 78984 | 8635 | 212148 | 488985 | 0.2713 | 0.0174 | 0.9014 | 0.1111 |
| time_based | LogisticRegression | UDP | 372580 | 372579 | 1 | 0 | 17 | 1 | 372562 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| time_based | RandomForest | HOPOPT/unknown | 733 | 727 | 6 | 0 | 0 | 6 | 727 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | RandomForest | TCP | 788752 | 497620 | 291132 | 81507 | 800 | 209625 | 496820 | 0.2800 | 0.0016 | 0.9903 | 0.1044 |
| time_based | RandomForest | UDP | 372580 | 372579 | 1 | 0 | 0 | 1 | 372579 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | IsolationForest | HOPOPT/unknown | 733 | 727 | 6 | 5 | 494 | 1 | 233 | 0.8333 | 0.6795 | 0.0100 | 0.6808 |
| time_based | IsolationForest | TCP | 788752 | 497620 | 291132 | 319 | 28267 | 290813 | 469353 | 0.0011 | 0.0568 | 0.0112 | 0.0362 |
| time_based | IsolationForest | UDP | 372580 | 372579 | 1 | 0 | 172 | 1 | 372407 | 0.0000 | 0.0005 | 0.0000 | 0.0005 |

### By capture day

| split | model | capture_day | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | 2017-07-03 | 105592 | 105592 | 0 | 0 | 916 | 0 | 104676 | n/a | 0.0087 | 0.0000 | 0.0087 |
| random_stratified | LogisticRegression | 2017-07-04 | 89233 | 86465 | 2768 | 4 | 887 | 2764 | 85578 | 0.0014 | 0.0103 | 0.0045 | 0.0100 |
| random_stratified | LogisticRegression | 2017-07-05 | 138818 | 88084 | 50734 | 37157 | 1091 | 13577 | 86993 | 0.7324 | 0.0124 | 0.9715 | 0.2755 |
| random_stratified | LogisticRegression | 2017-07-06 | 91788 | 91353 | 435 | 0 | 832 | 435 | 90521 | 0.0000 | 0.0091 | 0.0000 | 0.0091 |
| random_stratified | LogisticRegression | 2017-07-07 | 140677 | 83085 | 57592 | 56216 | 584 | 1376 | 82501 | 0.9761 | 0.0070 | 0.9897 | 0.4038 |
| random_stratified | RandomForest | 2017-07-03 | 105592 | 105592 | 0 | 0 | 110 | 0 | 105482 | n/a | 0.0010 | 0.0000 | 0.0010 |
| random_stratified | RandomForest | 2017-07-04 | 89233 | 86465 | 2768 | 2750 | 68 | 18 | 86397 | 0.9935 | 0.0008 | 0.9759 | 0.0316 |
| random_stratified | RandomForest | 2017-07-05 | 138818 | 88084 | 50734 | 50690 | 123 | 44 | 87961 | 0.9991 | 0.0014 | 0.9976 | 0.3660 |
| random_stratified | RandomForest | 2017-07-06 | 91788 | 91353 | 435 | 406 | 293 | 29 | 91060 | 0.9333 | 0.0032 | 0.5808 | 0.0076 |
| random_stratified | RandomForest | 2017-07-07 | 140677 | 83085 | 57592 | 57492 | 200 | 100 | 82885 | 0.9983 | 0.0024 | 0.9965 | 0.4101 |
| random_stratified | IsolationForest | 2017-07-03 | 105592 | 105592 | 0 | 0 | 561 | 0 | 105031 | n/a | 0.0053 | 0.0000 | 0.0053 |
| random_stratified | IsolationForest | 2017-07-04 | 89233 | 86465 | 2768 | 0 | 468 | 2768 | 85997 | 0.0000 | 0.0054 | 0.0000 | 0.0052 |
| random_stratified | IsolationForest | 2017-07-05 | 138818 | 88084 | 50734 | 803 | 564 | 49931 | 87520 | 0.0158 | 0.0064 | 0.5874 | 0.0098 |
| random_stratified | IsolationForest | 2017-07-06 | 91788 | 91353 | 435 | 7 | 452 | 428 | 90901 | 0.0161 | 0.0049 | 0.0153 | 0.0050 |
| random_stratified | IsolationForest | 2017-07-07 | 140677 | 83085 | 57592 | 21 | 2632 | 57571 | 80453 | 0.0004 | 0.0317 | 0.0079 | 0.0189 |
| time_based | LogisticRegression | 2017-07-06 | 458825 | 456609 | 2216 | 0 | 3167 | 2216 | 453442 | 0.0000 | 0.0069 | 0.0000 | 0.0069 |
| time_based | LogisticRegression | 2017-07-07 | 703240 | 414317 | 288923 | 78984 | 5485 | 209939 | 408832 | 0.2734 | 0.0132 | 0.9351 | 0.1201 |
| time_based | RandomForest | 2017-07-06 | 458825 | 456609 | 2216 | 36 | 501 | 2180 | 456108 | 0.0162 | 0.0011 | 0.0670 | 0.0012 |
| time_based | RandomForest | 2017-07-07 | 703240 | 414317 | 288923 | 81471 | 299 | 207452 | 414018 | 0.2820 | 0.0007 | 0.9963 | 0.1163 |
| time_based | IsolationForest | 2017-07-06 | 458825 | 456609 | 2216 | 28 | 4296 | 2188 | 452313 | 0.0126 | 0.0094 | 0.0065 | 0.0094 |
| time_based | IsolationForest | 2017-07-07 | 703240 | 414317 | 288923 | 296 | 24637 | 288627 | 389680 | 0.0010 | 0.0595 | 0.0119 | 0.0355 |

### By hour

| split | model | hour | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | 10 | 113284 | 66275 | 47009 | 34240 | 916 | 12769 | 65359 | 0.7284 | 0.0138 | 0.9739 | 0.3103 |
| random_stratified | LogisticRegression | 11 | 63173 | 59032 | 4141 | 2364 | 550 | 1777 | 58482 | 0.5709 | 0.0093 | 0.8113 | 0.0461 |
| random_stratified | LogisticRegression | 12 | 26675 | 26631 | 44 | 0 | 263 | 44 | 26368 | 0.0000 | 0.0099 | 0.0000 | 0.0099 |
| random_stratified | LogisticRegression | 13 | 47388 | 47356 | 32 | 14 | 374 | 18 | 46982 | 0.4375 | 0.0079 | 0.0361 | 0.0082 |
| random_stratified | LogisticRegression | 14 | 86390 | 57884 | 28506 | 27333 | 686 | 1173 | 57198 | 0.9589 | 0.0119 | 0.9755 | 0.3243 |
| random_stratified | LogisticRegression | 15 | 79369 | 70234 | 9135 | 8788 | 575 | 347 | 69659 | 0.9620 | 0.0082 | 0.9386 | 0.1180 |
| random_stratified | LogisticRegression | 16 | 78669 | 57928 | 20741 | 20081 | 429 | 660 | 57499 | 0.9682 | 0.0074 | 0.9791 | 0.2607 |
| random_stratified | LogisticRegression | 17 | 1862 | 1862 | 0 | 0 | 32 | 0 | 1830 | n/a | 0.0172 | 0.0000 | 0.0172 |
| random_stratified | LogisticRegression | 8 | 3366 | 3366 | 0 | 0 | 49 | 0 | 3317 | n/a | 0.0146 | 0.0000 | 0.0146 |
| random_stratified | LogisticRegression | 9 | 65932 | 64011 | 1921 | 557 | 436 | 1364 | 63575 | 0.2900 | 0.0068 | 0.5609 | 0.0151 |
| random_stratified | RandomForest | 10 | 113284 | 66275 | 47009 | 46918 | 80 | 91 | 66195 | 0.9981 | 0.0012 | 0.9983 | 0.4149 |
| random_stratified | RandomForest | 11 | 63173 | 59032 | 4141 | 4110 | 65 | 31 | 58967 | 0.9925 | 0.0011 | 0.9844 | 0.0661 |
| random_stratified | RandomForest | 12 | 26675 | 26631 | 44 | 35 | 29 | 9 | 26602 | 0.7955 | 0.0011 | 0.5469 | 0.0024 |
| random_stratified | RandomForest | 13 | 47388 | 47356 | 32 | 32 | 93 | 0 | 47263 | 1.0000 | 0.0020 | 0.2560 | 0.0026 |
| random_stratified | RandomForest | 14 | 86390 | 57884 | 28506 | 28493 | 277 | 13 | 57607 | 0.9995 | 0.0048 | 0.9904 | 0.3330 |
| random_stratified | RandomForest | 15 | 79369 | 70234 | 9135 | 9120 | 134 | 15 | 70100 | 0.9984 | 0.0019 | 0.9855 | 0.1166 |
| random_stratified | RandomForest | 16 | 78669 | 57928 | 20741 | 20727 | 51 | 14 | 57877 | 0.9993 | 0.0009 | 0.9975 | 0.2641 |
| random_stratified | RandomForest | 17 | 1862 | 1862 | 0 | 0 | 2 | 0 | 1860 | n/a | 0.0011 | 0.0000 | 0.0011 |
| random_stratified | RandomForest | 8 | 3366 | 3366 | 0 | 0 | 6 | 0 | 3360 | n/a | 0.0018 | 0.0000 | 0.0018 |
| random_stratified | RandomForest | 9 | 65932 | 64011 | 1921 | 1903 | 57 | 18 | 63954 | 0.9906 | 0.0009 | 0.9709 | 0.0297 |
| random_stratified | IsolationForest | 10 | 113284 | 66275 | 47009 | 681 | 492 | 46328 | 65783 | 0.0145 | 0.0074 | 0.5806 | 0.0104 |
| random_stratified | IsolationForest | 11 | 63173 | 59032 | 4141 | 17 | 227 | 4124 | 58805 | 0.0041 | 0.0038 | 0.0697 | 0.0039 |
| random_stratified | IsolationForest | 12 | 26675 | 26631 | 44 | 0 | 141 | 44 | 26490 | 0.0000 | 0.0053 | 0.0000 | 0.0053 |
| random_stratified | IsolationForest | 13 | 47388 | 47356 | 32 | 0 | 220 | 32 | 47136 | 0.0000 | 0.0046 | 0.0000 | 0.0046 |
| random_stratified | IsolationForest | 14 | 86390 | 57884 | 28506 | 22 | 314 | 28484 | 57570 | 0.0008 | 0.0054 | 0.0655 | 0.0039 |
| random_stratified | IsolationForest | 15 | 79369 | 70234 | 9135 | 9 | 697 | 9126 | 69537 | 0.0010 | 0.0099 | 0.0127 | 0.0089 |
| random_stratified | IsolationForest | 16 | 78669 | 57928 | 20741 | 0 | 2132 | 20741 | 55796 | 0.0000 | 0.0368 | 0.0000 | 0.0271 |
| random_stratified | IsolationForest | 17 | 1862 | 1862 | 0 | 0 | 6 | 0 | 1856 | n/a | 0.0032 | 0.0000 | 0.0032 |
| random_stratified | IsolationForest | 8 | 3366 | 3366 | 0 | 0 | 40 | 0 | 3326 | n/a | 0.0119 | 0.0000 | 0.0119 |
| random_stratified | IsolationForest | 9 | 65932 | 64011 | 1921 | 102 | 408 | 1819 | 63603 | 0.0531 | 0.0064 | 0.2000 | 0.0077 |
| time_based | LogisticRegression | 10 | 117388 | 115260 | 2128 | 0 | 590 | 2128 | 114670 | 0.0000 | 0.0051 | 0.0000 | 0.0050 |
| time_based | LogisticRegression | 11 | 98099 | 97835 | 264 | 0 | 786 | 264 | 97049 | 0.0000 | 0.0080 | 0.0000 | 0.0080 |
| time_based | LogisticRegression | 12 | 33600 | 33348 | 252 | 0 | 217 | 252 | 33131 | 0.0000 | 0.0065 | 0.0000 | 0.0065 |
| time_based | LogisticRegression | 13 | 93141 | 92956 | 185 | 0 | 560 | 185 | 92396 | 0.0000 | 0.0060 | 0.0000 | 0.0060 |
| time_based | LogisticRegression | 14 | 249280 | 110582 | 138698 | 375 | 796 | 138323 | 109786 | 0.0027 | 0.0072 | 0.3202 | 0.0047 |
| time_based | LogisticRegression | 15 | 233714 | 189766 | 43948 | 15919 | 1775 | 28029 | 187991 | 0.3622 | 0.0094 | 0.8997 | 0.0757 |
| time_based | LogisticRegression | 16 | 220515 | 116353 | 104162 | 62690 | 3330 | 41472 | 113023 | 0.6019 | 0.0286 | 0.9496 | 0.2994 |
| time_based | LogisticRegression | 17 | 4019 | 4019 | 0 | 0 | 29 | 0 | 3990 | n/a | 0.0072 | 0.0000 | 0.0072 |
| time_based | LogisticRegression | 8 | 8 | 8 | 0 | 0 | 0 | 0 | 8 | n/a | 0.0000 | n/a | 0.0000 |
| time_based | LogisticRegression | 9 | 112301 | 110799 | 1502 | 0 | 569 | 1502 | 110230 | 0.0000 | 0.0051 | 0.0000 | 0.0051 |
| time_based | RandomForest | 10 | 117388 | 115260 | 2128 | 11 | 56 | 2117 | 115204 | 0.0052 | 0.0005 | 0.1642 | 0.0006 |
| time_based | RandomForest | 11 | 98099 | 97835 | 264 | 0 | 114 | 264 | 97721 | 0.0000 | 0.0012 | 0.0000 | 0.0012 |
| time_based | RandomForest | 12 | 33600 | 33348 | 252 | 0 | 40 | 252 | 33308 | 0.0000 | 0.0012 | 0.0000 | 0.0012 |
| time_based | RandomForest | 13 | 93141 | 92956 | 185 | 1 | 108 | 184 | 92848 | 0.0054 | 0.0012 | 0.0092 | 0.0012 |
| time_based | RandomForest | 14 | 249280 | 110582 | 138698 | 50 | 104 | 138648 | 110478 | 0.0004 | 0.0009 | 0.3247 | 0.0006 |
| time_based | RandomForest | 15 | 233714 | 189766 | 43948 | 16372 | 171 | 27576 | 189595 | 0.3725 | 0.0009 | 0.9897 | 0.0708 |
| time_based | RandomForest | 16 | 220515 | 116353 | 104162 | 65048 | 119 | 39114 | 116234 | 0.6245 | 0.0010 | 0.9982 | 0.2955 |
| time_based | RandomForest | 17 | 4019 | 4019 | 0 | 0 | 10 | 0 | 4009 | n/a | 0.0025 | 0.0000 | 0.0025 |
| time_based | RandomForest | 8 | 8 | 8 | 0 | 0 | 0 | 0 | 8 | n/a | 0.0000 | n/a | 0.0000 |
| time_based | RandomForest | 9 | 112301 | 110799 | 1502 | 25 | 78 | 1477 | 110721 | 0.0166 | 0.0007 | 0.2427 | 0.0009 |
| time_based | IsolationForest | 10 | 117388 | 115260 | 2128 | 0 | 1122 | 2128 | 114138 | 0.0000 | 0.0097 | 0.0000 | 0.0096 |
| time_based | IsolationForest | 11 | 98099 | 97835 | 264 | 0 | 903 | 264 | 96932 | 0.0000 | 0.0092 | 0.0000 | 0.0092 |
| time_based | IsolationForest | 12 | 33600 | 33348 | 252 | 0 | 490 | 252 | 32858 | 0.0000 | 0.0147 | 0.0000 | 0.0146 |
| time_based | IsolationForest | 13 | 93141 | 92956 | 185 | 0 | 983 | 185 | 91973 | 0.0000 | 0.0106 | 0.0000 | 0.0106 |
| time_based | IsolationForest | 14 | 249280 | 110582 | 138698 | 257 | 1201 | 138441 | 109381 | 0.0019 | 0.0109 | 0.1763 | 0.0058 |
| time_based | IsolationForest | 15 | 233714 | 189766 | 43948 | 20 | 5206 | 43928 | 184560 | 0.0005 | 0.0274 | 0.0038 | 0.0224 |
| time_based | IsolationForest | 16 | 220515 | 116353 | 104162 | 47 | 17826 | 104115 | 98527 | 0.0005 | 0.1532 | 0.0026 | 0.0811 |
| time_based | IsolationForest | 17 | 4019 | 4019 | 0 | 0 | 57 | 0 | 3962 | n/a | 0.0142 | 0.0000 | 0.0142 |
| time_based | IsolationForest | 8 | 8 | 8 | 0 | 0 | 3 | 0 | 5 | n/a | 0.3750 | 0.0000 | 0.3750 |
| time_based | IsolationForest | 9 | 112301 | 110799 | 1502 | 0 | 1142 | 1502 | 109657 | 0.0000 | 0.0103 | 0.0000 | 0.0102 |

## 6. IsolationForest operating points

| split | target_fpr | threshold | actual_fpr | recall | precision | f1 | alert_rate | tp | fp | fn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | 0.0100 | 0.6226 | 0.0103 | 0.0075 | 0.1509 | 0.0142 | 0.0097 | 831 | 4677 | 110698 |
| random_stratified | 0.0500 | 0.5738 | 0.0510 | 0.3489 | 0.6268 | 0.4483 | 0.1097 | 38918 | 23171 | 72611 |
| random_stratified | 0.1000 | 0.5410 | 0.0951 | 0.3821 | 0.4964 | 0.4318 | 0.1516 | 42610 | 43235 | 68919 |
| time_based | 0.0100 | 0.6168 | 0.0332 | 0.0011 | 0.0111 | 0.0020 | 0.0252 | 324 | 28933 | 290815 |
| time_based | 0.0500 | 0.5702 | 0.0784 | 0.1711 | 0.4218 | 0.2435 | 0.1016 | 49818 | 68299 | 241321 |
| time_based | 0.1000 | 0.5428 | 0.1199 | 0.3738 | 0.5103 | 0.4315 | 0.1835 | 108835 | 104434 | 182304 |

## 7. Feature importance

| feature | importance | share | cumulative_share |
| --- | --- | --- | --- |
| average_packet_size | 0.0603 | 0.0603 | 0.0603 |
| packet_length_variance | 0.0560 | 0.0560 | 0.1163 |
| packet_length_std | 0.0558 | 0.0558 | 0.1721 |
| init_win_bytes_forward | 0.0442 | 0.0442 | 0.2163 |
| bwd_packet_length_std | 0.0412 | 0.0412 | 0.2576 |
| bwd_packet_length_min | 0.0410 | 0.0410 | 0.2986 |
| max_packet_length | 0.0394 | 0.0394 | 0.3380 |
| init_win_bytes_backward | 0.0374 | 0.0374 | 0.3754 |
| min_packet_length | 0.0364 | 0.0364 | 0.4118 |
| fwd_packet_length_min | 0.0350 | 0.0350 | 0.4468 |
| avg_bwd_segment_size | 0.0318 | 0.0318 | 0.4786 |
| packet_length_mean | 0.0317 | 0.0317 | 0.5103 |
| fwd_packet_length_mean | 0.0304 | 0.0304 | 0.5407 |
| fwd_packet_length_max | 0.0300 | 0.0300 | 0.5707 |
| fwd_header_length | 0.0290 | 0.0290 | 0.5997 |
| subflow_fwd_bytes | 0.0284 | 0.0284 | 0.6281 |
| avg_fwd_segment_size | 0.0282 | 0.0282 | 0.6563 |
| total_length_of_fwd_packets | 0.0237 | 0.0237 | 0.6801 |
| bwd_header_length | 0.0234 | 0.0234 | 0.7034 |
| bwd_packet_length_mean | 0.0225 | 0.0225 | 0.7259 |

The feature importance method is RandomForest Gini importance; it is not causal attribution.

## 8. Artifacts

- `predictions.csv.gz` — per-flow prediction, attack probability, anomaly score and severity.
- `dashboard.json` — KPI cards, breakdowns, histograms and top alerts.
- `feature_importance.json` — global importance by feature/group.
- `alerts.csv` — flagged flows for dashboard drill-down.
- `demo_model.json` — primary/anomaly model, thresholds and severity rules.
- `*.joblib` — fitted preprocessing + model artifacts.

## 9. Interpretation and limitations

- Time-based recall measures generalization to attack families not represented in training.
- UDP recall may be `n/a` when the test partition has no UDP attacks; this is a data-coverage limitation.
- IsolationForest is a secondary anomaly signal; its operating point must be read with actual FPR and alert rate.
- For deployment, calibrate probabilities and validate on traffic from the target environment.
