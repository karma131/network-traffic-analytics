-- =============================================================================
-- THƯ VIỆN TRUY VẤN CƠ BẢN (SQL QUERY LIBRARY v1 — TASK 9)
-- Bảng nguồn: public.traffic_flows (2.830.540 dòng, 89 cột nguồn + 2 cột quản trị)
--
-- Quy ước đặt tên cột đầu ra (Output Schema Naming Convention):
--   - Số lượng flow     : flow_count, benign_flow_count, attack_flow_count
--   - Tỷ lệ phần trăm   : flow_share_pct, attack_ratio_pct (NUMERIC(6,2), đơn vị %)
--   - Khối lượng gói/byte: fwd_packets, bwd_packets, total_packets,
--                         fwd_bytes, bwd_bytes, total_bytes
--   - Thời lượng & tốc độ: avg_flow_duration_us (microseconds, lọc flow_duration >= 0),
--                         median_flow_duration_us, p95_flow_duration_us,
--                         avg_flow_bytes_s, avg_flow_packets_s
--   - Chiều phân tích   : protocol, protocol_name, label_binary, traffic_class,
--                         attack_type, source_ip, destination_ip,
--                         source_port, destination_port, service_name,
--                         capture_day, source_file
-- =============================================================================

-- -----------------------------------------------------------------------------
-- PHẦN A: THỐNG KÊ TỔNG QUAN TRAFFIC (OVERALL TRAFFIC SUMMARY)
-- -----------------------------------------------------------------------------

-- 1. Tổng quan KPI toàn bộ bộ dữ liệu (Overview KPIs).
SELECT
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
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    MIN(timestamp) AS min_timestamp,
    MAX(timestamp) AS max_timestamp
FROM public.traffic_flows;

-- 2. Thống kê lưu lượng theo ngày thu thập và tệp nguồn (Capture Day & Source File).
SELECT
    capture_day,
    source_file,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    MIN(timestamp) AS min_timestamp,
    MAX(timestamp) AS max_timestamp
FROM public.traffic_flows
GROUP BY capture_day, source_file
ORDER BY capture_day, min_timestamp;

-- -----------------------------------------------------------------------------
-- PHẦN B: THỐNG KÊ THEO GIAO THỨC (PROTOCOL ANALYTICS)
-- -----------------------------------------------------------------------------

-- 3. Phân bố lưu lượng, khối lượng dữ liệu và tỷ lệ tấn công theo giao thức.
-- Lưu ý: protocol = 0 (1.696 dòng) là HOPOPT hoặc không xác định trong dữ liệu nguồn.
SELECT
    protocol,
    CASE protocol
        WHEN 6 THEN 'TCP'
        WHEN 17 THEN 'UDP'
        WHEN 0 THEN 'HOPOPT_OR_UNKNOWN'
        ELSE 'OTHER_' || COALESCE(protocol::text, 'NULL')
    END AS protocol_name,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS flow_share_pct,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
FROM public.traffic_flows
GROUP BY protocol
ORDER BY flow_count DESC, protocol;

-- -----------------------------------------------------------------------------
-- PHẦN C: THỐNG KÊ THEO SỰ KIỆN / NHÃN TẤN CÔNG (EVENT & LABEL ANALYTICS)
-- -----------------------------------------------------------------------------

-- 4. Phân bố lưu lượng theo nhãn nhị phân (BENIGN vs ATTACK).
SELECT
    label_binary,
    CASE label_binary
        WHEN 0 THEN 'BENIGN'
        WHEN 1 THEN 'ATTACK'
    END AS traffic_class,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS flow_share_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
FROM public.traffic_flows
GROUP BY label_binary
ORDER BY label_binary;

-- 5. Phân bố chi tiết theo 15 loại nhãn chuẩn hóa (attack_type).
SELECT
    attack_type,
    label_binary,
    CASE label_binary
        WHEN 0 THEN 'BENIGN'
        WHEN 1 THEN 'ATTACK'
    END AS traffic_class,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        4
    ) AS flow_share_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    MIN(timestamp) AS first_seen_at,
    MAX(timestamp) AS last_seen_at
FROM public.traffic_flows
GROUP BY attack_type, label_binary
ORDER BY flow_count DESC, attack_type;

-- -----------------------------------------------------------------------------
-- PHẦN D: THỐNG KÊ THEO NGUỒN / ĐÍCH (SOURCE / DESTINATION IP & PORT)
-- -----------------------------------------------------------------------------

-- 6. Top 20 địa chỉ IP nguồn (Top Source IPs) theo tổng số flow.
SELECT
    source_ip,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    COUNT(DISTINCT destination_port) AS unique_destination_ports
FROM public.traffic_flows
GROUP BY source_ip
ORDER BY flow_count DESC, source_ip
LIMIT 20;

-- 7. Top 20 địa chỉ IP đích (Top Destination IPs) theo tổng số flow.
SELECT
    destination_ip,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_port) AS unique_destination_ports
