# CIC-IDS2017 Baseline v1 — Evaluation Report

> Generated: 2026-11-06T08:29:34+00:00
> Profile: `full` · Split: `random_stratified, time_based` · Features: `66`
> Dataset rows loaded: **2,234,367**

## 1. Executive summary

- Primary demo model: **RandomForest**.
- Secondary signal: **IsolationForest**, not a replacement for supervised classification.
- Primary evaluation: recall at an FPR budget, PR-AUC versus prevalence, and per-attack recall.
- Accuracy alone is not used for model selection because class prevalence changes between sample and full data.

## 2. Split summary

| split | part | rows | benign | attack | attack_pct | days |
| --- | --- | --- | --- | --- | --- | --- |
| random_stratified | train | 1787493 | 1518289 | 269204 | 15.0600 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| random_stratified | test | 446874 | 379573 | 67301 | 15.0600 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| time_based | train | 1664684 | 1406154 | 258530 | 15.5300 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| time_based | test | 525007 | 453756 | 71251 | 13.5700 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |

## 3. Model comparison

| split | task | display_name | threshold | accuracy | precision | recall | f1 | f2 | roc_auc | pr_auc | pr_auc_baseline | fpr | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | baseline | Dummy | 0.5000 | 0.8494 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.1506 | 0.1506 | 0.0000 | 0.0000 |
| random_stratified | supervised | LogisticRegression | 0.8346 | 0.9792 | 0.9385 | 0.9222 | 0.9303 | 0.9254 | 0.9954 | 0.9732 | 0.1506 | 0.0107 | 0.1480 |
| random_stratified | supervised | RandomForest | 0.0467 | 0.9926 | 0.9532 | 0.9997 | 0.9759 | 0.9900 | 1.0000 | 0.9999 | 0.1506 | 0.0087 | 0.1579 |
| random_stratified | unsupervised | IsolationForest | 0.6213 | 0.8457 | 0.2505 | 0.0123 | 0.0234 | 0.0152 | 0.9159 | 0.5132 | 0.1506 | 0.0065 | 0.0074 |
| time_based | baseline | Dummy | 0.5000 | 0.8643 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.5000 | 0.1357 | 0.1357 | 0.0000 | 0.0000 |
| time_based | supervised | LogisticRegression | 0.7652 | 0.9659 | 0.9408 | 0.7990 | 0.8642 | 0.8239 | 0.9854 | 0.9311 | 0.1357 | 0.0079 | 0.1153 |
| time_based | supervised | RandomForest | 0.3785 | 0.9865 | 0.9380 | 0.9639 | 0.9508 | 0.9586 | 0.9985 | 0.9927 | 0.1357 | 0.0100 | 0.1395 |
| time_based | unsupervised | IsolationForest | 0.6108 | 0.8244 | 0.0590 | 0.0197 | 0.0295 | 0.0227 | 0.8604 | 0.3370 | 0.1357 | 0.0492 | 0.0452 |

## 4. Per-attack recall

| split | label_raw | n_test | LogisticRegression | RandomForest | IsolationForest |
| --- | --- | --- | --- | --- | --- |
| random_stratified | DoS Hulk | 34775 | 0.9495 | 0.9999 | 0.0018 |
| random_stratified | DDoS | 25491 | 0.9902 | 0.9999 | 0.0000 |
| random_stratified | DoS GoldenEye | 2055 | 0.7221 | 1.0000 | 0.0005 |
| random_stratified | FTP-Patator | 1129 | 0.4083 | 0.9991 | 0.0000 |
| random_stratified | DoS slowloris | 1057 | 0.8647 | 0.9991 | 0.2025 |
| random_stratified | DoS Slowhttptest | 1041 | 0.7858 | 0.9990 | 0.5168 |
| random_stratified | SSH-Patator | 669 | 0.0209 | 1.0000 | 0.0000 |
| random_stratified | PortScan | 383 | 0.2977 | 0.9948 | 0.0104 |
| random_stratified | Web Attack – Brute Force | 284 | 0.0000 | 0.9930 | 0.0000 |
| random_stratified | Bot | 271 | 0.0000 | 0.9779 | 0.0000 |
| random_stratified | Web Attack – XSS | 132 | 0.0000 | 0.9848 | 0.0000 |
| random_stratified | Infiltration | 6 | 0.0000 | 1.0000 | 1.0000 |
| random_stratified | Web Attack – Sql Injection | 5 | 0.0000 | 0.8000 | 0.0000 |
| random_stratified | Heartbleed | 3 | 0.0000 | 1.0000 | 1.0000 |
| time_based | DoS Hulk | 39333 | 0.7227 | 0.9532 | 0.0107 |
| time_based | DDoS | 25716 | 0.9851 | 0.9976 | 0.0000 |
| time_based | FTP-Patator | 1383 | 0.5336 | 0.9957 | 0.0000 |
| time_based | DoS Slowhttptest | 1200 | 0.8942 | 0.9117 | 0.7483 |
| time_based | DoS slowloris | 1024 | 0.7070 | 0.8916 | 0.0693 |
| time_based | SSH-Patator | 758 | 0.0462 | 0.9327 | 0.0000 |
| time_based | DoS GoldenEye | 674 | 0.7641 | 1.0000 | 0.0000 |
| time_based | Bot | 344 | 0.0000 | 0.1279 | 0.0000 |
| time_based | Web Attack – Brute Force | 333 | 0.0000 | 0.9730 | 0.0000 |
| time_based | PortScan | 326 | 0.2761 | 0.8160 | 0.0153 |
| time_based | Web Attack – XSS | 146 | 0.0000 | 0.9178 | 0.0000 |
| time_based | Infiltration | 8 | 0.0000 | 0.0000 | 0.7500 |
| time_based | Web Attack – Sql Injection | 4 | 0.0000 | 0.7500 | 0.0000 |
| time_based | Heartbleed | 2 | 0.0000 | 1.0000 | 1.0000 |

