# API & Output Contract — IDS Baseline v1

> **Schema version:** `1.0`
> **Producer:** `attack_detection.export` / `notebooks/03_kaggle_baseline_v1.ipynb` (section 15)
> **Consumer:** dashboard, REST API, batch jobs
> **Nguồn:** `docs/modeling_plan_v1.md`, `reports/baseline_v1_full_results.md`

Hợp đồng này định nghĩa **chính xác** những gì hệ thống xuất ra để dashboard/API
không phải tự suy luận. Mọi thay đổi breaking phải tăng `schema_version`.

---

## 1. Quyết định chọn baseline cho demo

### 1.1. Model phục vụ demo

| Vai trò | Model | Split | Lý do |
|---|---|---|---|
| **Primary** (chính) | `random_forest` | `random_stratified` | Recall cao nhất ở ngân sách FPR thấp trên **cả hai** split |
| **Secondary** (bổ sung) | `isolation_forest` | `random_stratified` | Chỉ dùng làm tín hiệu phụ cho tấn công chưa thấy |
| Không dùng cho demo | `logistic_regression` | — | Recall thấp hơn rõ rệt; giữ làm baseline diễn giải |

**Bằng chứng từ lần chạy full dataset (2.830.540 dòng, Kaggle, 600k train cap):**

| Model | Random recall | Random FPR | Time recall | Time FPR | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| **RandomForest** | **0,9983** | **0,0017** | **0,2800** | **0,0009** | 0,9999 |
| LogisticRegression | 0,8372 | 0,0095 | 0,2713 | 0,0099 | 0,9916 |
| IsolationForest | 0,0075 | 0,0103 | 0,0011 | 0,0332 | 0,8322 |

RandomForest thắng ở mọi trục: recall cao hơn 16 điểm, FPR thấp hơn **5,6 lần**.
Precision 0,9929 nghĩa là **cứ 100 alert thì 99 là tấn công thật** — điều kiện để
SOC không bỏ qua cảnh báo.

### 1.2. Vì sao vẫn giữ IsolationForest

Trên time split, có **một họ tấn công mà supervised bỏ sót hoàn toàn**:

| Nhãn | n test | RandomForest | IsolationForest |
|---|---:|---:|---:|
| Infiltration | 36 | **0,000** | **0,778** |

Vì vậy `low` severity được định nghĩa là *"supervised không gắn cờ nhưng anomaly gắn cờ"* —
đây là kênh duy nhất bắt được Infiltration trong demo.

### 1.3. Giới hạn phải nêu rõ khi demo

| Giới hạn | Bằng chứng |
|---|---|
| Recall time split 28% **chủ yếu nhờ DDoS** | DDoS recall 0,635; PortScan 0,001; Bot 0,000 |
| Chỉ đánh giá được **TCP** | UDP có 999.493 flow nhưng chỉ 1 flow tấn công |
| Severity **không phải xác suất hiệu chuẩn** | Chưa calibration (Platt/isotonic) |
| Attribution là **surrogate**, không phải SHAP | `importance × |z-score|` |

---

## 2. Artifact contract

### 2.1. Model artifact (`.joblib`)

Mỗi file là một `dict` pickle. **Pipeline bao gồm cả preprocessing** nên chỉ cần
`joblib.load` là dùng được.

| Key | Kiểu | Bắt buộc | Ý nghĩa |
|---|---|---|---|
| `pipeline` | sklearn `Pipeline` | ✅ | `SimpleImputer(median) → log1p → [StandardScaler] → estimator` |
| `feature_names` | `list[str]` | ✅ | **66 feature, đúng thứ tự** — không được đổi |
| `threshold` | `float` | ✅ | Operating point đã đóng băng |
| `threshold_info` | `dict` | ✅ | `{method, validation_fpr, validation_recall}` |
| `task` | `"supervised"` \| `"unsupervised"` | ✅ | Quyết định cách lấy score |
| `split` | `str` | ✅ | `random_stratified` \| `time_based` |
| `model_name` | `str` | ✅ | `random_forest`, `logistic_regression`, `isolation_forest` |
| `display_name` | `str` | ✅ | Tên hiển thị |
| `training_rows` | `int` | ✅ | Số dòng dùng để fit (benign-only với IF) |
| `training_scope` | `str` | ⬜ | `benign_only` (chỉ IsolationForest) |
| `sklearn_version` | `str` | ✅ | Để kiểm tra tương thích khi load |
| `config_hash` | `str` | ✅ | SHA-256 của config đã dùng |
| `generated_at` | ISO-8601 | ✅ | Thời điểm tạo |

