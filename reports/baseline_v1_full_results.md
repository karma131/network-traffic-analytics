# Baseline v1 — Kết quả đánh giá

> Sinh tự động: 2026-10-31T14:09:50+00:00
> Dataset: `data/processed/clean_cicids2017.parquet` (2,830,540 dòng)
> Features: 66 · Config hash: `b466cb71f84a91f0…`

## 1. Split

| split | part | rows | benign | attack | attack_pct | days |
|---|---|---|---|---|---|---|
| random_stratified | train | 2,264,432 | 1,818,316 | 446,116 | 19.7 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| random_stratified | test | 566,108 | 454,579 | 111,529 | 19.7 | 2017-07-03, 2017-07-04, 2017-07-05, 2017-07-06, 2017-07-07 |
| time_based | train | 1,668,475 | 1,401,969 | 266,506 | 15.97 | 2017-07-03, 2017-07-04, 2017-07-05 |
| time_based | test | 1,162,065 | 870,926 | 291,139 | 25.05 | 2017-07-06, 2017-07-07 |

## 2. Metrics

| split | task | display_name | threshold | accuracy | precision | recall | f1 | f2 | pr_auc | pr_auc_baseline | fpr | alert_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | baseline | Dummy | 0.5000 | 0.8030 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1970 | 0.1970 | 0.0000 | 0.0000 |
| random_stratified | supervised | LogisticRegression | 0.8850 | 0.9599 | 0.9516 | 0.8389 | 0.8917 | 0.8593 | 0.9632 | 0.1970 | 0.0105 | 0.1737 |
| random_stratified | supervised | RandomForest | 0.2988 | 0.9978 | 0.9908 | 0.9981 | 0.9944 | 0.9967 | 0.9996 | 0.1970 | 0.0023 | 0.1985 |
| random_stratified | unsupervised | IsolationForest | 0.6196 | 0.7915 | 0.1311 | 0.0104 | 0.0193 | 0.0127 | 0.4700 | 0.1970 | 0.0169 | 0.0156 |
| time_based | baseline | Dummy | 0.5000 | 0.7495 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.2505 | 0.2505 | 0.0000 | 0.0000 |
| time_based | supervised | LogisticRegression | 0.9291 | 0.8100 | 0.8986 | 0.2725 | 0.4181 | 0.3166 | 0.6127 | 0.2505 | 0.0103 | 0.0760 |
| time_based | supervised | RandomForest | 0.3212 | 0.8186 | 0.9843 | 0.2804 | 0.4364 | 0.3272 | 0.8688 | 0.2505 | 0.0015 | 0.0714 |
| time_based | unsupervised | IsolationForest | 0.6180 | 0.7385 | 0.1004 | 0.0055 | 0.0104 | 0.0068 | 0.4969 | 0.2505 | 0.0165 | 0.0137 |

`Dummy` là baseline đoán lớp đa số; accuracy/F1 cao nhưng FPR = 1 và không phát hiện benign.

## 3. Recall theo loại tấn công

| split | label_raw | n_test | LogisticRegression | RandomForest | IsolationForest |
|---|---|---|---|---|---|
| random_stratified | DoS Hulk | 46,407 | 0.733 | 0.999 | 0.004 |
| random_stratified | PortScan | 31,624 | 0.993 | 1.000 | 0.001 |
| random_stratified | DDoS | 25,586 | 0.973 | 0.999 | 0.000 |
| random_stratified | DoS GoldenEye | 2,085 | 0.709 | 0.995 | 0.034 |
| random_stratified | FTP-Patator | 1,577 | 0.003 | 0.997 | 0.000 |
| random_stratified | SSH-Patator | 1,191 | 0.000 | 0.988 | 0.000 |
| random_stratified | DoS slowloris | 1,144 | 0.881 | 0.993 | 0.181 |
| random_stratified | DoS Slowhttptest | 1,095 | 0.684 | 0.994 | 0.588 |
| random_stratified | Bot | 382 | 0.000 | 0.809 | 0.003 |
| random_stratified | Web Attack – Brute Force | 291 | 0.000 | 0.928 | 0.000 |
| random_stratified | Web Attack – XSS | 131 | 0.000 | 0.954 | 0.000 |
| random_stratified | Infiltration | 10 | 0.000 | 0.200 | 0.300 |
| random_stratified | Heartbleed | 3 | 0.000 | 1.000 | 1.000 |
| random_stratified | Web Attack – Sql Injection | 3 | 0.000 | 1.000 | 0.000 |
| time_based | PortScan | 158,930 | 0.003 | 0.001 | 0.002 |
| time_based | DDoS | 128,027 | 0.616 | 0.635 | 0.010 |
| time_based | Bot | 1,966 | 0.000 | 0.000 | 0.003 |
| time_based | Web Attack – Brute Force | 1,507 | 0.000 | 0.033 | 0.000 |
| time_based | Web Attack – XSS | 652 | 0.000 | 0.043 | 0.000 |
| time_based | Infiltration | 36 | 0.000 | 0.000 | 0.722 |
| time_based | Web Attack – Sql Injection | 21 | 0.000 | 0.238 | 0.000 |