## 5. Error analysis

### By label

| split | label_raw | kind | n_test | LogisticRegression_false_alarm | LogisticRegression_false_alarm_pct | RandomForest_false_alarm | RandomForest_false_alarm_pct | IsolationForest_false_alarm | IsolationForest_false_alarm_pct | LogisticRegression_detected | LogisticRegression_missed | LogisticRegression_recall | RandomForest_detected | RandomForest_missed | RandomForest_recall | IsolationForest_detected | IsolationForest_missed | IsolationForest_recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | BENIGN | benign | 379573 | 4069.0000 | 1.0720 | 3300.0000 | 0.8694 | 2474.0000 | 0.6518 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| random_stratified | DoS Hulk | attack | 34775 | n/a | n/a | n/a | n/a | n/a | n/a | 33020.0000 | 1755.0000 | 0.9495 | 34773.0000 | 2.0000 | 0.9999 | 61.0000 | 34714.0000 | 0.0018 |
| random_stratified | DDoS | attack | 25491 | n/a | n/a | n/a | n/a | n/a | n/a | 25241.0000 | 250.0000 | 0.9902 | 25488.0000 | 3.0000 | 0.9999 | 0.0000 | 25491.0000 | 0.0000 |
| random_stratified | DoS GoldenEye | attack | 2055 | n/a | n/a | n/a | n/a | n/a | n/a | 1484.0000 | 571.0000 | 0.7221 | 2055.0000 | 0.0000 | 1.0000 | 1.0000 | 2054.0000 | 0.0005 |
| random_stratified | FTP-Patator | attack | 1129 | n/a | n/a | n/a | n/a | n/a | n/a | 461.0000 | 668.0000 | 0.4083 | 1128.0000 | 1.0000 | 0.9991 | 0.0000 | 1129.0000 | 0.0000 |
| random_stratified | DoS slowloris | attack | 1057 | n/a | n/a | n/a | n/a | n/a | n/a | 914.0000 | 143.0000 | 0.8647 | 1056.0000 | 1.0000 | 0.9991 | 214.0000 | 843.0000 | 0.2025 |
| random_stratified | DoS Slowhttptest | attack | 1041 | n/a | n/a | n/a | n/a | n/a | n/a | 818.0000 | 223.0000 | 0.7858 | 1040.0000 | 1.0000 | 0.9990 | 538.0000 | 503.0000 | 0.5168 |
| random_stratified | SSH-Patator | attack | 669 | n/a | n/a | n/a | n/a | n/a | n/a | 14.0000 | 655.0000 | 0.0209 | 669.0000 | 0.0000 | 1.0000 | 0.0000 | 669.0000 | 0.0000 |
| random_stratified | PortScan | attack | 383 | n/a | n/a | n/a | n/a | n/a | n/a | 114.0000 | 269.0000 | 0.2977 | 381.0000 | 2.0000 | 0.9948 | 4.0000 | 379.0000 | 0.0104 |
| random_stratified | Web Attack – Brute Force | attack | 284 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 284.0000 | 0.0000 | 282.0000 | 2.0000 | 0.9930 | 0.0000 | 284.0000 | 0.0000 |
| random_stratified | Bot | attack | 271 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 271.0000 | 0.0000 | 265.0000 | 6.0000 | 0.9779 | 0.0000 | 271.0000 | 0.0000 |
| random_stratified | Web Attack – XSS | attack | 132 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 132.0000 | 0.0000 | 130.0000 | 2.0000 | 0.9848 | 0.0000 | 132.0000 | 0.0000 |
| random_stratified | Infiltration | attack | 6 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 6.0000 | 0.0000 | 6.0000 | 0.0000 | 1.0000 | 6.0000 | 0.0000 | 1.0000 |
| random_stratified | Web Attack – Sql Injection | attack | 5 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 5.0000 | 0.0000 | 4.0000 | 1.0000 | 0.8000 | 0.0000 | 5.0000 | 0.0000 |
| random_stratified | Heartbleed | attack | 3 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 3.0000 | 0.0000 | 3.0000 | 0.0000 | 1.0000 | 3.0000 | 0.0000 | 1.0000 |
| time_based | BENIGN | benign | 453756 | 3581.0000 | 0.7892 | 4543.0000 | 1.0012 | 22345.0000 | 4.9245 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| time_based | DoS Hulk | attack | 39333 | n/a | n/a | n/a | n/a | n/a | n/a | 28424.0000 | 10909.0000 | 0.7227 | 37491.0000 | 1842.0000 | 0.9532 | 420.0000 | 38913.0000 | 0.0107 |
| time_based | DDoS | attack | 25716 | n/a | n/a | n/a | n/a | n/a | n/a | 25334.0000 | 382.0000 | 0.9851 | 25653.0000 | 63.0000 | 0.9976 | 0.0000 | 25716.0000 | 0.0000 |
| time_based | FTP-Patator | attack | 1383 | n/a | n/a | n/a | n/a | n/a | n/a | 738.0000 | 645.0000 | 0.5336 | 1377.0000 | 6.0000 | 0.9957 | 0.0000 | 1383.0000 | 0.0000 |
| time_based | DoS Slowhttptest | attack | 1200 | n/a | n/a | n/a | n/a | n/a | n/a | 1073.0000 | 127.0000 | 0.8942 | 1094.0000 | 106.0000 | 0.9117 | 898.0000 | 302.0000 | 0.7483 |
| time_based | DoS slowloris | attack | 1024 | n/a | n/a | n/a | n/a | n/a | n/a | 724.0000 | 300.0000 | 0.7070 | 913.0000 | 111.0000 | 0.8916 | 71.0000 | 953.0000 | 0.0693 |
| time_based | SSH-Patator | attack | 758 | n/a | n/a | n/a | n/a | n/a | n/a | 35.0000 | 723.0000 | 0.0462 | 707.0000 | 51.0000 | 0.9327 | 0.0000 | 758.0000 | 0.0000 |
| time_based | DoS GoldenEye | attack | 674 | n/a | n/a | n/a | n/a | n/a | n/a | 515.0000 | 159.0000 | 0.7641 | 674.0000 | 0.0000 | 1.0000 | 0.0000 | 674.0000 | 0.0000 |
| time_based | Bot | attack | 344 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 344.0000 | 0.0000 | 44.0000 | 300.0000 | 0.1279 | 0.0000 | 344.0000 | 0.0000 |
| time_based | Web Attack – Brute Force | attack | 333 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 333.0000 | 0.0000 | 324.0000 | 9.0000 | 0.9730 | 0.0000 | 333.0000 | 0.0000 |
| time_based | PortScan | attack | 326 | n/a | n/a | n/a | n/a | n/a | n/a | 90.0000 | 236.0000 | 0.2761 | 266.0000 | 60.0000 | 0.8160 | 5.0000 | 321.0000 | 0.0153 |
| time_based | Web Attack – XSS | attack | 146 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 146.0000 | 0.0000 | 134.0000 | 12.0000 | 0.9178 | 0.0000 | 146.0000 | 0.0000 |
| time_based | Infiltration | attack | 8 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 8.0000 | 0.0000 | 0.0000 | 8.0000 | 0.0000 | 6.0000 | 2.0000 | 0.7500 |
| time_based | Web Attack – Sql Injection | attack | 4 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 4.0000 | 0.0000 | 3.0000 | 1.0000 | 0.7500 | 0.0000 | 4.0000 | 0.0000 |
| time_based | Heartbleed | attack | 2 | n/a | n/a | n/a | n/a | n/a | n/a | 0.0000 | 2.0000 | 0.0000 | 2.0000 | 0.0000 | 1.0000 | 2.0000 | 0.0000 | 1.0000 |

