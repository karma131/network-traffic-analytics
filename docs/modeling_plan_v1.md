# Modeling Plan — Baseline v1

> **Trạng thái:** hoàn tất baseline v1 · **Ngày:** 2026-10-26
> **Module:** `attack_detection/` · **Notebook:** `notebooks/02_baseline_models_v1.ipynb`
> **Config:** `configs/ml_baseline_config.yaml` · **Artifacts:** `models/v1/`
> **Dataset mặc định:** `data/sample/cicids2017_sample.csv` (31.193 dòng)

---

## 1. Mục tiêu

Chốt một **baseline tái lập được** cho bài toán phát hiện xâm nhập CIC-IDS2017 trước khi
đầu tư vào feature engineering, hyperparameter tuning và triển khai.

Baseline v1 phải trả lời được:

1. Có nhãn thì **supervised classification** có phải lựa chọn chính không?
2. **Anomaly detection** có bổ sung giá trị gì cho tấn công chưa thấy?
3. **Feature set** nào là tối thiểu nhưng đủ, và loại gì để tránh leakage?
4. **Split** nào phản ánh trung thực khả năng triển khai?
5. **Metric** nào dùng để ra quyết định khi dữ liệu mất cân bằng?
6. **Pipeline** nào được lưu để tái sử dụng cho inference?

## 2. Câu hỏi quyết định

| Câu hỏi | Quyết định trong v1 | Căn cứ |
|---|---|---|
| Bài toán chính | Supervised binary classification | Có `label_binary` cho 100% dòng; 14 loại tấn công |
| Model chính | RandomForest | Recall cao nhất ở FPR ≤ 1% trên cả hai split |
| Model diễn giải | LogisticRegression | Baseline tuyến tính, dễ giải thích, cần calibration |
| Model bổ sung | IsolationForest | Bắt 75% Infiltration trên time split; supervised bỏ sót hoàn toàn |
| Target | `label_binary` (0/1) | Nhị phân rõ ràng; multi-class chưa đủ mẫu cho lớp hiếm |
| Feature set | 66 flow features | Loại ID/IP/timestamp/nhãn, 10 hằng số, 1 cột trùng |
| Split | Random stratified + Time-based | Random để chọn model; time-based để đo tấn công chưa thấy |
| Metric chính | Recall@FPR≤1%, PR-AUC, per-attack recall | Accuracy/F1 bị lật bởi class imbalance |
| Threshold | F2 tối đa với FPR ≤ 1% (supervised); phân vị 99% benign (IF) | Gắn với ngân sách alert của SOC |

## 3. Dữ liệu và phạm vi

| Mục | Giá trị |
|---|---|
| Dataset | CIC-IDS2017, biến thể TrafficLabelling (UNB) |
| Unit of analysis | Network flow (CICFlowMeter) |
| Sample dùng cho v1 | 31.193 dòng × 88 cột |
| Full dataset (v2) | 2.830.540 dòng × 89 cột |
| Target | `label_binary`: `0 = BENIGN`, `1 = ATTACK` |
| Số nhãn tấn công | 14 (BENIGN + 14 = 15 lớp `label_raw`) |
| Khoảng thời gian | 2017-07-03 → 2017-07-07 |

> **Cảnh báo sample:** sample lấy tối đa 3.000 dòng/loại tấn công, nên có
> **90,4% ATTACK**; toàn dataset chỉ **19,7% ATTACK**. Mọi con số dưới đây là
> baseline kỹ thuật, **không phải benchmark triển khai**.

## 4. Định nghĩa bài toán

Cho một flow $x \in \mathbb{R}^{66}$, dự đoán:

$$
\hat{y} =
\begin{cases}
1 & \text{nếu } s(x) \ge \tau \\
0 & \text{ngược lại}
\end{cases}
$$

Trong đó $s(x)$ là xác suất ATTACK (supervised) hoặc anomaly score (IsolationForest),
và $\tau$ là threshold chọn trên validation theo ngân sách FPR.

## 5. Baseline v1

| ID | Model | Loại | Train trên | Vai trò |
|---|---|---|---|---|
| B0 | `DummyClassifier(strategy="most_frequent")` | Baseline đối chứng | Toàn bộ train | Chứng minh accuracy/F1 gây hiểu nhầm |
| B1 | `LogisticRegression(class_weight="balanced")` | Supervised tuyến tính | Inner-train | Baseline diễn giải, tham chiếu đơn giản |
| B2 | `RandomForestClassifier(class_weight="balanced_subsample")` | Supervised phi tuyến | Inner-train | Model chính của baseline |
| B3 | `IsolationForest` | Unsupervised | **Chỉ BENIGN** inner-train | Lớp bổ sung cho tấn công chưa thấy / drift |

Hyperparameter v1 (chưa tune, cố định trong config):

| Model | Tham số |
|---|---|
| LogisticRegression | `C=1.0`, `max_iter=3000`, `class_weight="balanced"` |
| RandomForest | `n_estimators=300`, `min_samples_leaf=2`, `max_features="sqrt"`, `class_weight="balanced_subsample"` |
| IsolationForest | `n_estimators=300`, `contamination="auto"` |

## 6. Feature contract

### 6.1. Kết quả

| Chỉ số | Giá trị |
|---|---:|
| Tổng số cột | 88 |
| Cột numeric | 81 |
| Ứng viên numeric sau loại ID/nhãn | 79 |
| **Feature được chọn** | **66** |
| Cột bị loại khỏi X | 22 |

### 6.2. Nhóm feature

| Nhóm | Số feature | RF importance share |
|---|---:|---:|
| `packet_length` | 16 | 40,07% |
| `header_subflow_window` | 10 | 21,25% |
| `inter_arrival_time` | 14 | 17,40% |
| `flow_counters` | 10 | 15,21% |
| `active_idle` | 8 | 4,70% |
| `tcp_flags` | 8 | 1,36% |

### 6.3. Loại bỏ để tránh leakage / nhiễu