## 4. Anomaly operating points

| split | model | target_fpr | threshold | actual_fpr | recall | precision | f1 | alert_rate | tp | fp | fn |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | isolation_forest | 0.01 | 0.6196 | 0.0169 | 0.0104 | 0.1311 | 0.0193 | 0.0156 | 1,160 | 7,686 | 110,369 |
| random_stratified | isolation_forest | 0.05 | 0.5791 | 0.0602 | 0.3493 | 0.5873 | 0.4380 | 0.1172 | 38,952 | 27,377 | 72,577 |
| random_stratified | isolation_forest | 0.10 | 0.5469 | 0.1011 | 0.4306 | 0.5111 | 0.4674 | 0.1660 | 48,020 | 45,942 | 63,509 |
| time_based | isolation_forest | 0.01 | 0.6180 | 0.0165 | 0.0055 | 0.1004 | 0.0104 | 0.0137 | 1,604 | 14,369 | 289,535 |
| time_based | isolation_forest | 0.05 | 0.5754 | 0.0713 | 0.1765 | 0.4528 | 0.2540 | 0.0976 | 51,383 | 62,091 | 239,756 |
| time_based | isolation_forest | 0.10 | 0.5442 | 0.1235 | 0.3155 | 0.4607 | 0.3745 | 0.1716 | 91,847 | 107,528 | 199,292 |

Threshold anomaly lấy từ phân vị benign validation; actual FPR có thể lệch target sau khi refit.

## 5. Phân tích lỗi theo nhãn

`*_detected` / `*_missed` = số flow tấn công bắt được / bỏ sót. `*_false_alarm` = số flow BENIGN bị báo nhầm (chỉ có ở hàng BENIGN).