FROM public.traffic_flows
GROUP BY destination_ip
ORDER BY flow_count DESC, destination_ip
LIMIT 20;

-- 8. Top 20 cặp kết nối Nguồn - Đích (Top Source-Destination IP Pairs).
SELECT
    source_ip,
    destination_ip,
    protocol,
    CASE protocol
        WHEN 6 THEN 'TCP'
        WHEN 17 THEN 'UDP'
        WHEN 0 THEN 'HOPOPT_OR_UNKNOWN'
        ELSE 'OTHER_' || COALESCE(protocol::text, 'NULL')
    END AS protocol_name,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows
GROUP BY source_ip, destination_ip, protocol
ORDER BY flow_count DESC, source_ip, destination_ip
LIMIT 20;

-- 9. Top 20 cổng đích (Top Destination Ports) kèm ánh xạ dịch vụ phổ biến.
SELECT
    destination_port,
    CASE destination_port
        WHEN 20 THEN 'FTP-DATA'
        WHEN 21 THEN 'FTP'
        WHEN 22 THEN 'SSH'
        WHEN 23 THEN 'TELNET'
        WHEN 25 THEN 'SMTP'
        WHEN 53 THEN 'DNS'
        WHEN 80 THEN 'HTTP'
        WHEN 110 THEN 'POP3'
        WHEN 123 THEN 'NTP'
        WHEN 135 THEN 'RPC'
        WHEN 139 THEN 'NETBIOS-SSN'
        WHEN 143 THEN 'IMAP'
        WHEN 389 THEN 'LDAP'
        WHEN 443 THEN 'HTTPS'
        WHEN 445 THEN 'SMB'
        WHEN 3306 THEN 'MYSQL'
        WHEN 3389 THEN 'RDP'
        WHEN 5432 THEN 'POSTGRESQL'
        WHEN 8080 THEN 'HTTP-ALT'
        WHEN 8443 THEN 'HTTPS-ALT'
        ELSE 'OTHER'
    END AS service_name,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS flow_share_pct,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows
GROUP BY destination_port
ORDER BY flow_count DESC, destination_port
LIMIT 20;

-- -----------------------------------------------------------------------------
-- PHẦN E: ĐẶC TRƯNG FLOW, HIỆU NĂNG & CỜ TCP (PERFORMANCE & TCP FLAGS)
-- -----------------------------------------------------------------------------

-- 10. Thống kê mô tả (mean, median, p95) phục vụ Traffic Modelling theo nhóm lớp.
SELECT
    label_binary,
    CASE label_binary
        WHEN 0 THEN 'BENIGN'
        WHEN 1 THEN 'ATTACK'
    END AS traffic_class,
    COUNT(*) AS flow_count,
    ROUND(
        AVG(flow_duration) FILTER (WHERE flow_duration >= 0)::numeric,
        2
    ) AS avg_flow_duration_us,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS median_flow_duration_us,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY flow_duration)
        FILTER (WHERE flow_duration >= 0) AS p95_flow_duration_us,
    ROUND(
        AVG(total_fwd_packets + total_backward_packets)::numeric,
        2
    ) AS avg_packets_per_flow,
    percentile_cont(0.5) WITHIN GROUP (
        ORDER BY total_fwd_packets + total_backward_packets
    ) AS median_packets_per_flow,
    ROUND(
        AVG(total_length_of_fwd_packets + total_length_of_bwd_packets)::numeric,
        2
    ) AS avg_bytes_per_flow,
    percentile_cont(0.5) WITHIN GROUP (
        ORDER BY total_length_of_fwd_packets + total_length_of_bwd_packets
    ) AS median_bytes_per_flow,
    ROUND(AVG(flow_bytes_s)::numeric, 2) AS avg_flow_bytes_s,
    ROUND(AVG(flow_packets_s)::numeric, 2) AS avg_flow_packets_s
FROM public.traffic_flows
GROUP BY label_binary
ORDER BY label_binary;

-- 11. Thống kê cờ TCP (SYN, ACK, PSH, RST, FIN, URG) theo loại tấn công.
SELECT
    attack_type,
    label_binary,
    COUNT(*) AS flow_count,
    SUM(syn_flag_count) AS total_syn_flags,
    SUM(ack_flag_count) AS total_ack_flags,
    SUM(psh_flag_count) AS total_psh_flags,
    SUM(rst_flag_count) AS total_rst_flags,
    SUM(fin_flag_count) AS total_fin_flags,
    SUM(urg_flag_count) AS total_urg_flags,
    ROUND(AVG(syn_flag_count)::numeric, 3) AS avg_syn_per_flow,
    ROUND(AVG(ack_flag_count)::numeric, 3) AS avg_ack_per_flow,
    ROUND(AVG(psh_flag_count)::numeric, 3) AS avg_psh_per_flow,
    ROUND(AVG(rst_flag_count)::numeric, 3) AS avg_rst_per_flow