| Nhóm bị loại | Cột | Lý do |
|---|---|---|
| Identifier / địa chỉ / thời gian | `flow_id`, `source_ip`, `source_port`, `destination_ip`, `timestamp` | Định danh testbed, dễ memorization; timestamp dùng để split |
| Nhãn / provenance | `label_raw`, `label_binary`, `source_file`, `capture_day` | Target leakage |
| Context tùy chọn | `destination_port`, `protocol` | Có thể là shortcut của testbed; chỉ dùng ở ablation |
| **Zero-variance (cố định)** | 10 cột bulk/TCP-flag | Không mang thông tin |
| Trùng lặp | `fwd_header_length_1` | Giống hệt `fwd_header_length` |

### 6.4. Feature contract cố định (quan trọng)

Danh sách loại bỏ **không phụ thuộc dữ liệu** — khai báo trong
`configs/ml_baseline_config.yaml → features.always_drop`:

```yaml
always_drop:
  - bwd_psh_flags        - fwd_avg_bytes_bulk     - bwd_avg_bytes_bulk
  - fwd_urg_flags        - fwd_avg_packets_bulk   - bwd_avg_packets_bulk
  - bwd_urg_flags        - fwd_avg_bulk_rate      - bwd_avg_bulk_rate
  - cwe_flag_count
```

**Vì sao phải cố định?** Nếu để logic "drop cột hằng số" tự quyết định theo từng
dataset thì:

| Dataset | Cột | Cột hằng số | Feature |
|---|---:|---:|---:|
| `cicids2017_sample.csv` | 88 | 10 | **66** |
| `clean_cicids2017.parquet` | 89 | 8 | 68 |

`cwe_flag_count` và `fwd_urg_flags` hằng số trong sample nhưng có vài giá trị khác 0
trong full data. Chênh 2 feature khiến **model sample và model full không cùng
không gian đặc trưng** → không so sánh được, và artifact không hoán đổi được.

Với `always_drop`, cả hai dataset đều cho **đúng 66 feature**, cùng thứ tự. Notebook
Kaggle dùng cùng danh sách (`ALWAYS_DROP`) nên kết quả trên Kaggle cũng khớp.

> **Khác biệt schema nhỏ:** sample có 88 cột, parquet có 89 cột — sample thiếu
> `attack_type` (nhãn multi-class chuẩn hoá). Baseline chỉ dùng `label_raw` và
> `label_binary` nên không ảnh hưởng; `attack_type` vẫn bị loại khỏi X ở cả hai.

> Nếu một dataset có thêm cột hằng số ngoài danh sách, notebook in
> `LƯU Ý: N feature hằng số trong dataset này nhưng vẫn giữ để khớp contract`
> thay vì âm thầm đổi số feature.

Danh sách đầy đủ kèm missing/negative/importance: **`reports/feature_list_v1.md`**.
Bản máy đọc: `models/v1/feature_list.json` và `models/v1/feature_importance.csv`.

## 7. Preprocessing và lưu pipeline

```text
Raw features
   │
   ▼
SanitizeNumeric          # negative (sentinel -1, duration/IAT âm) và ±Inf → NaN
   │
   ▼
SimpleImputer(median)    # xử lý missing, không drop dòng
   │
   ▼
log1p                    # giảm skew duration/bytes/packets
   │
   ▼
StandardScaler           # chỉ cho LogisticRegression
   │
   ▼
Estimator
```

**Vì sao sanitize nằm trong pipeline?**

* CICFlowMeter có sentinel `-1` ở `init_win_bytes_*` và giá trị âm bất hợp lệ.
* `flow_bytes_s` / `flow_packets_s` có `+Inf` khi duration = 0.
* Nếu chỉ clean ở notebook, inference thật sẽ khác training. Đưa vào pipeline bảo đảm
  **train/inference nhất quán** và artifact tự chứa.

**Lưu pipeline**

| Artifact | Nội dung |
|---|---|
| `models/v1/preprocessing_pipeline.joblib` | `sanitize + imputer + log1p`, fit trên train của `random_stratified` |
| `models/v1/{split}/{model}.joblib` | Pipeline đầy đủ `preprocessing + estimator` + threshold + metadata |
| `models/v1/{split}/{model}.joblib.meta.json` | Metadata không chứa pickle |

## 8. Split protocol

| Split | Train | Test | Mục đích |
|---|---:|---:|---|
| `random_stratified` | 24.954 | 6.239 | Đo khả năng học họ tấn công **đã thấy** |
| `time_based` | 19.836 (03–05/07) | 11.357 (06–07/07) | Đo khả năng phát hiện họ tấn công **chưa thấy** |

Time-based test chứa 7 họ tấn công không có trong train:
PortScan, DDoS, Bot, Web Attack Brute Force, Web Attack XSS, Web Attack SQL Injection,
Infiltration. Đây là stress test có chủ đích, không phải lỗi thiết kế.

**Không dùng `flow_id` để group split:** `flow_id` không unique (23.072 ID cho 31.193 flow),
22 nhóm trộn BENIGN/ATTACK và 3.293 nhóm trộn nhiều `label_raw`.

## 9. Threshold protocol

| Model | Cách chọn threshold | Ghi chú |
|---|---|---|
| Supervised | Tối đa **F2** trên validation với ràng buộc **FPR ≤ 1%**, sau đó refit trên toàn bộ train | Threshold đóng băng trước khi đánh giá test |
| IsolationForest | Phân vị **99%** score của benign validation | Tương ứng ngân sách FPR 1% |
| Dummy | Cố định 0,5 | Chỉ để đối chứng |

**Actual FPR luôn được báo cáo.** Threshold chọn trên validation 25% không bảo đảm
FPR test ≤ 1% do biến thiên mẫu hữu hạn; ví dụ LogisticRegression đạt FPR test 1,33%.
Đây là hành vi bình thường, không phải leakage. v2 sẽ dùng cross-fitted threshold.

## 10. Metric và acceptance gates