### By protocol

| split | model | protocol | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | HOPOPT/unknown | 309 | 307 | 2 | 0 | 0 | 2 | 307 | 0.0000 | 0.0000 | n/a | 0.0000 |
| random_stratified | LogisticRegression | TCP | 264998 | 197699 | 67299 | 62066 | 3954 | 5233 | 193745 | 0.9222 | 0.0200 | 0.9401 | 0.2491 |
| random_stratified | LogisticRegression | UDP | 181567 | 181567 | 0 | 0 | 115 | 0 | 181452 | n/a | 0.0006 | 0.0000 | 0.0006 |
| random_stratified | RandomForest | HOPOPT/unknown | 309 | 307 | 2 | 2 | 8 | 0 | 299 | 1.0000 | 0.0261 | 0.2000 | 0.0324 |
| random_stratified | RandomForest | TCP | 264998 | 197699 | 67299 | 67278 | 3285 | 21 | 194414 | 0.9997 | 0.0166 | 0.9534 | 0.2663 |
| random_stratified | RandomForest | UDP | 181567 | 181567 | 0 | 0 | 7 | 0 | 181560 | n/a | 0.0000 | 0.0000 | 0.0000 |
| random_stratified | IsolationForest | HOPOPT/unknown | 309 | 307 | 2 | 1 | 239 | 1 | 68 | 0.5000 | 0.7785 | 0.0042 | 0.7767 |
| random_stratified | IsolationForest | TCP | 264998 | 197699 | 67299 | 826 | 2197 | 66473 | 195502 | 0.0123 | 0.0111 | 0.2732 | 0.0114 |
| random_stratified | IsolationForest | UDP | 181567 | 181567 | 0 | 0 | 38 | 0 | 181529 | n/a | 0.0002 | 0.0000 | 0.0002 |
| time_based | LogisticRegression | HOPOPT/unknown | 392 | 387 | 5 | 0 | 0 | 5 | 387 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | LogisticRegression | TCP | 318428 | 247183 | 71245 | 56933 | 3517 | 14312 | 243666 | 0.7991 | 0.0142 | 0.9418 | 0.1898 |
| time_based | LogisticRegression | UDP | 206187 | 206186 | 1 | 0 | 64 | 1 | 206122 | 0.0000 | 0.0003 | 0.0000 | 0.0003 |
| time_based | RandomForest | HOPOPT/unknown | 392 | 387 | 5 | 0 | 0 | 5 | 387 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | RandomForest | TCP | 318428 | 247183 | 71245 | 68682 | 4543 | 2563 | 242640 | 0.9640 | 0.0184 | 0.9380 | 0.2300 |
| time_based | RandomForest | UDP | 206187 | 206186 | 1 | 0 | 0 | 1 | 206186 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | IsolationForest | HOPOPT/unknown | 392 | 387 | 5 | 5 | 286 | 0 | 101 | 1.0000 | 0.7390 | 0.0172 | 0.7423 |
| time_based | IsolationForest | TCP | 318428 | 247183 | 71245 | 1397 | 22008 | 69848 | 225175 | 0.0196 | 0.0890 | 0.0597 | 0.0735 |
| time_based | IsolationForest | UDP | 206187 | 206186 | 1 | 0 | 51 | 1 | 206135 | 0.0000 | 0.0002 | 0.0000 | 0.0002 |