| split | label_raw | kind | n_test | LogisticRegression_false_alarm | LogisticRegression_false_alarm_pct | RandomForest_false_alarm | RandomForest_false_alarm_pct | IsolationForest_false_alarm | IsolationForest_false_alarm_pct | LogisticRegression_detected | LogisticRegression_missed | LogisticRegression_recall | RandomForest_detected | RandomForest_missed | RandomForest_recall | IsolationForest_detected | IsolationForest_missed | IsolationForest_recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | BENIGN | benign | 454,579 | 4755 | 1.05 | 1035 | 0.23 | 7686 | 1.69 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| random_stratified | DoS Hulk | attack | 46,407 | n/a | n/a | n/a | n/a | n/a | n/a | 34029 | 12378 | 0.733 | 46377 | 30 | 0.999 | 186 | 46221 | 0.004 |
| random_stratified | PortScan | attack | 31,624 | n/a | n/a | n/a | n/a | n/a | n/a | 31405 | 219 | 0.993 | 31619 | 5 | 1.000 | 45 | 31579 | 0.001 |
| random_stratified | DDoS | attack | 25,586 | n/a | n/a | n/a | n/a | n/a | n/a | 24891 | 695 | 0.973 | 25565 | 21 | 0.999 | 0 | 25586 | 0.000 |
| random_stratified | DoS GoldenEye | attack | 2,085 | n/a | n/a | n/a | n/a | n/a | n/a | 1478 | 607 | 0.709 | 2075 | 10 | 0.995 | 71 | 2014 | 0.034 |
| random_stratified | FTP-Patator | attack | 1,577 | n/a | n/a | n/a | n/a | n/a | n/a | 4 | 1573 | 0.003 | 1572 | 5 | 0.997 | 0 | 1577 | 0.000 |
| random_stratified | SSH-Patator | attack | 1,191 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 1191 | 0.000 | 1177 | 14 | 0.988 | 0 | 1191 | 0.000 |
| random_stratified | DoS slowloris | attack | 1,144 | n/a | n/a | n/a | n/a | n/a | n/a | 1008 | 136 | 0.881 | 1136 | 8 | 0.993 | 207 | 937 | 0.181 |
| random_stratified | DoS Slowhttptest | attack | 1,095 | n/a | n/a | n/a | n/a | n/a | n/a | 749 | 346 | 0.684 | 1088 | 7 | 0.994 | 644 | 451 | 0.588 |
| random_stratified | Bot | attack | 382 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 382 | 0.000 | 309 | 73 | 0.809 | 1 | 381 | 0.003 |
| random_stratified | Web Attack – Brute Force | attack | 291 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 291 | 0.000 | 270 | 21 | 0.928 | 0 | 291 | 0.000 |
| random_stratified | Web Attack – XSS | attack | 131 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 131 | 0.000 | 125 | 6 | 0.954 | 0 | 131 | 0.000 |
| random_stratified | Infiltration | attack | 10 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 10 | 0.000 | 2 | 8 | 0.200 | 3 | 7 | 0.300 |
| random_stratified | Heartbleed | attack | 3 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 3 | 0.000 | 3 | 0 | 1.000 | 3 | 0 | 1.000 |
| random_stratified | Web Attack – Sql Injection | attack | 3 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 3 | 0.000 | 3 | 0 | 1.000 | 0 | 3 | 0.000 |
| time_based | BENIGN | benign | 870,926 | 8955 | 1.03 | 1306 | 0.15 | 14369 | 1.65 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| time_based | PortScan | attack | 158,930 | n/a | n/a | n/a | n/a | n/a | n/a | 504 | 158426 | 0.003 | 184 | 158746 | 0.001 | 250 | 158680 | 0.002 |
| time_based | DDoS | attack | 128,027 | n/a | n/a | n/a | n/a | n/a | n/a | 78819 | 49208 | 0.616 | 81360 | 46667 | 0.635 | 1323 | 126704 | 0.010 |
| time_based | Bot | attack | 1,966 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 1966 | 0.000 | 0 | 1966 | 0.000 | 5 | 1961 | 0.003 |
| time_based | Web Attack – Brute Force | attack | 1,507 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 1507 | 0.000 | 50 | 1457 | 0.033 | 0 | 1507 | 0.000 |
| time_based | Web Attack – XSS | attack | 652 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 652 | 0.000 | 28 | 624 | 0.043 | 0 | 652 | 0.000 |
| time_based | Infiltration | attack | 36 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 36 | 0.000 | 0 | 36 | 0.000 | 26 | 10 | 0.722 |
| time_based | Web Attack – Sql Injection | attack | 21 | n/a | n/a | n/a | n/a | n/a | n/a | 0 | 21 | 0.000 | 5 | 16 | 0.238 | 0 | 21 | 0.000 |

## 6. Phân tích lỗi theo protocol

Recall tính trên các flow tấn công của protocol đó; FPR tính trên các flow benign. `benign`/`attack` = số flow thực tế trong nhóm.