### 10.1. Metric chính

| Metric | Ý nghĩa | Vì sao chọn |
|---|---|---|
| **Recall @ FPR ≤ 1%** | Tỷ lệ tấn công bắt được trong ngân sách alert | Gắn với năng lực SOC |
| **PR-AUC** (so với prevalence) | Chất lượng ranking lớp ATTACK | Không bị chi phối bởi lớp đa số |
| **Per-attack recall** | Recall từng họ tấn công | Phát hiện model bỏ sót cả một họ |
| **Actual FPR / alert rate** | Tải alert thực tế | Kiểm soát false positive |
| Precision, F1, F2 | Cân bằng precision-recall | Metric phụ |

**Không dùng accuracy làm metric chính:** model đoán tất cả ATTACK đạt 90,38% accuracy
trên sample nhưng FPR = 100% và bỏ sót toàn bộ benign.

### 10.2. Acceptance gates v1

| Gate | Ngưỡng | Kết quả | Trạng thái |
|---|---|---:|---|
| G1 — Feature contract | 66 feature, không có ID/nhãn/timestamp trong X | 66 | ✅ |
| G2 — RF random split | Recall ≥ 0,99 và FPR ≤ 0,02 | 0,9949 / 0,0100 | ✅ |
| G3 — RF time split | Recall ≥ 0,15 và FPR ≤ 0,02 | 0,2132 / 0,0153 | ✅ |
| G4 — Precision RF | ≥ 0,95 trên cả hai split | 0,9989 / 0,9918 | ✅ |
| G5 — IF Infiltration | Recall ≥ 0,50 trên time split | 0,7500 | ✅ (n=36) |
| G6 — Artifact reload | Predictions khớp tuyệt đối | `True` | ✅ |
| G7 — Per-attack report | Đủ 14 nhãn tấn công | 14 | ✅ |

## 11. Kết quả baseline v1

> **Hai lần chạy, hai mục đích khác nhau:**
>
> | Lần chạy | Dataset | Train | Artifacts |
> |---|---|---:|---|
> | **v1 (sample)** | 31.193 dòng | đầy đủ | `models/v1/` |
> | **v1_full** | **2.830.540 dòng** | cap 300k | `models/v1_full/` |
>
> Sample có 90,4% ATTACK (bị cắt 3.000 dòng/loại); full có **19,7% ATTACK** như thật.
> Kết quả full là con số nên dùng để báo cáo; sample chỉ để so sánh tương đối.
> Mục 11.1–11.6 dưới đây là **sample**; mục 11.7 là **full dataset**.

### 11.1. Tổng hợp

| Split | Model | Threshold | Accuracy | Precision | Recall | F1 | F2 | PR-AUC | FPR | Alert rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Random | Dummy | 0,500 | 0,9038 | 0,9038 | 1,0000 | 0,9495 | 0,9792 | 0,9038 | 1,0000 | 1,0000 |
| Random | LogisticRegression | 0,856 | 0,7028 | 0,9979 | 0,6726 | 0,8036 | 0,7195 | 0,9957 | 0,0133 | 0,6092 |
| Random | **RandomForest** | 0,594 | **0,9944** | **0,9989** | **0,9949** | **0,9969** | **0,9957** | **1,0000** | **0,0100** | 0,9001 |
| Random | IsolationForest | 0,628 | 0,1611 | 1,0000 | 0,0718 | 0,1340 | 0,0882 | 0,9717 | 0,0000 | 0,0649 |
| Time | Dummy | 0,500 | 0,8965 | 0,8965 | 1,0000 | 0,9454 | 0,9774 | 0,8965 | 1,0000 | 1,0000 |
| Time | LogisticRegression | 0,938 | 0,2661 | 0,9925 | 0,1828 | 0,3087 | 0,2184 | 0,9653 | 0,0119 | 0,1651 |
| Time | **RandomForest** | 0,517 | 0,2930 | **0,9918** | **0,2132** | 0,3510 | 0,2529 | 0,9778 | 0,0153 | 0,1927 |
| Time | IsolationForest | 0,622 | 0,1058 | 0,6588 | 0,0055 | 0,0109 | 0,0069 | 0,9454 | 0,0247 | 0,0075 |

`pr_auc_baseline` (prevalence ATTACK) là **0,9038** cho random split và **0,8965** cho time split.
PR-AUC của mọi model phải được đọc so với hai mốc này.

### 11.2. Recall theo họ tấn công

**Random split — RandomForest gần như hoàn hảo:**

| Nhãn | n test | Recall RF | Recall LR | Recall IF |
|---|---:|---:|---:|---:|
| SSH-Patator | 615 | 0,997 | 0,154 | 0,000 |
| DoS GoldenEye | 613 | 1,000 | 0,791 | 0,000 |
| DoS Hulk | 607 | 0,992 | 0,547 | 0,000 |
| DDoS | 606 | 0,998 | 0,931 | 0,000 |
| FTP-Patator | 606 | 1,000 | 0,762 | 0,000 |
| DoS Slowhttptest | 602 | 0,997 | 0,877 | 0,513 |
| PortScan | 595 | 0,995 | 0,571 | 0,002 |
| DoS slowloris | 560 | 1,000 | 0,918 | 0,157 |
| Bot | 375 | 0,976 | 0,203 | 0,000 |
| Web Attack — Brute Force | 301 | 0,997 | 0,880 | 0,000 |
| Web Attack — XSS | 139 | 0,971 | 0,928 | 0,000 |
| Web Attack — SQL Injection | 11 | 1,000 | 0,091 | 0,000 |
| Infiltration | 8 | 0,750 | 0,125 | 0,750 |
| Heartbleed | 1 | 1,000 | 1,000 | 1,000 |

**Time split — khoảng trống tổng quát hoá:**