**Cách lấy score — khác nhau theo `task`:**

```python
import joblib, numpy as np

payload = joblib.load("models_v1/random_split/random_forest.joblib")
pipeline, features = payload["pipeline"], payload["feature_names"]

# BẮT BUỘC: mask âm/Inf giống hệt training
X = df[features].to_numpy(dtype=np.float32, copy=True)
X[~np.isfinite(X)] = np.nan
X[X < 0] = np.nan

if payload["task"] == "unsupervised":
    prep = pipeline[:-1]
    score = -pipeline.named_steps["model"].score_samples(prep.transform(X))
else:
    score = pipeline.predict_proba(X)[:, 1]

is_attack = score >= payload["threshold"]
```

> **Không dùng `pipeline.predict()`** — nó áp threshold mặc định 0,5, khác threshold
> vận hành đã chọn theo ngân sách FPR.

### 2.2. `demo_model.json`

Chốt model phục vụ demo. Dashboard/API đọc file này thay vì hard-code.

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-11-02T10:00:00+00:00",
  "serving_split": "random_stratified",
  "primary_model": {
    "name": "random_forest",
    "task": "supervised",
    "artifact": "random_split/random_forest.joblib",
    "threshold": 0.3207,
    "reason": "Recall cao nhất ở ngân sách FPR thấp trên cả hai split; precision >= 0.99 nên alert đáng tin."
  },
  "anomaly_model": {
    "name": "isolation_forest",
    "task": "unsupervised",
    "artifact": "random_split/isolation_forest.joblib",
    "threshold": 0.6226,
    "role": "secondary signal for unseen attacks (Infiltration), not a replacement"
  },
  "severity_rules": {
    "critical": "probability >= 0.9",
    "high": "0.7 <= probability < 0.9",
    "medium": "flagged and probability < 0.7",
    "low": "not flagged by supervised but flagged by anomaly",
    "none": "not flagged"
  },
  "feature_count": 66,
  "severity_counts": {"none": 446130, "low": 7622, "medium": 1225,
                      "high": 1160, "critical": 109971},
  "files": {
    "predictions": "predictions.csv.gz",
    "dashboard": "dashboard.json",
    "feature_importance": "feature_importance.json",
    "alerts": "alerts.csv"
  }
}
```

| Field | Kiểu | Ý nghĩa |
|---|---|---|
| `serving_split` | `str` | Split dùng để chấm điểm |
| `primary_model.threshold` | `float` | Ngưỡng supervised — **bắt buộc dùng**, không dùng 0,5 |
| `anomaly_model.threshold` | `float` | Ngưỡng anomaly |
| `severity_rules` | `dict[str,str]` | Mô tả bằng chữ để hiển thị tooltip |
| `files` | `dict[str,str]` | Tên file tương đối trong cùng thư mục |

---

## 3. `predictions.csv.gz` — bảng chi tiết từng flow

Một dòng = một network flow trong tập test. Gzip CSV, encoding UTF-8 (có BOM).

### 3.1. Cột bắt buộc

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `predicted_attack` | `int` 0/1 | Kết quả phân loại theo `threshold_primary` |
| `attack_probability` | `float` [0,1] | Xác suất ATTACK từ primary model |
| `anomaly_score` | `float` | `-score_samples`; **càng cao càng bất thường** |
| `anomaly_flag` | `int` 0/1 | `anomaly_score >= threshold_anomaly` |
| `severity` | `str` | `none` \| `low` \| `medium` \| `high` \| `critical` |
| `model_primary` | `str` | Tên model đã dùng |
| `model_anomaly` | `str` | Tên anomaly model |
| `split` | `str` | Split nguồn |
| `threshold_primary` | `float` | Ngưỡng đã áp |
| `threshold_anomaly` | `float` | Ngưỡng anomaly đã áp |
| `schema_version` | `str` | `"1.0"` |

### 3.2. Cột optional (có khi dataset là TrafficLabelling)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `flow_id` | `str` | Không unique — **không dùng làm primary key** |
| `timestamp` | ISO-8601 | Thời điểm bắt đầu flow |
| `capture_day` | `date` | `2017-07-03` … `2017-07-07` |
| `hour` | `int` 0–23 | Suy từ `timestamp` |
| `source_ip` / `destination_ip` | `str` | IP |
| `source_port` / `destination_port` | `int` | Port |
| `protocol` | `int` | 6=TCP, 17=UDP, 0=HOPOPT |
| `protocol_name` | `str` | `TCP` \| `UDP` \| `HOPOPT` \| `UNKNOWN` |
| `service_name` | `str` | `HTTP`, `HTTPS`, `DNS`, `SSH`, `FTP`, `Other`… |

### 3.3. Cột ground truth — **chỉ có trong demo/eval**

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `attack_true` | `int` 0/1 | Nhãn thật |
| `attack_type_true` | `str` | `BENIGN`, `DoS Hulk`, `PortScan`, … |
| `is_correct` | `int` 0/1 | `predicted_attack == attack_true` |

> **Production không có 3 cột này.** Dashboard phải kiểm tra sự tồn tại trước khi
> vẽ confusion matrix hoặc recall. Trong `dashboard.json`, các metric này chỉ xuất hiện
> khi có ground truth.

### 3.4. Ví dụ

```csv
flow_id,timestamp,source_ip,destination_ip,destination_port,service_name,protocol_name,attack_probability,anomaly_score,severity,predicted_attack,attack_true,attack_type_true,is_correct,...
172.16.0.1-192.168.10.50-32776-80-6,2017-07-05T10:08:00,172.16.0.1,192.168.10.50,80,HTTP,TCP,0.9987,0.6312,critical,1,1,DoS slowloris,1,...
```

---

## 4. `dashboard.json` — payload cho trang tổng quan

Một file, đọc một lần là đủ vẽ toàn bộ trang overview.

### 4.1. Cấu trúc cấp cao

| Key | Kiểu | Ý nghĩa |
|---|---|---|
| `schema_version` | `str` | `"1.0"` |
| `generated_at` | ISO-8601 | Thời điểm sinh |
| `split` | `str` | Split đã chấm điểm |
| `dataset` | `object` | `{variant, path, rows, n_features}` |
| `models` | `array` | Model + metric của split này |
| `summary` | `object` | Số liệu tổng hợp (xem 4.2) |
| `kpi_cards` | `array` | Card hiển thị, đã format sẵn |
| `breakdowns` | `object` | 5 bảng phân tích (xem 4.3) |
| `score_distribution` | `object` | Histogram anomaly score |
| `probability_distribution` | `object` | Histogram xác suất |
| `feature_importance` | `object` | Trùng nội dung `feature_importance.json` |
| `alerts` | `object` | Top flow rủi ro cao + attribution |
| `thresholds` | `object` | Ngưỡng đã dùng |
| `anomaly_operating_points` | `array` | Recall tại FPR 1/5/10% |

### 4.2. `summary`

Luôn có:

| Field | Kiểu | Ý nghĩa |
|---|---|---|
| `rows` | `int` | Số flow đã chấm |
| `flagged` | `int` | Số flow bị gắn cờ |
| `flag_rate` | `float` | `flagged / rows` |
| `anomaly_flagged` | `int` | Số flow anomaly gắn cờ |
| `anomaly_flag_rate` | `float` | Tỷ lệ anomaly flag |
| `mean_attack_probability` | `float` | Trung bình xác suất |
| `severity_counts` | `object` | `{none, low, medium, high, critical}` |

Chỉ có khi **có ground truth**:

| Field | Kiểu | Ý nghĩa |
|---|---|---|
| `benign` / `attack` | `int` | Số flow thật |
| `attack_pct` | `float` | % tấn công |
| `tp` / `fp` / `fn` / `tn` | `int` | Confusion matrix |
| `recall` / `fpr` / `precision` / `f1` | `float` | Metric |

### 4.3. `breakdowns`

Năm bảng, mỗi bảng là `array[object]`:

| Key | Group field | Nội dung |
|---|---|---|
| `by_label` | `label_raw` | 15 nhãn tấn công |
| `by_protocol` | `protocol` | TCP / UDP / HOPOPT |
| `by_day` | `capture_day` | 5 ngày |
| `by_hour` | `hour` | 8–17 |
| `by_severity` | `severity` | 5 band |

Mỗi phần tử có:

```json
{
  "label_raw": "DoS Hulk", "n": 46407, "flagged": 46360,
  "alert_rate": 0.99898,
  "benign": 0, "attack": 46407,
  "tp": 46360, "fp": 47, "fn": 47, "tn": 0,
  "recall": 0.99899, "fpr": null, "precision": 0.99899
}
```

**Quy ước quan trọng:**

- `recall = null` khi nhóm **không có flow tấn công** (ví dụ UDP) — **không phải 0**.
  Dashboard phải hiển thị `n/a`, không vẽ cột 0.
- `fpr = null` khi nhóm **không có flow benign**.
- `by_severity` **cố ý không có** `recall`/`fpr` — severity suy ra từ prediction nên
  các metric đó là vòng tròn logic. Nó chỉ có `n`, `share`, `attack`, `benign`, `attack_pct`.

### 4.4. `kpi_cards`

Render trực tiếp, không cần format thêm:

```json
[
  {"id": "flows", "label": "Flows scored", "value": 566108, "format": "int"},
  {"id": "flag_rate", "label": "Alert rate", "value": 0.198471, "format": "percent"},
  {"id": "recall", "label": "Recall", "value": 0.998135, "format": "ratio"}
]
```

| `format` | Cách hiển thị |
|---|---|
| `int` | `566,108` |
| `percent` | `19,85%` |
| `ratio` | `0,9981` |

### 4.5. `score_distribution` / `probability_distribution`

Histogram dùng **chung một mảng `edges`** để hai series thẳng hàng:

```json
{
  "edges": [0.541, 0.544, 0.547, "..."],
  "benign": [120, 340, "...", 8],
  "attack": [0, 12, "...", 109971]
}
```

`len(edges) == len(benign) + 1`. Dashboard vẽ bar với `x = edges[:-1]`.

### 4.6. `alerts`

```json
{
  "top_flagged": [
    {
      "flow_id": "...", "timestamp": "2017-07-05T10:08:00",
      "source_ip": "172.16.0.1", "destination_ip": "192.168.10.50",
      "destination_port": 80, "service_name": "HTTP", "protocol_name": "TCP",
      "attack_probability": 0.9987, "anomaly_score": 0.6312,
      "severity": "critical", "predicted_attack": 1,
      "attack_type_true": "DoS slowloris",
      "top_features": [
        {"feature": "min_packet_length", "group": "packet_length",
         "value": 0.0, "contribution": 0.2134}
      ]
    }
  ],
  "explanation": {
    "method": "importance_x_abs_zscore",
    "note": "Approximate surrogate, not SHAP. Ranking only.",
    "explained_flows": 100
  }
}
```

`top_flagged` có tối đa 50 phần tử, sắp xếp giảm dần theo `attack_probability`.
`top_features` chỉ có ở 100 flow đầu và **chỉ để xếp hạng** — nhãn `method` nói rõ
đó không phải SHAP.

---

## 5. `feature_importance.json`

```json
{
  "schema_version": "1.0",
  "method": "random_forest_gini",
  "n_features": 66,
  "top20_share": 0.726,
  "features": [
    {"rank": 1, "feature": "init_win_bytes_forward", "group": "header_subflow_window",
     "importance": 0.06003, "share": 0.06003, "cumulative_share": 0.06003}
  ],
  "groups": [
    {"group": "packet_length", "importance": 0.56663, "share": 0.56663}
  ]
}
```

| Field | Ý nghĩa |
|---|---|
| `method` | `random_forest_gini` — không phải permutation importance |
| `top20_share` | Top 20 feature chiếm bao nhiêu % tổng importance |
| `features[].cumulative_share` | Để vẽ đường Pareto |
| `groups` | Tổng hợp theo 7 nhóm feature, sắp giảm dần |

**Nhóm feature** (dùng đúng tên này để tô màu nhất quán):

`flow_counters`, `packet_length`, `inter_arrival_time`, `tcp_flags`,
`header_subflow_window`, `bulk`, `active_idle`.

---

## 6. `alerts.csv`

Chỉ các flow **cần người xem**: `severity ∈ {medium, high, critical}` **hoặc**
`anomaly_flag == 1`. Sắp giảm dần theo `attack_probability`, tối đa 5.000 dòng.
Cùng schema với `predictions.csv.gz`.

---

## 7. REST API contract

Base path: `/api/v1`. Tất cả response có `schema_version`.

### 7.1. `GET /health`

```json
{"status": "ok", "schema_version": "1.0", "models_loaded": ["random_forest", "isolation_forest"]}
```

### 7.2. `POST /predict`

Chấm điểm một batch flow.

**Request:**

```json
{
  "model": "random_forest",
  "threshold": 0.3207,
  "return_features": false,
  "flows": [
    {"flow_duration": 120, "total_fwd_packets": 3, "...": "đủ 66 feature"}
  ]
}
```

| Field | Bắt buộc | Ghi chú |
|---|---|---|
| `flows` | ✅ | Mỗi phần tử phải có **đủ 66 feature** |
| `model` | ⬜ | Mặc định `random_forest` |
| `threshold` | ⬜ | Mặc định lấy từ artifact |
| `return_features` | ⬜ | Nếu `true`, trả kèm `top_features` |

**Response 200:**

```json
{
  "schema_version": "1.0",
  "model": "random_forest",
  "threshold": 0.3207,
  "predictions": [
    {
      "index": 0,
      "predicted_attack": 1,
      "attack_probability": 0.9987,
      "anomaly_score": 0.6312,
      "anomaly_flag": 0,
      "severity": "critical",
      "top_features": [
        {"feature": "min_packet_length", "contribution": 0.2134}
      ]
    }
  ]
}
```

**Lỗi:**

| Status | `error.code` | Khi nào |
|---|---|---|
| 400 | `missing_features` | Thiếu feature; `details.missing` liệt kê tên |
| 400 | `invalid_value` | Feature không phải số hữu hạn |
| 404 | `unknown_model` | `model` không có trong registry |
| 422 | `empty_batch` | `flows` rỗng |
| 503 | `model_not_loaded` | Artifact chưa load được |

```json
{
  "schema_version": "1.0",
  "error": {
    "code": "missing_features",
    "message": "2 feature bắt buộc bị thiếu",
    "details": {"missing": ["flow_iat_mean", "idle_max"]}
  }
}
```

### 7.3. `GET /dashboard`

Trả nguyên nội dung `dashboard.json`.

| Query | Kiểu | Mặc định |
|---|---|---|
| `split` | `random_stratified` \| `time_based` | `random_stratified` |
| `day` | `YYYY-MM-DD` | tất cả |
| `severity` | csv các band | tất cả |

### 7.4. `GET /flows`

Phân trang bảng chi tiết (nguồn: `predictions.csv.gz`).

| Query | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `page` | int ≥ 1 | 1 | |
| `page_size` | int 1–500 | 50 | Chặn trên để bảo vệ server |
| `min_probability` | float | — | Lọc |
| `severity` | csv | — | |
| `attack_type` | str | — | |
| `sort` | `attack_probability` \| `anomaly_score` | `attack_probability` | |
| `order` | `asc` \| `desc` | `desc` | |

```json
{
  "schema_version": "1.0",
  "page": 1, "page_size": 50, "total": 112356,
  "items": [{"flow_id": "...", "severity": "critical", "attack_probability": 0.9987}]
}
```

### 7.5. `GET /feature-importance`

Trả nội dung `feature_importance.json`. Query `group_by=group` trả `groups` thay vì `features`.

### 7.6. `GET /metrics`

Metric đánh giá của model đang phục vụ.

```json
{
  "schema_version": "1.0",
  "split": "random_stratified",
  "model": "random_forest",
  "metrics": {
    "recall": 0.998135, "fpr": 0.002277, "precision": 0.990788,
    "f1": 0.994448, "roc_auc": 0.9999, "pr_auc": 0.9996,
    "pr_auc_baseline": 0.1970, "alert_rate": 0.198471
  },
  "per_attack_recall": [
    {"label_raw": "DoS Hulk", "n_test": 46407, "recall": 0.999},
    {"label_raw": "PortScan", "n_test": 158930, "recall": 0.001}
  ],
  "notes": ["Time-split recall chủ yếu nhờ DDoS", "UDP không có tấn công trong data"]
}
```

---

## 8. Hợp đồng hiển thị dashboard

| Vị trí | Nguồn | Ghi chú |
|---|---|---|
| KPI cards | `kpi_cards` | Render trực tiếp theo `format` |
| Donut severity | `summary.severity_counts` | 5 band, thứ tự cố định |
| Bar theo nhãn | `breakdowns.by_label` | `recall = null` → hiện `n/a` |
| Bar theo protocol | `breakdowns.by_protocol` | Cảnh báo UDP không đánh giá được |
| Heatmap ngày × giờ | `breakdowns.by_day`, `by_hour` | |
| Histogram score | `score_distribution` | Dùng chung `edges` |
| Top alerts table | `alerts.top_flagged` | Tooltip = `top_features` |
| Feature importance | `feature_importance.features` | Pareto bằng `cumulative_share` |

**Ba lỗi hiển thị phải tránh:**

1. **Không vẽ `recall = 0` khi giá trị là `null`** — UDP không có tấn công, không phải
   model bỏ sót. Hiện `n/a`.
2. **Không hiển thị accuracy làm metric chính.** Trên full data, model đoán tất cả
   BENIGN đạt accuracy 0,8030 nhưng precision = recall = 0.
3. **Không hiển thị recall time split mà thiếu per-attack.** Con số 28% nghe ổn nhưng
   thực tế **99,7% true positive đến từ DDoS**; PortScan (54,6% số tấn công) chỉ đạt 0,1%.

---

## 9. Yêu cầu phi chức năng

| Yêu cầu | Giá trị | Ghi chú |
|---|---|---|
| Kích thước `dashboard.json` | < 500 KB | Hiện 105 KB với 566k flow |
| Kích thước `predictions.csv.gz` | < 50 MB | Hiện 14,7 MB (từ 135 MB thô) |
| Thời gian load `dashboard.json` | < 200 ms | |
| `POST /predict` batch | ≤ 10.000 flow/request | |
| Latency `POST /predict` | < 2 s cho 1.000 flow | 4 vCPU |
| Version pinning | `sklearn_version` trong artifact | Load sai version → log warning |

---

## 10. Versioning

| Thay đổi | Loại | Hành động |
|---|---|---|
| Thêm cột optional vào CSV | minor | Giữ `1.0` → `1.1` |
| Thêm field vào JSON | minor | Giữ tương thích |
| Đổi tên/xoá field bắt buộc | **major** | `2.0` + migration |
| Đổi ý nghĩa `severity` | **major** | `2.0` |
| Đổi `threshold` mặc định | minor | Ghi trong `demo_model.json` |

`schema_version` có trong **mọi** file và response. Consumer phải kiểm tra major version
trước khi parse.

---

## 11. Tham chiếu

- `attack_detection/export.py` — sinh payload
- `attack_detection/export_demo.py` — CLI
- `notebooks/03_kaggle_baseline_v1.ipynb` section 15 — bản self-contained cho Kaggle
- `docs/modeling_plan_v1.md` — protocol, acceptance gates, phân tích lỗi
- `reports/baseline_v1_full_results.md` — số liệu full dataset
