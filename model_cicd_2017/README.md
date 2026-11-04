# CIC-IDS2017 Kaggle model artifacts

This folder contains the full-dataset output from the self-contained Kaggle notebook.

- Dataset: TrafficLabelling, 2,830,540 rows, 66 model features
- Profile: `full`
- Train cap: 600,000 rows per split
- Splits: `random_stratified` and `time_based`
- Models: LogisticRegression, RandomForest, IsolationForest
- RandomForest/IsolationForest: 300 trees
- Runtime: 1,490.4 seconds
- Environment: Python 3.13.15, pandas 2.3.3, numpy 2.1.3, scikit-learn 1.6.1, joblib 1.6.0

## Main demo models

- Primary: `random_split/random_forest.joblib`
- Secondary anomaly signal: `random_split/isolation_forest.joblib`
- Thresholds and output contract: `exports/demo_model.json`

## Files

- `random_split/`, `time_split/`: trained model artifacts and metadata
- `preprocessing_pipeline.joblib`: fitted preprocessing pipeline
- `preprocessing_pipeline.joblib.meta.json`: preprocessing metadata
- `feature_list.json`, `feature_list.csv`: ordered 66-feature contract
- `metrics_summary.csv`: model comparison metrics
- `per_attack_recall.csv`: recall by attack type
- `error_by_label.csv`, `error_by_protocol.csv`, `error_by_day.csv`, `error_by_hour.csv`: error analysis
- `anomaly_operating_points.csv`: IsolationForest operating points
- `feature_importance.csv`: feature importance table
- `exports/predictions.csv.gz`: compressed per-flow predictions
- `exports/scored_split.csv`: uncompressed scored split
- `exports/dashboard.json`: dashboard payload
- `exports/feature_importance.json`: dashboard feature importance payload
- `exports/alerts.csv`: flagged flows
- `exports/evaluation_report.md`: full evaluation report
- `registry.json`: model registry, thresholds, and metrics
- `run_manifest.json`: run configuration, versions, and dataset summary

The complete model package is available from the project Google Drive link in the repository README.