### By capture day

| split | model | capture_day | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | 2017-07-03 | 91804 | 91804 | 0 | 0 | 1288 | 0 | 90516 | n/a | 0.0140 | 0.0000 | 0.0140 |
| random_stratified | LogisticRegression | 2017-07-04 | 77852 | 76054 | 1798 | 475 | 681 | 1323 | 75373 | 0.2642 | 0.0090 | 0.4109 | 0.0148 |
| random_stratified | LogisticRegression | 2017-07-05 | 115255 | 76324 | 38931 | 36236 | 1106 | 2695 | 75218 | 0.9308 | 0.0145 | 0.9704 | 0.3240 |
| random_stratified | LogisticRegression | 2017-07-06 | 66765 | 66338 | 427 | 0 | 575 | 427 | 65763 | 0.0000 | 0.0087 | 0.0000 | 0.0086 |
| random_stratified | LogisticRegression | 2017-07-07 | 95198 | 69053 | 26145 | 25355 | 419 | 790 | 68634 | 0.9698 | 0.0061 | 0.9837 | 0.2707 |
| random_stratified | RandomForest | 2017-07-03 | 91804 | 91804 | 0 | 0 | 796 | 0 | 91008 | n/a | 0.0087 | 0.0000 | 0.0087 |
| random_stratified | RandomForest | 2017-07-04 | 77852 | 76054 | 1798 | 1797 | 657 | 1 | 75397 | 0.9994 | 0.0086 | 0.7323 | 0.0315 |
| random_stratified | RandomForest | 2017-07-05 | 115255 | 76324 | 38931 | 38927 | 682 | 4 | 75642 | 0.9999 | 0.0089 | 0.9828 | 0.3437 |
| random_stratified | RandomForest | 2017-07-06 | 66765 | 66338 | 427 | 422 | 558 | 5 | 65780 | 0.9883 | 0.0084 | 0.4306 | 0.0147 |
| random_stratified | RandomForest | 2017-07-07 | 95198 | 69053 | 26145 | 26134 | 607 | 11 | 68446 | 0.9996 | 0.0088 | 0.9773 | 0.2809 |
| random_stratified | IsolationForest | 2017-07-03 | 91804 | 91804 | 0 | 0 | 367 | 0 | 91437 | n/a | 0.0040 | 0.0000 | 0.0040 |
| random_stratified | IsolationForest | 2017-07-04 | 77852 | 76054 | 1798 | 0 | 313 | 1798 | 75741 | 0.0000 | 0.0041 | 0.0000 | 0.0040 |
| random_stratified | IsolationForest | 2017-07-05 | 115255 | 76324 | 38931 | 817 | 310 | 38114 | 76014 | 0.0210 | 0.0041 | 0.7249 | 0.0098 |
| random_stratified | IsolationForest | 2017-07-06 | 66765 | 66338 | 427 | 6 | 312 | 421 | 66026 | 0.0141 | 0.0047 | 0.0189 | 0.0048 |
| random_stratified | IsolationForest | 2017-07-07 | 95198 | 69053 | 26145 | 4 | 1172 | 26141 | 67881 | 0.0002 | 0.0170 | 0.0034 | 0.0124 |
| time_based | LogisticRegression | 2017-07-03 | 110183 | 110183 | 0 | 0 | 779 | 0 | 109404 | n/a | 0.0071 | 0.0000 | 0.0071 |
| time_based | LogisticRegression | 2017-07-04 | 93268 | 91127 | 2141 | 773 | 888 | 1368 | 90239 | 0.3610 | 0.0097 | 0.4654 | 0.0178 |
| time_based | LogisticRegression | 2017-07-05 | 133272 | 91039 | 42233 | 30736 | 514 | 11497 | 90525 | 0.7278 | 0.0056 | 0.9836 | 0.2345 |
| time_based | LogisticRegression | 2017-07-06 | 79028 | 78537 | 491 | 0 | 855 | 491 | 77682 | 0.0000 | 0.0109 | 0.0000 | 0.0108 |
| time_based | LogisticRegression | 2017-07-07 | 109256 | 82870 | 26386 | 25424 | 545 | 962 | 82325 | 0.9635 | 0.0066 | 0.9790 | 0.2377 |
| time_based | RandomForest | 2017-07-03 | 110183 | 110183 | 0 | 0 | 90 | 0 | 110093 | n/a | 0.0008 | 0.0000 | 0.0008 |
| time_based | RandomForest | 2017-07-04 | 93268 | 91127 | 2141 | 2084 | 47 | 57 | 91080 | 0.9734 | 0.0005 | 0.9779 | 0.0228 |
| time_based | RandomForest | 2017-07-05 | 133272 | 91039 | 42233 | 40174 | 74 | 2059 | 90965 | 0.9512 | 0.0008 | 0.9982 | 0.3020 |
| time_based | RandomForest | 2017-07-06 | 79028 | 78537 | 491 | 461 | 84 | 30 | 78453 | 0.9389 | 0.0011 | 0.8459 | 0.0069 |
| time_based | RandomForest | 2017-07-07 | 109256 | 82870 | 26386 | 25963 | 4248 | 423 | 78622 | 0.9840 | 0.0513 | 0.8594 | 0.2765 |
| time_based | IsolationForest | 2017-07-03 | 110183 | 110183 | 0 | 0 | 793 | 0 | 109390 | n/a | 0.0072 | 0.0000 | 0.0072 |
| time_based | IsolationForest | 2017-07-04 | 93268 | 91127 | 2141 | 0 | 595 | 2141 | 90532 | 0.0000 | 0.0065 | 0.0000 | 0.0064 |
| time_based | IsolationForest | 2017-07-05 | 133272 | 91039 | 42233 | 1391 | 642 | 40842 | 90397 | 0.0329 | 0.0071 | 0.6842 | 0.0153 |
| time_based | IsolationForest | 2017-07-06 | 79028 | 78537 | 491 | 6 | 831 | 485 | 77706 | 0.0122 | 0.0106 | 0.0072 | 0.0106 |
| time_based | IsolationForest | 2017-07-07 | 109256 | 82870 | 26386 | 5 | 19484 | 26381 | 63386 | 0.0002 | 0.2351 | 0.0003 | 0.1784 |