| Nhãn | n test | Recall RF | Recall LR | Recall IF |
|---|---:|---:|---:|---:|
| DDoS | 3.000 | 0,624 | 0,618 | 0,004 |
| PortScan | 3.000 | 0,002 | 0,002 | 0,002 |
| Bot | 1.966 | 0,000 | 0,000 | 0,006 |
| Web Attack — Brute Force | 1.507 | 0,147 | 0,000 | 0,000 |
| Web Attack — XSS | 652 | 0,080 | 0,000 | 0,000 |
| Infiltration | 36 | 0,000 | 0,000 | 0,750 |
| Web Attack — SQL Injection | 21 | 0,857 | 0,000 | 0,000 |

SQL Injection có recall 0,857 nhưng chỉ 21 flow; không đủ để kết luận.

### 11.3. Anomaly operating points

| Split | Target FPR | Actual FPR | Recall | Precision | Alert rate |
|---|---:|---:|---:|---:|---:|
| Random | 1% | 0,00% | 0,0718 | 1,0000 | 0,0649 |
| Random | 5% | 5,67% | 0,2745 | 0,9785 | 0,2536 |
| Random | 10% | 11,33% | 0,4510 | 0,9740 | 0,4185 |
| Time | 1% | 2,47% | 0,0055 | 0,6588 | 0,0075 |
| Time | 5% | 5,36% | 0,0819 | 0,9298 | 0,0790 |
| Time | 10% | 10,55% | 0,1882 | 0,9392 | 0,1796 |

### 11.4. Phân tích lỗi theo protocol

| Split | Model | Protocol | Benign | Attack | Recall | FPR |
|---|---|---|---:|---:|---:|---:|
| Random | RandomForest | TCP | 309 | 5.639 | 0,9949 | 0,0194 |
| Random | RandomForest | UDP | 291 | 0 | n/a | 0,0000 |
| Random | LogisticRegression | TCP | 309 | 5.639 | 0,6726 | 0,0259 |
| Random | IsolationForest | TCP | 309 | 5.639 | 0,0718 | 0,0000 |
| Time | RandomForest | TCP | 644 | 10.182 | 0,2132 | 0,0280 |
| Time | RandomForest | UDP | 531 | 0 | n/a | 0,0000 |

**Phát hiện:** sample **không có flow tấn công UDP nào** (1.360 UDP flow đều BENIGN).
Vì vậy `recall = NaN` cho UDP là **thông tin**, không phải lỗi: không thể đánh giá khả năng
phát hiện tấn công UDP trên sample. Trên full dataset, UDP có 999.493 flow nhưng chỉ 1 flow
tấn công — cùng vấn đề. Kết luận: **baseline v1 chỉ đánh giá được tấn công TCP**;
cần bổ sung dữ liệu tấn công UDP (DNS amplification, UDP flood) trước khi triển khai.

### 11.5. Phân tích lỗi theo ngày

| Split | capture_day | Benign | Attack | Recall (RF) | FPR (RF) |
|---|---|---:|---:|---:|---:|
| Random | 2017-07-03 (Mon) | 121 | 0 | n/a | 0,0000 |
| Random | 2017-07-04 (Tue) | 129 | 1.221 | 0,9984 | 0,0000 |
| Random | 2017-07-05 (Wed) | 122 | 2.383 | 0,9971 | 0,0082 |
| Random | 2017-07-06 (Thu) | 101 | 459 | 0,9847 | 0,0297 |
| Random | 2017-07-07 (Fri) | 127 | 1.576 | 0,9918 | 0,0157 |
| Time | 2017-07-06 | 609 | 2.216 | **0,1313** | 0,0197 |
| Time | 2017-07-07 | 566 | 7.966 | **0,2360** | 0,0106 |

Ngày Thứ Năm trên time split có recall chỉ 13,1% — thấp hơn cả Thứ Sáu (23,6%), vì test
Thứ Năm chứa Web Attack và Infiltration với đặc trưng gần benign. FPR khá ổn định
(1,06%–2,97%), nên vấn đề không phải false positive mà là **false negative trên họ tấn công mới**.

### 11.6. Phân tích lỗi theo giờ

| Giờ | N | Benign | Attack | Recall (RF) | FPR (RF) |
|---|---:|---:|---:|---:|---:|
| 08 | 2 | 2 | 0 | n/a | 0,0000 |
| 09 | 1.084 | 77 | 1.007 | 0,9990 | 0,0390 |
| 10 | 2.174 | 89 | 2.085 | 0,9914 | 0,0112 |
| 11 | 738 | 57 | 681 | 0,9971 | 0,0000 |
| 12 | 71 | 30 | 41 | 1,0000 | 0,0333 |
| 13 | 68 | 68 | 0 | n/a | 0,0000 |
| 14 | 1.093 | 74 | 1.019 | 0,9980 | 0,0000 |
| 15 | 423 | 108 | 315 | 0,9841 | 0,0000 |
| 16 | 582 | 91 | 491 | 0,9980 | 0,0110 |
| 17 | 4 | 4 | 0 | n/a | 0,0000 |

Recall/FPR theo giờ khá đồng đều trên random split → không có khung giờ nào model "hỏng".
Các giờ không có attack (08, 13, 17) có `recall = NaN`; đó là do dữ liệu, không phải lỗi.
Giờ 12 có FPR 3,33% nhưng chỉ 30 flow benign → không đủ mẫu để kết luận.

### 11.7. Kết quả trên FULL dataset (2.830.540 dòng)

Chạy bằng `--n-estimators 100`, `train_row_cap=300000`, runtime **256 giây**.
Test **luôn giữ nguyên 100%** (566.108 dòng random / 1.162.065 dòng time).

#### Tổng hợp