| split | model | protocol | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | LogisticRegression | HOPOPT/unknown | 334 | 331 | 3 | 0 | 0 | 3 | 331 | 0.0000 | 0.0000 | n/a | 0.0000 |
| random_stratified | LogisticRegression | TCP | 365,723 | 254,197 | 111,526 | 93,564 | 4,670 | 17,962 | 249,527 | 0.8389 | 0.0184 | 0.9525 | 0.2686 |
| random_stratified | LogisticRegression | UDP | 200,051 | 200,051 | 0 | 0 | 85 | 0 | 199,966 | n/a | 0.0004 | 0.0000 | 0.0004 |
| random_stratified | RandomForest | HOPOPT/unknown | 334 | 331 | 3 | 0 | 0 | 3 | 331 | 0.0000 | 0.0000 | n/a | 0.0000 |
| random_stratified | RandomForest | TCP | 365,723 | 254,197 | 111,526 | 111,321 | 1,035 | 205 | 253,162 | 0.9982 | 0.0041 | 0.9908 | 0.3072 |
| random_stratified | RandomForest | UDP | 200,051 | 200,051 | 0 | 0 | 0 | 0 | 200,051 | n/a | 0.0000 | n/a | 0.0000 |
| random_stratified | IsolationForest | HOPOPT/unknown | 334 | 331 | 3 | 2 | 235 | 1 | 96 | 0.6667 | 0.7100 | 0.0084 | 0.7096 |
| random_stratified | IsolationForest | TCP | 365,723 | 254,197 | 111,526 | 1,158 | 7,317 | 110,368 | 246,880 | 0.0104 | 0.0288 | 0.1366 | 0.0232 |
| random_stratified | IsolationForest | UDP | 200,051 | 200,051 | 0 | 0 | 134 | 0 | 199,917 | n/a | 0.0007 | 0.0000 | 0.0007 |
| time_based | LogisticRegression | HOPOPT/unknown | 733 | 727 | 6 | 0 | 0 | 6 | 727 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | LogisticRegression | TCP | 788,752 | 497,620 | 291,132 | 79,323 | 8,938 | 211,809 | 488,682 | 0.2725 | 0.0180 | 0.8987 | 0.1119 |
| time_based | LogisticRegression | UDP | 372,580 | 372,579 | 1 | 0 | 17 | 1 | 372,562 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| time_based | RandomForest | HOPOPT/unknown | 733 | 727 | 6 | 0 | 0 | 6 | 727 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | RandomForest | TCP | 788,752 | 497,620 | 291,132 | 81,627 | 1,306 | 209,505 | 496,314 | 0.2804 | 0.0026 | 0.9843 | 0.1051 |
| time_based | RandomForest | UDP | 372,580 | 372,579 | 1 | 0 | 0 | 1 | 372,579 | 0.0000 | 0.0000 | n/a | 0.0000 |
| time_based | IsolationForest | HOPOPT/unknown | 733 | 727 | 6 | 6 | 501 | 0 | 226 | 1.0000 | 0.6891 | 0.0118 | 0.6917 |
| time_based | IsolationForest | TCP | 788,752 | 497,620 | 291,132 | 1,598 | 13,198 | 289,534 | 484,422 | 0.0055 | 0.0265 | 0.1080 | 0.0188 |
| time_based | IsolationForest | UDP | 372,580 | 372,579 | 1 | 0 | 670 | 1 | 371,909 | 0.0000 | 0.0018 | 0.0000 | 0.0018 |

## 7. Phân tích lỗi theo ngày thu thập