### By hour

| split | model | hour | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | LogisticRegression | 10 | 92669 | 57049 | 35620 | 33420 | 1005 | 2200 | 56044 | 0.9382 | 0.0176 | 0.9708 | 0.3715 |
| random_stratified | LogisticRegression | 11 | 53615 | 50180 | 3435 | 2455 | 638 | 980 | 49542 | 0.7147 | 0.0127 | 0.7937 | 0.0577 |
| random_stratified | LogisticRegression | 12 | 21836 | 21793 | 43 | 0 | 433 | 43 | 21360 | 0.0000 | 0.0199 | 0.0000 | 0.0198 |
| random_stratified | LogisticRegression | 13 | 40364 | 40327 | 37 | 3 | 358 | 34 | 39969 | 0.0811 | 0.0089 | 0.0083 | 0.0089 |
| random_stratified | LogisticRegression | 14 | 49255 | 48401 | 854 | 100 | 333 | 754 | 48068 | 0.1171 | 0.0069 | 0.2309 | 0.0088 |
| random_stratified | LogisticRegression | 15 | 54858 | 49978 | 4880 | 4706 | 471 | 174 | 49507 | 0.9643 | 0.0094 | 0.9090 | 0.0944 |
| random_stratified | LogisticRegression | 16 | 70210 | 49429 | 20781 | 20560 | 370 | 221 | 49059 | 0.9894 | 0.0075 | 0.9823 | 0.2981 |
| random_stratified | LogisticRegression | 17 | 1576 | 1576 | 0 | 0 | 21 | 0 | 1555 | n/a | 0.0133 | 0.0000 | 0.0133 |
| random_stratified | LogisticRegression | 8 | 3162 | 3162 | 0 | 0 | 37 | 0 | 3125 | n/a | 0.0117 | 0.0000 | 0.0117 |
| random_stratified | LogisticRegression | 9 | 59329 | 57678 | 1651 | 822 | 403 | 829 | 57275 | 0.4979 | 0.0070 | 0.6710 | 0.0206 |
| random_stratified | RandomForest | 10 | 92669 | 57049 | 35620 | 35609 | 490 | 11 | 56559 | 0.9997 | 0.0086 | 0.9864 | 0.3895 |
| random_stratified | RandomForest | 11 | 53615 | 50180 | 3435 | 3433 | 392 | 2 | 49788 | 0.9994 | 0.0078 | 0.8975 | 0.0713 |
| random_stratified | RandomForest | 12 | 21836 | 21793 | 43 | 43 | 212 | 0 | 21581 | 1.0000 | 0.0097 | 0.1686 | 0.0117 |
| random_stratified | RandomForest | 13 | 40364 | 40327 | 37 | 37 | 416 | 0 | 39911 | 1.0000 | 0.0103 | 0.0817 | 0.0112 |
| random_stratified | RandomForest | 14 | 49255 | 48401 | 854 | 852 | 444 | 2 | 47957 | 0.9977 | 0.0092 | 0.6574 | 0.0263 |
| random_stratified | RandomForest | 15 | 54858 | 49978 | 4880 | 4880 | 408 | 0 | 49570 | 1.0000 | 0.0082 | 0.9228 | 0.0964 |
| random_stratified | RandomForest | 16 | 70210 | 49429 | 20781 | 20778 | 377 | 3 | 49052 | 0.9999 | 0.0076 | 0.9822 | 0.3013 |
| random_stratified | RandomForest | 17 | 1576 | 1576 | 0 | 0 | 31 | 0 | 1545 | n/a | 0.0197 | 0.0000 | 0.0197 |
| random_stratified | RandomForest | 8 | 3162 | 3162 | 0 | 0 | 42 | 0 | 3120 | n/a | 0.0133 | 0.0000 | 0.0133 |
| random_stratified | RandomForest | 9 | 59329 | 57678 | 1651 | 1648 | 488 | 3 | 57190 | 0.9982 | 0.0085 | 0.7715 | 0.0360 |
| random_stratified | IsolationForest | 10 | 92669 | 57049 | 35620 | 698 | 282 | 34922 | 56767 | 0.0196 | 0.0049 | 0.7122 | 0.0106 |
| random_stratified | IsolationForest | 11 | 53615 | 50180 | 3435 | 3 | 139 | 3432 | 50041 | 0.0009 | 0.0028 | 0.0211 | 0.0026 |
| random_stratified | IsolationForest | 12 | 21836 | 21793 | 43 | 0 | 92 | 43 | 21701 | 0.0000 | 0.0042 | 0.0000 | 0.0042 |
| random_stratified | IsolationForest | 13 | 40364 | 40327 | 37 | 0 | 150 | 37 | 40177 | 0.0000 | 0.0037 | 0.0000 | 0.0037 |
| random_stratified | IsolationForest | 14 | 49255 | 48401 | 854 | 5 | 217 | 849 | 48184 | 0.0059 | 0.0045 | 0.0225 | 0.0045 |
| random_stratified | IsolationForest | 15 | 54858 | 49978 | 4880 | 8 | 370 | 4872 | 49608 | 0.0016 | 0.0074 | 0.0212 | 0.0069 |
| random_stratified | IsolationForest | 16 | 70210 | 49429 | 20781 | 0 | 916 | 20781 | 48513 | 0.0000 | 0.0185 | 0.0000 | 0.0130 |
| random_stratified | IsolationForest | 17 | 1576 | 1576 | 0 | 0 | 6 | 0 | 1570 | n/a | 0.0038 | 0.0000 | 0.0038 |
| random_stratified | IsolationForest | 8 | 3162 | 3162 | 0 | 0 | 25 | 0 | 3137 | n/a | 0.0079 | 0.0000 | 0.0079 |
| random_stratified | IsolationForest | 9 | 59329 | 57678 | 1651 | 113 | 277 | 1538 | 57401 | 0.0684 | 0.0048 | 0.2897 | 0.0066 |
| time_based | LogisticRegression | 10 | 36352 | 0 | 36352 | 30105 | 0 | 6247 | 0 | 0.8282 | n/a | 1.0000 | 0.8282 |
| time_based | LogisticRegression | 11 | 7506 | 0 | 7506 | 1369 | 0 | 6137 | 0 | 0.1824 | n/a | 1.0000 | 0.1824 |
| time_based | LogisticRegression | 12 | 252 | 0 | 252 | 0 | 0 | 252 | 0 | 0.0000 | n/a | n/a | 0.0000 |
| time_based | LogisticRegression | 14 | 11724 | 11507 | 217 | 3 | 50 | 214 | 11457 | 0.0138 | 0.0043 | 0.0566 | 0.0045 |
| time_based | LogisticRegression | 15 | 187856 | 186974 | 882 | 122 | 1486 | 760 | 185488 | 0.1383 | 0.0079 | 0.0759 | 0.0086 |
| time_based | LogisticRegression | 16 | 272996 | 247280 | 25716 | 25334 | 1930 | 382 | 245350 | 0.9851 | 0.0078 | 0.9292 | 0.0999 |
| time_based | LogisticRegression | 17 | 7995 | 7995 | 0 | 0 | 115 | 0 | 7880 | n/a | 0.0144 | 0.0000 | 0.0144 |
| time_based | LogisticRegression | 9 | 326 | 0 | 326 | 0 | 0 | 326 | 0 | 0.0000 | n/a | n/a | 0.0000 |
| time_based | RandomForest | 10 | 36352 | 0 | 36352 | 35117 | 0 | 1235 | 0 | 0.9660 | n/a | 1.0000 | 0.9660 |
| time_based | RandomForest | 11 | 7506 | 0 | 7506 | 6585 | 0 | 921 | 0 | 0.8773 | n/a | 1.0000 | 0.8773 |
| time_based | RandomForest | 12 | 252 | 0 | 252 | 35 | 0 | 217 | 0 | 0.1389 | n/a | 1.0000 | 0.1389 |
| time_based | RandomForest | 14 | 11724 | 11507 | 217 | 211 | 17 | 6 | 11490 | 0.9724 | 0.0015 | 0.9254 | 0.0194 |
| time_based | RandomForest | 15 | 187856 | 186974 | 882 | 764 | 842 | 118 | 186132 | 0.8662 | 0.0045 | 0.4757 | 0.0085 |
| time_based | RandomForest | 16 | 272996 | 247280 | 25716 | 25653 | 3671 | 63 | 243609 | 0.9976 | 0.0148 | 0.8748 | 0.1074 |
| time_based | RandomForest | 17 | 7995 | 7995 | 0 | 0 | 13 | 0 | 7982 | n/a | 0.0016 | 0.0000 | 0.0016 |
| time_based | RandomForest | 9 | 326 | 0 | 326 | 317 | 0 | 9 | 0 | 0.9724 | n/a | 1.0000 | 0.9724 |
| time_based | IsolationForest | 10 | 36352 | 0 | 36352 | 1268 | 0 | 35084 | 0 | 0.0349 | n/a | 1.0000 | 0.0349 |
| time_based | IsolationForest | 11 | 7506 | 0 | 7506 | 121 | 0 | 7385 | 0 | 0.0161 | n/a | 1.0000 | 0.0161 |
| time_based | IsolationForest | 12 | 252 | 0 | 252 | 0 | 0 | 252 | 0 | 0.0000 | n/a | n/a | 0.0000 |
| time_based | IsolationForest | 14 | 11724 | 11507 | 217 | 0 | 92 | 217 | 11415 | 0.0000 | 0.0080 | 0.0000 | 0.0078 |
| time_based | IsolationForest | 15 | 187856 | 186974 | 882 | 13 | 4587 | 869 | 182387 | 0.0147 | 0.0245 | 0.0028 | 0.0245 |
| time_based | IsolationForest | 16 | 272996 | 247280 | 25716 | 0 | 17578 | 25716 | 229702 | 0.0000 | 0.0711 | 0.0000 | 0.0644 |
| time_based | IsolationForest | 17 | 7995 | 7995 | 0 | 0 | 88 | 0 | 7907 | n/a | 0.0110 | 0.0000 | 0.0110 |
| time_based | IsolationForest | 9 | 326 | 0 | 326 | 0 | 0 | 326 | 0 | 0.0000 | n/a | n/a | 0.0000 |