| Split | Model | Threshold | Accuracy | Precision | Recall | F1 | PR-AUC | FPR | Alert rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Random | Dummy | 0,500 | 0,8030 | 0,0000 | 0,0000 | 0,0000 | 0,1970 | 0,0000 | 0,0000 |
| Random | LogisticRegression | 0,885 | 0,9599 | 0,9516 | 0,8389 | 0,8917 | 0,9632 | **0,0105** | 0,1737 |
| Random | **RandomForest** | 0,299 | **0,9978** | **0,9908** | **0,9981** | **0,9944** | **0,9996** | **0,0023** | 0,1985 |
| Random | IsolationForest | 0,620 | 0,7915 | 0,1311 | 0,0104 | 0,0193 | 0,4700 | 0,0169 | 0,0156 |
| Time | Dummy | 0,500 | 0,7495 | 0,0000 | 0,0000 | 0,0000 | 0,2505 | 0,0000 | 0,0000 |
| Time | LogisticRegression | 0,929 | 0,8100 | 0,8986 | 0,2725 | 0,4181 | 0,6127 | **0,0103** | 0,0760 |
| Time | **RandomForest** | 0,321 | 0,8186 | **0,9843** | **0,2804** | 0,4364 | **0,8688** | **0,0015** | 0,0714 |
| Time | IsolationForest | 0,618 | 0,7385 | 0,1004 | 0,0055 | 0,0104 | 0,4969 | 0,0165 | 0,0137 |

**Điểm khác biệt lớn so với sample:**

1. **Dummy giờ đạt accuracy 0,8030 nhưng precision/recall = 0** — vì lớp đa số là **BENIGN**
   (80,3%), nên nó đoán tất cả BENIGN và bỏ sót 100% tấn công. Trên sample thì ngược lại
   (ATTACK là đa số) nên Dummy đạt recall 1,0. Đây là minh chứng rõ nhất cho việc
   **không dùng accuracy**.
2. **RandomForest tốt hơn hẳn trên full data**: recall 0,9981 tại FPR **0,23%**
   (sample: 0,9956 tại 1,17%). FPR thấp hơn 5 lần vì benign đa dạng hơn nhiều.
3. **LogisticRegression cải thiện rõ**: recall 0,8389 (sample: 0,6732) — nhiều dữ liệu
   giúp mô hình tuyến tính ổn định hơn.
4. **IsolationForest tệ hơn trên full data**: recall 0,0104 (sample: 0,0718). Vì nó chỉ
   học "bình thường" từ ~240k benign trong cap, trong khi thực tế có 2,27M benign
   → vùng bình thường học được quá hẹp. **Đây là hạn chế của train_row_cap với anomaly model.**

#### Recall theo họ tấn công (full, time split)

| Nhãn | n test | % test attack | Recall RF | TP từ RF |
|---|---:|---:|---:|---:|
| PortScan | 158.930 | 54,6% | **0,001** | 183 |
| DDoS | 128.027 | 44,0% | **0,635** | 81.360 |
| Bot | 1.966 | 0,7% | **0,000** | 0 |
| Web Attack — Brute Force | 1.507 | 0,5% | 0,033 | 50 |
| Web Attack — XSS | 652 | 0,2% | 0,043 | 27 |
| Infiltration | 36 | 0,0% | 0,000 | 0 |
| Web Attack — SQL Injection | 21 | 0,0% | 0,238 | 4 |

> **Phát hiện then chốt:** con số "recall 28,04%" của RandomForest **gây hiểu nhầm**.
> **99,7% true positive đến từ duy nhất DDoS.** PortScan chiếm 54,6% số tấn công
> trong test nhưng recall chỉ 0,1%. Nói cách khác: model **chỉ phát hiện được DDoS**
> trong các họ tấn công mới.
>
> Đây chính là lý do phải luôn đọc **per-attack recall**, không chỉ recall tổng.

#### Anomaly operating points (full)

| Split | Target FPR | Actual FPR | Recall | Precision | Alert rate |
|---|---:|---:|---:|---:|---:|
| Random | 1% | 1,69% | 0,0104 | 0,1311 | 1,56% |
| Random | 5% | 6,02% | **0,3493** | 0,5873 | 11,72% |
| Random | 10% | 10,11% | **0,4306** | 0,5111 | 16,60% |
| Time | 1% | 1,65% | 0,0055 | 0,1004 | 1,37% |
| Time | 5% | 7,13% | **0,1765** | 0,4528 | 9,76% |
| Time | 10% | 12,35% | **0,3155** | 0,4607 | 17,16% |

Ở ngân sách FPR 1%, IsolationForest gần như vô dụng. Nếu nới lên 5–10%, recall tăng
lên 18–43% nhưng alert rate 10–17% — nghĩa là **1 trong 6 flow bị gắn cờ**, không khả thi
cho SOC thật. Đây là lý do anomaly chỉ nên dùng làm **lớp bổ sung có trọng số thấp**.

#### Phân tích lỗi theo protocol (full)

| Split | Model | Protocol | Benign | Attack | Recall | FPR |
|---|---|---|---:|---:|---:|---:|
| Random | RandomForest | TCP | 254.197 | 111.526 | 0,9982 | 0,0041 |
| Random | RandomForest | UDP | 200.051 | 0 | n/a | 0,0000 |
| Random | RandomForest | HOPOPT | 331 | 3 | 0,0000 | 0,0000 |
| Time | RandomForest | TCP | 497.620 | 291.132 | 0,2804 | 0,0026 |
| Time | RandomForest | UDP | 372.579 | 1 | 0,0000 | 0,0000 |
| Random | IsolationForest | HOPOPT | 331 | 3 | 0,6667 | **0,7100** |
| Time | IsolationForest | HOPOPT | 727 | 6 | 1,0000 | **0,6891** |

**Hai phát hiện:**

1. **Toàn bộ tấn công đều là TCP.** UDP có 999.493 flow nhưng chỉ **1 flow tấn công**
   (và 1.696 flow HOPOPT với 9 attack). Vì vậy `recall = NaN`/0 cho UDP là **đúng bản chất
   dữ liệu**, không phải lỗi code. → Baseline v1 **chỉ đánh giá được tấn công TCP**.
2. **IsolationForest gắn cờ 69–71% flow HOPOPT benign** — nghiêm trọng hơn cả TCP.
   Protocol hiếm bị coi là bất thường, đây là false positive hệ thống của anomaly model
   khi protocol đó hiếm trong train.