| split | model | capture_day | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | LogisticRegression | 2017-07-03 | 105,592 | 105,592 | 0 | 0 | 1,019 | 0 | 104,573 | n/a | 0.0097 | 0.0000 | 0.0097 |
| random_stratified | LogisticRegression | 2017-07-04 | 89,233 | 86,465 | 2,768 | 4 | 1,012 | 2,764 | 85,453 | 0.0014 | 0.0117 | 0.0039 | 0.0114 |
| random_stratified | LogisticRegression | 2017-07-05 | 138,818 | 88,084 | 50,734 | 37,264 | 1,142 | 13,470 | 86,942 | 0.7345 | 0.0130 | 0.9703 | 0.2767 |
| random_stratified | LogisticRegression | 2017-07-06 | 91,788 | 91,353 | 435 | 0 | 919 | 435 | 90,434 | 0.0000 | 0.0101 | 0.0000 | 0.0100 |
| random_stratified | LogisticRegression | 2017-07-07 | 140,677 | 83,085 | 57,592 | 56,296 | 663 | 1,296 | 82,422 | 0.9775 | 0.0080 | 0.9884 | 0.4049 |
| random_stratified | RandomForest | 2017-07-03 | 105,592 | 105,592 | 0 | 0 | 184 | 0 | 105,408 | n/a | 0.0017 | 0.0000 | 0.0017 |
| random_stratified | RandomForest | 2017-07-04 | 89,233 | 86,465 | 2,768 | 2,749 | 114 | 19 | 86,351 | 0.9931 | 0.0013 | 0.9602 | 0.0321 |
| random_stratified | RandomForest | 2017-07-05 | 138,818 | 88,084 | 50,734 | 50,679 | 179 | 55 | 87,905 | 0.9989 | 0.0020 | 0.9965 | 0.3664 |
| random_stratified | RandomForest | 2017-07-06 | 91,788 | 91,353 | 435 | 400 | 316 | 35 | 91,037 | 0.9195 | 0.0035 | 0.5587 | 0.0078 |
| random_stratified | RandomForest | 2017-07-07 | 140,677 | 83,085 | 57,592 | 57,493 | 242 | 99 | 82,843 | 0.9983 | 0.0029 | 0.9958 | 0.4104 |
| random_stratified | IsolationForest | 2017-07-03 | 105,592 | 105,592 | 0 | 0 | 873 | 0 | 104,719 | n/a | 0.0083 | 0.0000 | 0.0083 |
| random_stratified | IsolationForest | 2017-07-04 | 89,233 | 86,465 | 2,768 | 0 | 766 | 2,768 | 85,699 | 0.0000 | 0.0089 | 0.0000 | 0.0086 |
| random_stratified | IsolationForest | 2017-07-05 | 138,818 | 88,084 | 50,734 | 1,111 | 1,029 | 49,623 | 87,055 | 0.0219 | 0.0117 | 0.5192 | 0.0154 |
| random_stratified | IsolationForest | 2017-07-06 | 91,788 | 91,353 | 435 | 3 | 572 | 432 | 90,781 | 0.0069 | 0.0063 | 0.0052 | 0.0063 |
| random_stratified | IsolationForest | 2017-07-07 | 140,677 | 83,085 | 57,592 | 46 | 4,446 | 57,546 | 78,639 | 0.0008 | 0.0535 | 0.0102 | 0.0319 |
| time_based | LogisticRegression | 2017-07-06 | 458,825 | 456,609 | 2,216 | 0 | 3,260 | 2,216 | 453,349 | 0.0000 | 0.0071 | 0.0000 | 0.0071 |
| time_based | LogisticRegression | 2017-07-07 | 703,240 | 414,317 | 288,923 | 79,323 | 5,695 | 209,600 | 408,622 | 0.2745 | 0.0137 | 0.9330 | 0.1209 |
| time_based | RandomForest | 2017-07-06 | 458,825 | 456,609 | 2,216 | 83 | 829 | 2,133 | 455,780 | 0.0375 | 0.0018 | 0.0910 | 0.0020 |
| time_based | RandomForest | 2017-07-07 | 703,240 | 414,317 | 288,923 | 81,544 | 477 | 207,379 | 413,840 | 0.2822 | 0.0012 | 0.9942 | 0.1166 |
| time_based | IsolationForest | 2017-07-06 | 458,825 | 456,609 | 2,216 | 26 | 4,360 | 2,190 | 452,249 | 0.0117 | 0.0095 | 0.0059 | 0.0096 |
| time_based | IsolationForest | 2017-07-07 | 703,240 | 414,317 | 288,923 | 1,578 | 10,009 | 287,345 | 404,308 | 0.0055 | 0.0242 | 0.1362 | 0.0165 |

## 8. Phân tích lỗi theo giờ trong ngày

Dữ liệu chỉ thu thập trong giờ hành chính (~08:55–17:04); khoảng đêm không có flow.