FROM public.traffic_flows
GROUP BY attack_type, label_binary
ORDER BY flow_count DESC, attack_type;

-- -----------------------------------------------------------------------------
-- PHẦN F: CHUỖI THỜI GIAN CƠ BẢN, TRÍCH XUẤT ML & KIỂM TRA CHẤT LƯỢNG DỮ LIỆU
-- -----------------------------------------------------------------------------

-- 12. Tổng hợp lưu lượng theo giờ (Hourly Traffic Summary).
SELECT
    date_trunc('hour', timestamp) AS bucket_hour,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows
GROUP BY bucket_hour
ORDER BY bucket_hour;

-- 13. Tổng hợp chuỗi thời gian theo phút (Minute-level Time Series).
SELECT
    date_bin(INTERVAL '1 minute', timestamp, TIMESTAMP '2000-01-01') AS bucket_minute,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE label_binary = 1) / NULLIF(COUNT(*), 0),
        2
    ) AS attack_ratio_pct,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows
GROUP BY bucket_minute
ORDER BY bucket_minute;

-- 14. Ví dụ lọc chuỗi thời gian theo khoảng ngày/giờ cụ thể.
SELECT
    date_bin(INTERVAL '1 minute', timestamp, TIMESTAMP '2000-01-01') AS bucket_minute,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 0) AS benign_flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows
WHERE timestamp >= TIMESTAMP '2017-07-03 00:00:00'
  AND timestamp <  TIMESTAMP '2017-07-04 00:00:00'
GROUP BY bucket_minute
ORDER BY bucket_minute;

-- 15. Tập feature và nhãn phục vụ mô hình phát hiện tấn công (ML Feature Preview).
-- Khi trích xuất toàn bộ cho huấn luyện, bỏ LIMIT và đọc theo streaming chunk.
SELECT
    flow_record_id,
    timestamp,
    protocol,
    flow_duration,
    total_fwd_packets,
    total_backward_packets,
    total_length_of_fwd_packets,
    total_length_of_bwd_packets,
    flow_bytes_s,
    flow_packets_s,
    fwd_packets_s,
    bwd_packets_s,
    fin_flag_count,
    syn_flag_count,
    rst_flag_count,
    psh_flag_count,
    ack_flag_count,
    label_binary,
    attack_type
FROM public.traffic_flows
ORDER BY flow_record_id
LIMIT 1000;

-- 16. Kiểm tra chất lượng dữ liệu tổng hợp (Data Quality & Quirk Audit).
SELECT
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE source_ip IS NULL) AS null_source_ip,
    COUNT(*) FILTER (WHERE destination_ip IS NULL) AS null_destination_ip,
    COUNT(*) FILTER (WHERE timestamp IS NULL) AS null_timestamp,
    COUNT(*) FILTER (WHERE label_raw IS NULL) AS null_label_raw,
    COUNT(*) FILTER (WHERE label_binary NOT IN (0, 1)) AS invalid_binary_label,
    COUNT(*) FILTER (WHERE attack_type IS NULL) AS null_attack_type,
    COUNT(*) FILTER (WHERE flow_bytes_s IS NULL) AS null_flow_bytes_s,
    COUNT(*) FILTER (WHERE flow_packets_s IS NULL) AS null_flow_packets_s,
    COUNT(*) FILTER (
        WHERE flow_bytes_s IN ('Infinity'::double precision, '-Infinity'::double precision)
           OR flow_packets_s IN ('Infinity'::double precision, '-Infinity'::double precision)
    ) AS infinite_rate_rows,
    COUNT(*) FILTER (WHERE flow_duration < 0) AS negative_flow_duration_rows,
    COUNT(*) FILTER (WHERE protocol = 0) AS protocol_zero_rows,
    COUNT(*) FILTER (WHERE init_win_bytes_forward = -1) AS sentinel_init_win_fwd_rows,
    COUNT(*) FILTER (WHERE init_win_bytes_backward = -1) AS sentinel_init_win_bwd_rows
FROM public.traffic_flows;

-- 17. Đối chiếu danh mục attack_type với 15 lớp chuẩn trong data contract.
SELECT DISTINCT attack_type
FROM public.traffic_flows
WHERE attack_type NOT IN (
    'BENIGN', 'FTP_PATATOR', 'SSH_PATATOR', 'DOS_HULK', 'DOS_GOLDENEYE',
    'DOS_SLOWLORIS', 'DOS_SLOWHTTPTEST', 'HEARTBLEED',
    'WEB_ATTACK_BRUTE_FORCE', 'WEB_ATTACK_XSS', 'WEB_ATTACK_SQL_INJECTION',
    'INFILTRATION', 'BOT', 'PORTSCAN', 'DDOS'
)
ORDER BY attack_type;