#### Phân tích lỗi theo ngày (full)

| Split | capture_day | Benign | Attack | Recall (RF) | FPR (RF) |
|---|---|---:|---:|---:|---:|
| Random | 2017-07-03 (Mon) | 105.592 | 0 | n/a | 0,0017 |
| Random | 2017-07-04 (Tue) | 86.465 | 2.768 | 0,9931 | 0,0013 |
| Random | 2017-07-05 (Wed) | 88.084 | 50.734 | 0,9989 | 0,0020 |
| Random | 2017-07-06 (Thu) | 91.353 | 435 | 0,9195 | 0,0035 |
| Random | 2017-07-07 (Fri) | 83.085 | 57.592 | 0,9983 | 0,0029 |
| Time | 2017-07-06 | 456.609 | 2.216 | **0,0375** | 0,0018 |
| Time | 2017-07-07 | 414.317 | 288.923 | **0,2822** | 0,0012 |

Ngày Thứ Năm trên time split chỉ đạt **3,75%** — vì toàn bộ tấn công ngày đó là
Web Attack + Infiltration (đặc trưng gần benign), và benign chiếm 99,5% số flow.
Thứ Sáu đạt 28,22% chủ yếu nhờ DDoS.

**FPR cực thấp và ổn định (0,12%–0,35%)** trên mọi ngày → model **không** bị false positive
theo ngày. Toàn bộ vấn đề là **false negative**.

#### So sánh sample vs full

| Chỉ số (RandomForest) | Sample (31k) | Full (2,83M) | Nhận xét |
|---|---:|---:|---|
| Random recall | 0,9956 | **0,9981** | Full tốt hơn |
| Random FPR | 0,0117 | **0,0023** | Full tốt hơn **5×** |
| Time recall | 0,2118 | **0,2804** | Full tốt hơn |
| Time FPR | 0,0162 | **0,0015** | Full tốt hơn **11×** |
| PR-AUC baseline (random) | 0,9038 | **0,1970** | Khác hoàn toàn |
| IsolationForest recall | 0,0718 | **0,0104** | Full **tệ hơn** (cap benign) |

→ Sample **không đại diện** cho cả metric lẫn kết luận. Luôn báo cáo full.

## 12. Kết luận

1. **RandomForest là model chính của baseline v1.**
   * Full data: recall **99,81%** tại FPR **0,23%** (random split), precision 99,08%.
   * Time split: recall 28,04% tại FPR 0,15%.
   * Nhưng xem điểm 2 — con số 28% cần đọc kèm per-attack recall.
2. **Khoảng trống lớn nhất là tổng quát hoá theo thời gian, và nó tập trung ở PortScan.**
   Trên time split, **99,7% true positive của RandomForest đến từ DDoS** (recall 63,5%);
   PortScan chiếm 54,6% số tấn công nhưng recall chỉ **0,1%**. Bot = 0%.
   → Nói "recall 28%" mà không nói rõ điều này là **báo cáo sai lệch**.
3. **LogisticRegression yếu hơn nhưng không vô dụng**: recall 83,89% (random) / 27,25% (time)
   trên full data — ngang RandomForest ở time split. Vẫn cần calibration trước khi dùng
   xác suất vận hành. Đáng chú ý: LR bắt gần như 0% FTP-Patator và SSH-Patator
   trong khi RF bắt 99,7%/98,8% — pattern của hai họ này là phi tuyến.
4. **IsolationForest KHÔNG thay thế supervised và tệ hơn trên full data**:
   recall 1,04% tại FPR 1,69% (so với sample 7,18%). Nguyên nhân: `train_row_cap=300000`
   khiến nó chỉ thấy ~240k benign trong khi thực tế có 2,27M → vùng "bình thường" quá hẹp.
   Nó cũng gắn cờ **69–71% flow HOPOPT benign** (false positive hệ thống).
   Ở ngân sách FPR 5–10% recall mới lên 18–43% nhưng alert rate 10–17% → không khả thi cho SOC.
5. **Accuracy và F1 đơn lẻ không đủ — bằng chứng định lượng:**
   * Trên full data, Dummy đạt **accuracy 0,8030** nhưng precision = recall = 0
     (đoán tất cả BENIGN vì BENIGN là đa số 80,3%).
   * Trên sample, Dummy đạt **accuracy 0,9038** và recall 1,0
     (đoán tất cả ATTACK vì ATTACK là đa số 90,4%).
   * Cùng một model, hai bộ dữ liệu, hai kiểu "đẹp" khác nhau — cả hai đều vô dụng.
6. **Phân tích lỗi theo protocol/ngày/giờ:**
   * **Toàn bộ tấn công là TCP.** UDP có 999.493 flow nhưng chỉ **1 flow tấn công**
     → baseline v1 chỉ đánh giá được TCP; cần bổ sung dữ liệu UDP attack.
   * **FPR theo ngày cực thấp và ổn định** (0,12%–0,35% trên full) → vấn đề là
     **false negative**, không phải false positive.
   * Recall ngày Thứ Năm trên time split chỉ **3,75%** vì toàn Web Attack + Infiltration.
7. **Sample không đại diện — luôn báo cáo full.**
   Random FPR trên sample cao hơn full **5 lần** (1,17% vs 0,23%);
   time FPR cao hơn **11 lần** (1,62% vs 0,15%);
   PR-AUC baseline khác hoàn toàn (0,9038 vs 0,1970).
8. **Có 2 cách chạy baseline:**
   * Trong repo: `python -m attack_detection.run_baseline` (có registry, artifact joblib).
   * Trên Kaggle: `notebooks/03_kaggle_baseline_v1.ipynb` (1 file tự chứa, không cần repo).
     Hướng dẫn: `docs/kaggle_training_guide.md`.

## 13. Artifacts và tái lập

### 13.1. Artifact inventory