## 6. IsolationForest operating points

| split | target_fpr | threshold | actual_fpr | recall | precision | f1 | alert_rate | tp | fp | fn |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_stratified | 0.0100 | 0.6213 | 0.0065 | 0.0123 | 0.2505 | 0.0234 | 0.0074 | 827 | 2474 | 66474 |
| random_stratified | 0.0500 | 0.5736 | 0.0447 | 0.4343 | 0.6326 | 0.5150 | 0.1034 | 29232 | 16980 | 38069 |
| random_stratified | 0.1000 | 0.5436 | 0.1021 | 0.6472 | 0.5293 | 0.5823 | 0.1842 | 43557 | 38737 | 23744 |
| time_based | 0.0100 | 0.6108 | 0.0492 | 0.0197 | 0.0590 | 0.0295 | 0.0452 | 1402 | 22345 | 69849 |
| time_based | 0.0500 | 0.5709 | 0.0931 | 0.3912 | 0.3975 | 0.3943 | 0.1335 | 27871 | 42241 | 43380 |
| time_based | 0.1000 | 0.5422 | 0.1547 | 0.5943 | 0.3762 | 0.4608 | 0.2144 | 42347 | 70206 | 28904 |

## 7. Feature importance

| feature | importance | share | cumulative_share |
| --- | --- | --- | --- |
| packet_length_std | 0.0799 | 0.0799 | 0.0799 |
| avg_bwd_segment_size | 0.0757 | 0.0757 | 0.1556 |
| packet_length_variance | 0.0756 | 0.0756 | 0.2312 |
| bwd_packet_length_std | 0.0650 | 0.0650 | 0.2962 |
| bwd_packet_length_mean | 0.0622 | 0.0622 | 0.3584 |
| average_packet_size | 0.0514 | 0.0514 | 0.4099 |
| max_packet_length | 0.0437 | 0.0437 | 0.4535 |
| bwd_packet_length_max | 0.0375 | 0.0375 | 0.4910 |
| bwd_packets_s | 0.0332 | 0.0332 | 0.5242 |
| packet_length_mean | 0.0318 | 0.0318 | 0.5560 |
| total_length_of_bwd_packets | 0.0314 | 0.0314 | 0.5874 |
| init_win_bytes_forward | 0.0285 | 0.0285 | 0.6159 |
| subflow_bwd_bytes | 0.0281 | 0.0281 | 0.6440 |
| total_fwd_packets | 0.0253 | 0.0253 | 0.6693 |
| fwd_iat_mean | 0.0228 | 0.0228 | 0.6921 |
| subflow_fwd_packets | 0.0216 | 0.0216 | 0.7137 |
| bwd_header_length | 0.0173 | 0.0173 | 0.7310 |
| fwd_header_length | 0.0173 | 0.0173 | 0.7483 |
| subflow_bwd_packets | 0.0165 | 0.0165 | 0.7648 |
| fwd_iat_total | 0.0163 | 0.0163 | 0.7812 |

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