| split | model | hour | n | benign | attack | tp | fp | fn | tn | recall | fpr | precision | alert_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random_stratified | LogisticRegression | 10 | 113,284 | 66,275 | 47,009 | 34,212 | 953 | 12,797 | 65,322 | 0.7278 | 0.0144 | 0.9729 | 0.3104 |
| random_stratified | LogisticRegression | 11 | 63,173 | 59,032 | 4,141 | 2,492 | 601 | 1,649 | 58,431 | 0.6018 | 0.0102 | 0.8057 | 0.0490 |
| random_stratified | LogisticRegression | 12 | 26,675 | 26,631 | 44 | 0 | 285 | 44 | 26,346 | 0.0000 | 0.0107 | 0.0000 | 0.0107 |
| random_stratified | LogisticRegression | 13 | 47,388 | 47,356 | 32 | 14 | 415 | 18 | 46,941 | 0.4375 | 0.0088 | 0.0326 | 0.0091 |
| random_stratified | LogisticRegression | 14 | 86,390 | 57,884 | 28,506 | 27,333 | 738 | 1,173 | 57,146 | 0.9589 | 0.0127 | 0.9737 | 0.3249 |
| random_stratified | LogisticRegression | 15 | 79,369 | 70,234 | 9,135 | 8,805 | 641 | 330 | 69,593 | 0.9639 | 0.0091 | 0.9321 | 0.1190 |
| random_stratified | LogisticRegression | 16 | 78,669 | 57,928 | 20,741 | 20,144 | 529 | 597 | 57,399 | 0.9712 | 0.0091 | 0.9744 | 0.2628 |
| random_stratified | LogisticRegression | 17 | 1,862 | 1,862 | 0 | 0 | 39 | 0 | 1,823 | n/a | 0.0209 | 0.0000 | 0.0209 |
| random_stratified | LogisticRegression | 8 | 3,366 | 3,366 | 0 | 0 | 53 | 0 | 3,313 | n/a | 0.0157 | 0.0000 | 0.0157 |
| random_stratified | LogisticRegression | 9 | 65,932 | 64,011 | 1,921 | 564 | 501 | 1,357 | 63,510 | 0.2936 | 0.0078 | 0.5296 | 0.0162 |
| random_stratified | RandomForest | 10 | 113,284 | 66,275 | 47,009 | 46,914 | 119 | 95 | 66,156 | 0.9980 | 0.0018 | 0.9975 | 0.4152 |
| random_stratified | RandomForest | 11 | 63,173 | 59,032 | 4,141 | 4,112 | 93 | 29 | 58,939 | 0.9930 | 0.0016 | 0.9779 | 0.0666 |
| random_stratified | RandomForest | 12 | 26,675 | 26,631 | 44 | 36 | 47 | 8 | 26,584 | 0.8182 | 0.0018 | 0.4337 | 0.0031 |
| random_stratified | RandomForest | 13 | 47,388 | 47,356 | 32 | 32 | 123 | 0 | 47,233 | 1.0000 | 0.0026 | 0.2065 | 0.0033 |
| random_stratified | RandomForest | 14 | 86,390 | 57,884 | 28,506 | 28,498 | 317 | 8 | 57,567 | 0.9997 | 0.0055 | 0.9890 | 0.3335 |
| random_stratified | RandomForest | 15 | 79,369 | 70,234 | 9,135 | 9,114 | 139 | 21 | 70,095 | 0.9977 | 0.0020 | 0.9850 | 0.1166 |
| random_stratified | RandomForest | 16 | 78,669 | 57,928 | 20,741 | 20,722 | 85 | 19 | 57,843 | 0.9991 | 0.0015 | 0.9959 | 0.2645 |
| random_stratified | RandomForest | 17 | 1,862 | 1,862 | 0 | 0 | 5 | 0 | 1,857 | n/a | 0.0027 | 0.0000 | 0.0027 |
| random_stratified | RandomForest | 8 | 3,366 | 3,366 | 0 | 0 | 7 | 0 | 3,359 | n/a | 0.0021 | 0.0000 | 0.0021 |
| random_stratified | RandomForest | 9 | 65,932 | 64,011 | 1,921 | 1,893 | 100 | 28 | 63,911 | 0.9854 | 0.0016 | 0.9498 | 0.0302 |
| random_stratified | IsolationForest | 10 | 113,284 | 66,275 | 47,009 | 904 | 926 | 46,105 | 65,349 | 0.0192 | 0.0140 | 0.4940 | 0.0162 |
| random_stratified | IsolationForest | 11 | 63,173 | 59,032 | 4,141 | 103 | 395 | 4,038 | 58,637 | 0.0249 | 0.0067 | 0.2068 | 0.0079 |
| random_stratified | IsolationForest | 12 | 26,675 | 26,631 | 44 | 0 | 257 | 44 | 26,374 | 0.0000 | 0.0097 | 0.0000 | 0.0096 |
| random_stratified | IsolationForest | 13 | 47,388 | 47,356 | 32 | 0 | 364 | 32 | 46,992 | 0.0000 | 0.0077 | 0.0000 | 0.0077 |
| random_stratified | IsolationForest | 14 | 86,390 | 57,884 | 28,506 | 45 | 444 | 28,461 | 57,440 | 0.0016 | 0.0077 | 0.0920 | 0.0057 |
| random_stratified | IsolationForest | 15 | 79,369 | 70,234 | 9,135 | 6 | 1,111 | 9,129 | 69,123 | 0.0007 | 0.0158 | 0.0054 | 0.0141 |
| random_stratified | IsolationForest | 16 | 78,669 | 57,928 | 20,741 | 0 | 3,598 | 20,741 | 54,330 | 0.0000 | 0.0621 | 0.0000 | 0.0457 |
| random_stratified | IsolationForest | 17 | 1,862 | 1,862 | 0 | 0 | 11 | 0 | 1,851 | n/a | 0.0059 | 0.0000 | 0.0059 |
| random_stratified | IsolationForest | 8 | 3,366 | 3,366 | 0 | 0 | 45 | 0 | 3,321 | n/a | 0.0134 | 0.0000 | 0.0134 |
| random_stratified | IsolationForest | 9 | 65,932 | 64,011 | 1,921 | 102 | 535 | 1,819 | 63,476 | 0.0531 | 0.0084 | 0.1601 | 0.0097 |
| time_based | LogisticRegression | 10 | 117,388 | 115,260 | 2,128 | 0 | 646 | 2,128 | 114,614 | 0.0000 | 0.0056 | 0.0000 | 0.0055 |
| time_based | LogisticRegression | 11 | 98,099 | 97,835 | 264 | 0 | 821 | 264 | 97,014 | 0.0000 | 0.0084 | 0.0000 | 0.0084 |
| time_based | LogisticRegression | 12 | 33,600 | 33,348 | 252 | 0 | 226 | 252 | 33,122 | 0.0000 | 0.0068 | 0.0000 | 0.0067 |
| time_based | LogisticRegression | 13 | 93,141 | 92,956 | 185 | 0 | 566 | 185 | 92,390 | 0.0000 | 0.0061 | 0.0000 | 0.0061 |
| time_based | LogisticRegression | 14 | 249,280 | 110,582 | 138,698 | 375 | 916 | 138,323 | 109,666 | 0.0027 | 0.0083 | 0.2905 | 0.0052 |
| time_based | LogisticRegression | 15 | 233,714 | 189,766 | 43,948 | 15,975 | 1,799 | 27,973 | 187,967 | 0.3635 | 0.0095 | 0.8988 | 0.0761 |
| time_based | LogisticRegression | 16 | 220,515 | 116,353 | 104,162 | 62,973 | 3,353 | 41,189 | 113,000 | 0.6046 | 0.0288 | 0.9494 | 0.3008 |
| time_based | LogisticRegression | 17 | 4,019 | 4,019 | 0 | 0 | 33 | 0 | 3,986 | n/a | 0.0082 | 0.0000 | 0.0082 |
| time_based | LogisticRegression | 8 | 8 | 8 | 0 | 0 | 0 | 0 | 8 | n/a | 0.0000 | n/a | 0.0000 |
| time_based | LogisticRegression | 9 | 112,301 | 110,799 | 1,502 | 0 | 595 | 1,502 | 110,204 | 0.0000 | 0.0054 | 0.0000 | 0.0053 |
| time_based | RandomForest | 10 | 117,388 | 115,260 | 2,128 | 33 | 95 | 2,095 | 115,165 | 0.0155 | 0.0008 | 0.2578 | 0.0011 |
| time_based | RandomForest | 11 | 98,099 | 97,835 | 264 | 0 | 180 | 264 | 97,655 | 0.0000 | 0.0018 | 0.0000 | 0.0018 |
| time_based | RandomForest | 12 | 33,600 | 33,348 | 252 | 0 | 51 | 252 | 33,297 | 0.0000 | 0.0015 | 0.0000 | 0.0015 |
| time_based | RandomForest | 13 | 93,141 | 92,956 | 185 | 0 | 204 | 185 | 92,752 | 0.0000 | 0.0022 | 0.0000 | 0.0022 |
| time_based | RandomForest | 14 | 249,280 | 110,582 | 138,698 | 93 | 171 | 138,605 | 110,411 | 0.0007 | 0.0015 | 0.3523 | 0.0011 |
| time_based | RandomForest | 15 | 233,714 | 189,766 | 43,948 | 16,376 | 295 | 27,572 | 189,471 | 0.3726 | 0.0016 | 0.9823 | 0.0713 |
| time_based | RandomForest | 16 | 220,515 | 116,353 | 104,162 | 65,075 | 178 | 39,087 | 116,175 | 0.6247 | 0.0015 | 0.9973 | 0.2959 |
| time_based | RandomForest | 17 | 4,019 | 4,019 | 0 | 0 | 13 | 0 | 4,006 | n/a | 0.0032 | 0.0000 | 0.0032 |
| time_based | RandomForest | 8 | 8 | 8 | 0 | 0 | 0 | 0 | 8 | n/a | 0.0000 | n/a | 0.0000 |
| time_based | RandomForest | 9 | 112,301 | 110,799 | 1,502 | 50 | 119 | 1,452 | 110,680 | 0.0333 | 0.0011 | 0.2959 | 0.0015 |
| time_based | IsolationForest | 10 | 117,388 | 115,260 | 2,128 | 5 | 992 | 2,123 | 114,268 | 0.0023 | 0.0086 | 0.0050 | 0.0085 |
| time_based | IsolationForest | 11 | 98,099 | 97,835 | 264 | 0 | 821 | 264 | 97,014 | 0.0000 | 0.0084 | 0.0000 | 0.0084 |
| time_based | IsolationForest | 12 | 33,600 | 33,348 | 252 | 0 | 424 | 252 | 32,924 | 0.0000 | 0.0127 | 0.0000 | 0.0126 |
| time_based | IsolationForest | 13 | 93,141 | 92,956 | 185 | 0 | 875 | 185 | 92,081 | 0.0000 | 0.0094 | 0.0000 | 0.0094 |
| time_based | IsolationForest | 14 | 249,280 | 110,582 | 138,698 | 257 | 1,465 | 138,441 | 109,117 | 0.0019 | 0.0132 | 0.1492 | 0.0069 |
| time_based | IsolationForest | 15 | 233,714 | 189,766 | 43,948 | 194 | 2,406 | 43,754 | 187,360 | 0.0044 | 0.0127 | 0.0746 | 0.0111 |
| time_based | IsolationForest | 16 | 220,515 | 116,353 | 104,162 | 1,148 | 6,241 | 103,014 | 110,112 | 0.0110 | 0.0536 | 0.1554 | 0.0335 |
| time_based | IsolationForest | 17 | 4,019 | 4,019 | 0 | 0 | 53 | 0 | 3,966 | n/a | 0.0132 | 0.0000 | 0.0132 |
| time_based | IsolationForest | 8 | 8 | 8 | 0 | 0 | 1 | 0 | 7 | n/a | 0.1250 | 0.0000 | 0.1250 |
| time_based | IsolationForest | 9 | 112,301 | 110,799 | 1,502 | 0 | 1,091 | 1,502 | 109,708 | 0.0000 | 0.0098 | 0.0000 | 0.0097 |

## 9. Artifacts

- Models: `models/v1_full`
- Feature list: `reports/feature_list_v1_full.md`
- Registry: `models/v1/registry.json`
- Error tables: `error_by_label.csv`, `error_by_protocol.csv`, `error_by_day.csv`, `error_by_hour.csv`