| Đường dẫn | Nội dung |
|---|---|
| `models/v1/preprocessing_pipeline.joblib` | Pipeline tiền xử lý dùng lại |
| `models/v1/random_split/*.joblib` | 3 model cho random split |
| `models/v1/time_split/*.joblib` | 3 model cho time split |
| `models/v1/registry.json` | Registry + SHA-256 + metric tóm tắt |
| `models/v1/run_manifest.json` | Versions, split sizes, config hash, runtime |
| `models/v1/feature_list.json` | 66 feature + nhóm + audit loại cột |
| `models/v1/feature_list.csv` | Feature list dạng bảng (group, missing, invalid, importance) |
| `models/v1/feature_importance.csv` | RF importance |
| `models/v1/metrics_summary.csv` | Bảng metric đầy đủ |
| `models/v1/per_attack_recall.csv` | Recall theo nhãn |
| `models/v1/error_by_label.csv` | TP/FN theo nhãn + false alarm trên BENIGN |
| `models/v1/error_by_protocol.csv` | Recall/FPR theo TCP/UDP/ICMP |
| `models/v1/error_by_day.csv` | Recall/FPR theo ngày thu thập |
| `models/v1/error_by_hour.csv` | Recall/FPR theo giờ trong ngày |
| `models/v1/anomaly_operating_points.csv` | IF operating points |
| `models/v1/split_summary.csv`, `split_composition.csv` | Kiểm tra split |
| `models/v1/README.md` | Hướng dẫn load |
| `reports/feature_list_v1.md` | Feature list cho con người |
| `reports/baseline_v1_results.md` | Kết quả sinh tự động |

**Lần chạy full dataset** sinh cùng cấu trúc trong `models/v1_full/`:

| Đường dẫn | Nội dung |
|---|---|
| `models/v1_full/*` | Toàn bộ artifact như trên, dữ liệu 2.830.540 dòng |
| `models/v1_full/exports/*` | `predictions.csv.gz`, `dashboard.json`, `feature_importance.json`, `alerts.csv`, `demo_model.json` |
| `reports/baseline_v1_full_results.md` | Kết quả full dataset (mục 11.7) |
| `reports/feature_list_v1_full.md` | Feature list trên full dataset |

### 13.2. Lệnh tái lập

```bash
# Tải clean parquet (~348 MB) — cần một lần sau khi clone
python preprocessing/download_data.py --source processed

# Baseline trên sample (mặc định) — sinh models/v1 + reports v1
python -m attack_detection.run_baseline

# Baseline trên full processed dataset (2.830.540 dòng) — ~4,3 phút
# train_row_cap=300000 (trong config) cắt bớt TRAIN, test giữ nguyên 100%
# --n-estimators 100: 100 cây thay vì 300
# Cả hai giá trị được ghi vào run_manifest.json để truy vết
python -m attack_detection.run_baseline \
  --input data/processed/clean_cicids2017.parquet \
  --output-dir models/v1_full \
  --n-estimators 100 \
  --results-report reports/baseline_v1_full_results.md \
  --feature-report reports/feature_list_v1_full.md

# Chỉ split time-based, không ghi artifact
python -m attack_detection.run_baseline --strategy time --no-save

# Unit tests (13 test)
python -m unittest tests.test_ml_baseline -v
```

**Thời gian chạy full dataset** — đo thực tế với `train_row_cap=300000`, `n_estimators=100`:

| Split | Model | Fit time | Train rows |
|---|---|---:|---:|
| random | LogisticRegression | 57,7s | 225.000 |
| random | RandomForest | 40,6s | 225.000 |
| random | IsolationForest | 10,8s | ~45.000 benign |
| time | LogisticRegression | 51,8s | 225.000 |
| time | RandomForest | 41,9s | 225.000 |
| time | IsolationForest | 14,9s | ~45.000 benign |
| **Tổng** | | **256s (~4,3 phút)** | |

Phần lớn thời gian còn lại là đọc parquet (348 MB), build ma trận và tính metric
trên test đầy đủ (566k + 1.162k dòng).

**Nếu bỏ `train_row_cap` (train toàn bộ 2,26M dòng):** đo riêng từng fit cho thấy
LogisticRegression cần ~7,3 phút/fit và **không hội tụ** trong 3000 vòng lbfgs,
RandomForest 100 cây ~5,9 phút/fit. Mỗi split fit 2 lần (inner + refit)
→ tổng **>1 giờ**. Đó là lý do `train_row_cap` mặc định bật.

> **Cảnh báo:** `train_row_cap` ảnh hưởng **không đối xứng**. Supervised chỉ cần đủ mẫu
> nên gần như không mất gì (RF vẫn 99,81% recall). Nhưng IsolationForest chỉ thấy
> ~240k benign thay vì 2,27M → vùng "bình thường" quá hẹp, recall tụt còn 1,04%.
> Nếu muốn đánh giá anomaly nghiêm túc, chạy riêng với `train_row_cap: null`
> và `models.logistic_regression.enabled: false` để bỏ phần tốn thời gian nhất.

Notebook: mở `notebooks/02_baseline_models_v1.ipynb` → **Restart & Run All**.

### 13.3. Chạy trên Kaggle (1 file, không cần repo)

> **Hướng dẫn chi tiết:** [`docs/kaggle_training_guide.md`](kaggle_training_guide.md) —
> upload dataset, cấu hình session, đọc kết quả, xử lý sự cố, tải artifact về máy.

Dùng `notebooks/03_kaggle_baseline_v1.ipynb` — notebook tự chứa toàn bộ code,
không import `attack_detection`.

**Dataset nào?** Repo train trên parquet derive từ **TrafficLabelling** (89 cột, có
`timestamp`/`protocol`). Để Kaggle cho **kết quả giống hệt**, upload chính parquet đó.

