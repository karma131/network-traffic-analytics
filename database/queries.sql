-- Các truy vấn chỉ đọc trên public.traffic_flows.
-- Mỗi dòng trong bảng tương ứng một network flow đã làm sạch.

-- 1. Tổng số flow.
SELECT COUNT(*) AS total_flows
FROM public.traffic_flows;

-- 2. Tổng packet và byte. Phép cộng này phù hợp với các trường số lượng packet
-- và độ dài dữ liệu theo hai chiều trong processed dataset của CICFlowMeter.
SELECT
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes
FROM public.traffic_flows;

-- 3. Phân bố lưu lượng lành tính và lưu lượng tấn công.
SELECT
    label_binary,
    CASE label_binary WHEN 0 THEN 'BENIGN' WHEN 1 THEN 'ATTACK' END AS traffic_class,
    COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY label_binary
ORDER BY label_binary;

-- 4. Phân bố flow theo loại tấn công đã chuẩn hóa.
SELECT attack_type, COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY attack_type
ORDER BY flow_count DESC, attack_type;

-- 5. Phân bố theo mã giao thức (dữ liệu CIC-IDS2017 lưu protocol dạng số).
SELECT protocol, COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY protocol
ORDER BY flow_count DESC, protocol;

-- 6. Số lượng flow theo giờ.
SELECT date_trunc('hour', timestamp) AS hour_start, COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY hour_start
ORDER BY hour_start;

-- 7. Tổng hợp chuỗi thời gian theo phút để trực quan hóa trên dashboard.
SELECT
    date_bin(INTERVAL '1 minute', timestamp, TIMESTAMP '2000-01-01') AS minute_start,
    COUNT(*) AS flow_count,
    SUM(total_fwd_packets + total_backward_packets) AS packet_count,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS byte_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count
FROM public.traffic_flows
GROUP BY minute_start
ORDER BY minute_start;

-- 8. Thống kê mô tả phục vụ traffic modeling.
SELECT
    COUNT(*) AS flow_count,
    AVG(flow_duration) AS mean_flow_duration,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY flow_duration) AS median_flow_duration,
    AVG(total_fwd_packets + total_backward_packets) AS mean_packets_per_flow,
    percentile_cont(0.5) WITHIN GROUP (
        ORDER BY total_fwd_packets + total_backward_packets
    ) AS median_packets_per_flow,
    AVG(total_length_of_fwd_packets + total_length_of_bwd_packets) AS mean_bytes_per_flow
FROM public.traffic_flows;

-- 9. Các địa chỉ IP nguồn và đích xuất hiện thường xuyên nhất.
SELECT source_ip, COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY source_ip
ORDER BY flow_count DESC
LIMIT 20;

SELECT destination_ip, COUNT(*) AS flow_count
FROM public.traffic_flows
GROUP BY destination_ip
ORDER BY flow_count DESC
LIMIT 20;

-- 10. Tập feature và nhãn phục vụ phát hiện tấn công. Điều chỉnh feature theo
-- data contract đã thống nhất với module mô hình; không dùng định danh hoặc
-- trường suy ra từ target làm feature. LIMIT giới hạn kết quả xem trước trong
-- psql; khi trích xuất đầy đủ, bỏ LIMIT và dùng streaming cursor.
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

-- 11. Kiểm tra chất lượng dữ liệu: NULL ở trường bắt buộc, nhãn nhị phân sai
-- miền giá trị và nhãn ngoài mapping CIC-IDS2017 đã cấu hình.
SELECT
    COUNT(*) FILTER (WHERE source_ip IS NULL) AS null_source_ip,
    COUNT(*) FILTER (WHERE destination_ip IS NULL) AS null_destination_ip,
    COUNT(*) FILTER (WHERE timestamp IS NULL) AS null_timestamp,
    COUNT(*) FILTER (WHERE label_raw IS NULL) AS null_label_raw,
    COUNT(*) FILTER (WHERE label_binary NOT IN (0, 1)) AS invalid_binary_label,
    COUNT(*) FILTER (WHERE attack_type IS NULL) AS null_attack_type
FROM public.traffic_flows;

-- 12. Đối chiếu nhãn với data contract của processed dataset hiện tại.
SELECT DISTINCT attack_type
FROM public.traffic_flows
WHERE attack_type NOT IN (
    'BENIGN', 'FTP_PATATOR', 'SSH_PATATOR', 'DOS_HULK', 'DOS_GOLDENEYE',
    'DOS_SLOWLORIS', 'DOS_SLOWHTTPTEST', 'HEARTBLEED',
    'WEB_ATTACK_BRUTE_FORCE', 'WEB_ATTACK_XSS', 'WEB_ATTACK_SQL_INJECTION',
    'INFILTRATION', 'BOT', 'PORTSCAN', 'DDOS'
)
ORDER BY attack_type;

-- 13. Kiểm tra giá trị rate không hữu hạn. Bước cleaning dự kiến chuyển +/-Inf
-- thành NULL trước khi import. Giá trị âm hữu hạn được giữ nguyên; diễn giải
-- chúng theo tài liệu preprocessing và chất lượng dữ liệu.
SELECT
    COUNT(*) FILTER (
        WHERE flow_bytes_s IN ('Infinity'::double precision, '-Infinity'::double precision)
    ) AS infinite_flow_bytes_s,
    COUNT(*) FILTER (
        WHERE flow_packets_s IN ('Infinity'::double precision, '-Infinity'::double precision)
    ) AS infinite_flow_packets_s
FROM public.traffic_flows;

-- 14. Ví dụ truy vấn theo khoảng thời gian. Thay timestamp bắt đầu (bao gồm)
-- và kết thúc (không bao gồm) theo nhu cầu; timestamp nguồn không có timezone.
SELECT
    date_bin(INTERVAL '1 minute', timestamp, TIMESTAMP '2000-01-01') AS minute_start,
    COUNT(*) AS flow_count,
    COUNT(*) FILTER (WHERE label_binary = 1) AS attack_flow_count
FROM public.traffic_flows
WHERE timestamp >= TIMESTAMP '2017-07-03 00:00:00'
  AND timestamp <  TIMESTAMP '2017-07-04 00:00:00'
GROUP BY minute_start
ORDER BY minute_start;
