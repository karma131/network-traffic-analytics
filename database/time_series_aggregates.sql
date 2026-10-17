-- =============================================================================
-- TỔNG HỢP CHUỖI THỜI GIAN (TIME-SERIES AGGREGATION — TASK 10)
-- Bảng nguồn: public.traffic_flows (2.830.540 dòng)
--
-- Quy ước thống nhất về Timezone và Timestamp Bucket:
--   1. Timezone:
--      - Cột `timestamp` trong `public.traffic_flows` có kiểu
--        `TIMESTAMP WITHOUT TIME ZONE`, biểu diễn giờ thu thập thực tế tại
--        testbed UNB sau khi đã hiệu chỉnh lỗi đồng hồ 12h -> 24h (Rule R6:
--        cộng 12 giờ cho các mốc 01:00–06:59 để khớp lịch tấn công UNB).
--      - Toàn bộ bảng/view chuỗi thời gian giữ nguyên `TIMESTAMP WITHOUT TIME ZONE`
--        theo giờ thu thập của dataset (không tự ý gắn/đổi múi giờ UTC/local)
--        để đồng bộ tuyệt đối với lịch sự kiện trong tài liệu CIC-IDS2017.
--   2. Timestamp Bucket & Độ phân giải (Grain):
--      - File Monday có độ phân giải giây; 7 file Tuesday–Friday có độ phân giải
--        phút. Do đó, `1 minute` là độ mịn nhỏ nhất đồng nhất trên toàn bộ 5 ngày.
--      - Mốc chuẩn (origin) cho `date_bin`: `TIMESTAMP '2000-01-01 00:00:00'`.
--      - Các mức tổng hợp chuẩn:
--          * Theo phút : `public.mv_ts_minute` (grain = `bucket_minute`)
--          * Theo giờ  : `public.mv_ts_hour`   (grain = `bucket_hour`)
--          * Theo ngày : `public.mv_ts_day`    (grain = `bucket_day`)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Materialized View tổng hợp theo PHÚT (Minute-level Time-Series)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_ts_minute AS
SELECT
    date_bin(
        INTERVAL '1 minute',
        timestamp,
        TIMESTAMP '2000-01-01 00:00:00'
    ) AS bucket_minute,
    date_bin(
        INTERVAL '1 minute',
        timestamp,
        TIMESTAMP '2000-01-01 00:00:00'
    )::date AS capture_day,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets) AS fwd_packets,
    SUM(total_backward_packets) AS bwd_packets,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets) AS fwd_bytes,
    SUM(total_length_of_bwd_packets) AS bwd_bytes,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips
FROM public.traffic_flows
GROUP BY 1
ORDER BY 1
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_ts_minute_bucket
    ON public.mv_ts_minute (bucket_minute);

CREATE INDEX IF NOT EXISTS idx_mv_ts_minute_capture_day
    ON public.mv_ts_minute (capture_day, bucket_minute);

COMMENT ON MATERIALIZED VIEW public.mv_ts_minute IS
    'Tổng hợp lưu lượng mạng theo từng phút (bucket_minute, TIMESTAMP WITHOUT TIME ZONE).';


-- -----------------------------------------------------------------------------
-- 2. Materialized View tổng hợp theo GIỜ (Hourly Time-Series)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_ts_hour AS
SELECT
    date_trunc('hour', timestamp) AS bucket_hour,
    date_trunc('hour', timestamp)::date AS capture_day,
    EXTRACT(HOUR FROM date_trunc('hour', timestamp))::smallint AS hour_of_day,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets) AS fwd_packets,
    SUM(total_backward_packets) AS bwd_packets,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets) AS fwd_bytes,
    SUM(total_length_of_bwd_packets) AS bwd_bytes,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS median_flow_duration_us,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS p95_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    COUNT(DISTINCT date_trunc('minute', timestamp)) AS active_minutes
FROM public.traffic_flows
GROUP BY 1
ORDER BY 1
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_ts_hour_bucket
    ON public.mv_ts_hour (bucket_hour);

CREATE INDEX IF NOT EXISTS idx_mv_ts_hour_capture_day
    ON public.mv_ts_hour (capture_day, bucket_hour);

COMMENT ON MATERIALIZED VIEW public.mv_ts_hour IS
    'Tổng hợp lưu lượng mạng theo từng giờ (bucket_hour, TIMESTAMP WITHOUT TIME ZONE).';


-- -----------------------------------------------------------------------------
-- 3. Materialized View tổng hợp theo NGÀY (Daily Time-Series)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_ts_day AS
SELECT
    date_trunc('day', timestamp)::date AS bucket_day,
    TO_CHAR(date_trunc('day', timestamp)::date, 'FMDay') AS day_name,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets) AS fwd_packets,
    SUM(total_backward_packets) AS bwd_packets,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets) AS fwd_bytes,
    SUM(total_length_of_bwd_packets) AS bwd_bytes,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS median_flow_duration_us,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS p95_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    COUNT(DISTINCT attack_type) FILTER (WHERE label_binary = 1) AS distinct_attack_types,
    COUNT(DISTINCT date_trunc('minute', timestamp)) AS active_minutes,
    MIN(timestamp) AS first_flow_at,
    MAX(timestamp) AS last_flow_at
FROM public.traffic_flows
GROUP BY 1
ORDER BY 1
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_ts_day_bucket
    ON public.mv_ts_day (bucket_day);

COMMENT ON MATERIALIZED VIEW public.mv_ts_day IS
    'Tổng hợp lưu lượng mạng theo từng ngày thu thập (bucket_day, DATE).';