| Cách | Dataset | Kết quả |
|---|---|---|
| **A (khuyến nghị)** | Upload `data/processed/clean_cicids2017.parquet` thành private dataset | Khớp 100% với repo |
| B | Kaggle dataset biến thể TrafficLabelling (8 file `Monday-…Friday-…`) | Khớp (time split theo tên file) |
| C | `chethuhn/network-intrusion-dataset` (MachineLearningCVE, 79 cột) | Chạy được nhưng **mất** protocol/giờ |

**Cách A — các bước:**

| Bước | Thao tác |
|---|---|
| 1 | `python preprocessing/download_data.py --source processed` (tải parquet về máy) |
| 2 | Kaggle → **Datasets → New Dataset** → upload parquet → **Create** (Private) |
| 3 | Kaggle → **Create → Notebook** → **File → Import Notebook** → chọn `03_kaggle_baseline_v1.ipynb` |
| 4 | **Add Input** → dataset vừa upload |
| 5 | **Accelerator: None**, **Internet: Off** |
| 6 | `PROFILE = "quick"` để kiểm tra (~1–3 phút), rồi `"full"` cho kết quả thật |
| 7 | **Save Version → Save & Run All** — output ở `/kaggle/working/models_v1/` |

Notebook tự dò dataset và xử lý khác biệt giữa hai biến thể:

| Khác biệt | Cách notebook xử lý |
|---|---|
| Tên cột có dấu cách (`" Destination Port"`) | Strip + snake_case tự động |
| 8 file CSV theo ngày | Đọc và ghép tất cả; `capture_day` suy từ tên file |
| Nhiều biến thể trong cùng input (trùng tên file) | In cảnh báo, chỉ dùng 1 thư mục (tránh nhân đôi dòng) |
| Không có `timestamp` (bản MachineLearningCVE) | Time split dựa trên tên file; bỏ phân tích theo giờ |
| Không có `protocol` | Bỏ phân tích protocol, báo rõ |
| Không có `flow_id` | Bỏ cột, không ảnh hưởng feature set |
| Encoding lỗi ở file Thursday | Thử `utf-8` → `cp1252` → `latin-1` |
| Parquet 89 cột | Đọc trực tiếp; đầy đủ protocol + timestamp + giờ |

Artifact sinh ra trên Kaggle: `models_v1/{random_split,time_split}/*.joblib`,
`registry.json`, `run_manifest.json`, `metrics_summary.csv`, `per_attack_recall.csv`,
`error_by_{label,protocol,capture_day,hour}.csv`, `feature_list.{csv,json}`,
`predict_example.py`, và `cicids_baseline_v1.zip`.

### 13.4. Load model

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))  # repo root, để import attack_detection

import joblib
import pandas as pd

payload = joblib.load("models/v1/random_split/random_forest.joblib")
pipeline = payload["pipeline"]
features = payload["feature_names"]
threshold = payload["threshold"]

df = pd.read_csv("data/sample/cicids2017_sample.csv")
scores = pipeline.predict_proba(df[features])[:, 1]
is_attack = scores >= threshold
```

## 14. Rủi ro và hạn chế

| Rủi ro | Ảnh hưởng | Giảm thiểu |
|---|---|---|
| Sample 90,4% attack | Metric lạc quan so với full data 19,7% | Chạy lại trên full parquet trước khi báo cáo |
| Chỉ 3.000 benign | IsolationForest học vùng bình thường quá hẹp | Full data có 2,27 triệu benign |
| Rất ít benign ở một số biến thể | IsolationForest học vùng bình thường quá hẹp | Full data có 2,27 triệu benign |
| Sample không có tấn công UDP | Không đánh giá được nhánh UDP | Bổ sung dữ liệu UDP attack (DNS amplification, UDP flood) |
| Threshold lệch sau validation | Actual FPR có thể vượt 1% | Cross-fitted threshold; báo cáo actual FPR |
| Tấn công chưa thấy | Recall sụp trên time split | Hybrid + monitoring + retraining |
| Class imbalance | Accuracy/F1 gây hiểu nhầm | Bộ metric chống imbalance |
| Joblib gắn sklearn version | Artifact có thể không load được sau upgrade | Pin version; lưu `sklearn_version` trong payload |
| CIC-IDS2017 là testbed | Không đại diện Internet thật | Không tuyên bố hiệu năng production |
| Không có payload | Không phát hiện tấn công ở tầng nội dung | Kết hợp log/packet nếu có |

## 15. Backlog v2

1. Chạy full dataset và cập nhật `models/v2` + báo cáo kết quả.
2. Cross-fitted (out-of-fold) threshold để actual FPR sát ngân sách.
3. Calibration xác suất (Platt/isotonic) cho LR và RF.
4. Hyperparameter search có kiểm soát; permutation importance.
5. Missing indicator cho sentinel `-1` của `init_win_bytes_*`.
6. Hybrid score: supervised + anomaly + rule guard cho PortScan/Bot.
7. Multi-class sau khi gộp lớp hiếm hoặc có đủ mẫu.
8. Drift monitoring, retraining định kỳ, dashboard alert rate.
9. Đóng gói inference service với schema validation và versioned registry.
10. Temporal aggregation (flow → phút/giờ) để bắt tấn công kéo dài.
11. **Bổ sung đánh giá tấn công UDP** — hiện sample không có flow tấn công UDP nào.

## 16. Tham chiếu

* `configs/ml_baseline_config.yaml` — cấu hình duy nhất.
* `reports/feature_list_v1.md` — feature list và audit.
* `reports/baseline_v1_results.md` — kết quả + phân tích lỗi tự động.
* `models/v1/README.md` — artifact contract và cách load.
* `attack_detection/README.md` — kiến trúc package và CLI.
* `notebooks/03_kaggle_baseline_v1.ipynb` — notebook 1 file cho Kaggle.
* `preprocessing/download_data.py` — tải clean parquet (`--source processed`).
* `configs/dataset_config.yaml` — data contract gốc.
* `reports/data_dictionary.md` — định nghĩa 89 cột clean.
* `docs/data_contract.md` — contract tầng analytics.
* Sharafaldin, Lashkari, Ghorbani — *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization* (ICISSP 2018).
