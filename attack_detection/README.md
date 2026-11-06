# CIC-IDS2017 model artifacts (within-day split)

Thư mục chứa output của lần train mới nhất từ notebook Kaggle/notebooks.

- Dataset: TrafficLabelling, 2.830.540 dòng → **2.234.367 dòng** sau khi loại bỏ
  dòng trùng lặp (bỏ ~21,1% dòng có 66 features + nhãn giống hệt nhau, chỉ khác
  timestamp — chống leakage giữa train và test).
- Features: 66 flow features (contract cố định, không phụ thuộc biến thể dữ liệu).
- Splits:
  - `random_stratified`: 80% train / 20% test (stratified).
  - `time_based` (within-day): chia trong từng ngày, riêng cho từng họ tấn công
    theo timestamp — 75% phần đầu = train, 25% phần cuối = test, kèm khoảng đệm
    1% flow mỗi bên ranh giới (chống rò rỉ phiên tấn công).
- Operating point: RandomForest và LogisticRegression đều chạy ở ngân sách
  FPR ~1% (RF time split đóng băng threshold trên holdout vì phân phối score
  BENIGN sáng/chiều lệch mạnh).
- Models: LogisticRegression, RandomForest, IsolationForest (300 cây cho 2 model
  ensemble).

## Kết quả chính (sau khi loại trùng)

| Split | Model | Recall | FPR | Precision | ROC-AUC | PR-AUC |
|---|---|---:|---:|---:|---:|---:|
| Random | RandomForest | 0,9997 | 0,0087 | 0,9532 | 0,9999 | 0,9999 |
| Random | LogisticRegression | 0,9222 | 0,0107 | 0,9385 | 0,9954 | 0,9732 |
| Random | IsolationForest | 0,0123 | 0,0065 | 0,2505 | 0,9159 | 0,5132 |
| Time (within-day) | RandomForest | 0,9639 | 0,0100 | 0,9380 | 0,9985 | 0,9927 |
| Time (within-day) | LogisticRegression | 0,7990 | 0,0079 | 0,9408 | 0,9854 | 0,9311 |
| Time (within-day) | IsolationForest | 0,0197 | 0,0492 | 0,0590 | 0,8604 | 0,3370 |

## Files

- `random_split/`, `time_split/`: trained model artifacts (joblib + metadata JSON)
- `preprocessing_pipeline.joblib`: fitted preprocessing pipeline (66 features)
- `metrics_summary.csv`: bảng metrics chi tiết từng model/split
- `per_attack_recall.csv`: recall theo từng họ tấn công
- `error_by_{label,protocol,day,hour}.csv`: phân tích lỗi theo nhãn/protocol/thời gian
- `anomaly_operating_points.csv`: operating points của IsolationForest
- `feature_importance.csv`, `feature_list.csv/json`: feature importance và contract
- `split_summary.csv`, `split_composition.csv`: thành phần train/test từng split
- `registry.json`, `run_manifest.json`: registry model và manifest lần chạy
- `predict_example.py`: script inference mẫu
- `exports/`: dashboard.json, demo_model.json, alerts.csv, feature_importance.json,
  predictions.csv.gz, evaluation_report.md

Lưu ý: file `.joblib` và `predictions.csv.gz` không commit lên git (quy tắc repo);
xem thêm README chính của repo.
