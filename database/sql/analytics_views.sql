-- =============================================================================
-- TỔNG HỢP THEO CHIỀU PHÂN TÍCH (MULTI-DIMENSIONAL ANALYTICS VIEWS — TASK 11)
-- Bảng nguồn: public.traffic_flows (2.830.540 dòng)
--
-- Danh sách 6 Materialized Views phục vụ EDA (Vũ) và Dashboard (Ánh):
--   1. public.mv_dim_protocol             : Tổng hợp theo giao thức (protocol)
--   2. public.mv_dim_attack_type          : Tổng hợp theo sự kiện/nhãn (15 attack_type)
--   3. public.mv_dim_source_ip            : Tổng hợp theo địa chỉ IP nguồn (source_ip)
--   4. public.mv_dim_destination_ip       : Tổng hợp theo địa chỉ IP đích (destination_ip)
--   5. public.mv_dim_destination_port     : Tổng hợp theo cổng đích/dịch vụ (destination_port)
--   6. public.mv_agg_hour_protocol_attack : Cube đa chiều (bucket_hour × protocol × attack_type)
--                                           hỗ trợ filter đồng thời trên Dashboard
--
-- Toàn bộ 6 bảng tổng hợp đều bảo toàn tổng số dòng (SUM(flow_count) = 2.830.540),
-- tổng gói tin (SUM(total_packets)) và tổng dung lượng (SUM(total_bytes)).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Tổng hợp theo chiều GIAO THỨC (Protocol Dimension)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_dim_protocol AS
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
    SUM(total_fwd_packets) AS fwd_packets,
    SUM(total_backward_packets) AS bwd_packets,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    ROUND(
        AVG(total_fwd_packets + total_backward_packets)::numeric,
        2
    ) AS avg_packets_per_flow,
    SUM(total_length_of_fwd_packets) AS fwd_bytes,
    SUM(total_length_of_bwd_packets) AS bwd_bytes,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(total_length_of_fwd_packets + total_length_of_bwd_packets)::numeric,
        2
    ) AS avg_bytes_per_flow,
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
    ROUND(AVG(packet_length_mean)::numeric, 2) AS avg_packet_length_mean,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips
FROM public.traffic_flows
GROUP BY protocol
ORDER BY flow_count DESC, protocol
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_dim_protocol_pk
    ON public.mv_dim_protocol (protocol);

COMMENT ON MATERIALIZED VIEW public.mv_dim_protocol IS
    'Tổng hợp đa metric (flow, packet, byte, duration, rate) theo giao thức mạng (protocol).';


-- -----------------------------------------------------------------------------
-- 2. Tổng hợp theo chiều SỰ KIỆN / NHÃN TẤN CÔNG (Event / Attack Type Dimension)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_dim_attack_type AS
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
    SUM(total_fwd_packets) AS fwd_packets,
    SUM(total_backward_packets) AS bwd_packets,
    SUM(total_fwd_packets + total_backward_packets) AS total_packets,
    ROUND(
        AVG(total_fwd_packets + total_backward_packets)::numeric,
        2
    ) AS avg_packets_per_flow,
    SUM(total_length_of_fwd_packets) AS fwd_bytes,
    SUM(total_length_of_bwd_packets) AS bwd_bytes,
    SUM(total_length_of_fwd_packets + total_length_of_bwd_packets) AS total_bytes,
    ROUND(
        AVG(total_length_of_fwd_packets + total_length_of_bwd_packets)::numeric,
        2
    ) AS avg_bytes_per_flow,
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
    ROUND(
        AVG(flow_iat_mean) FILTER (WHERE flow_iat_mean >= 0)::numeric,
        2
    ) AS avg_flow_iat_mean_us,
    SUM(syn_flag_count) AS total_syn_flags,
    SUM(ack_flag_count) AS total_ack_flags,
    SUM(psh_flag_count) AS total_psh_flags,
    SUM(rst_flag_count) AS total_rst_flags,
    SUM(fin_flag_count) AS total_fin_flags,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    COUNT(DISTINCT destination_port) AS unique_destination_ports,
    MIN(timestamp) AS first_seen_at,
    MAX(timestamp) AS last_seen_at
FROM public.traffic_flows
GROUP BY attack_type, label_binary
ORDER BY flow_count DESC, attack_type
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_dim_attack_type_pk
    ON public.mv_dim_attack_type (attack_type);

COMMENT ON MATERIALIZED VIEW public.mv_dim_attack_type IS
    'Tổng hợp đa metric (flow, packet, byte, duration, IAT, TCP flags) theo 15 lớp attack_type.';


-- -----------------------------------------------------------------------------
-- 3. Tổng hợp theo chiều ĐỊA CHỈ IP NGUỒN (Source IP Dimension)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_dim_source_ip AS
SELECT
    source_ip,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        4
    ) AS flow_share_pct,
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
    COUNT(DISTINCT destination_ip) AS unique_destination_ips,
    COUNT(DISTINCT destination_port) AS unique_destination_ports,
    COUNT(DISTINCT attack_type) FILTER (WHERE label_binary = 1) AS distinct_attack_types,
    MIN(timestamp) AS first_seen_at,
    MAX(timestamp) AS last_seen_at
FROM public.traffic_flows
GROUP BY source_ip
ORDER BY flow_count DESC, source_ip
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_dim_source_ip_pk
    ON public.mv_dim_source_ip (source_ip);

CREATE INDEX IF NOT EXISTS idx_mv_dim_source_ip_flow_count
    ON public.mv_dim_source_ip (flow_count DESC);

CREATE INDEX IF NOT EXISTS idx_mv_dim_source_ip_attack_flows
    ON public.mv_dim_source_ip (attack_flow_count DESC);

COMMENT ON MATERIALIZED VIEW public.mv_dim_source_ip IS
    'Tổng hợp lưu lượng, gói tin, dung lượng và tỷ lệ tấn công theo địa chỉ IP nguồn (source_ip).';


-- -----------------------------------------------------------------------------
-- 4. Tổng hợp theo chiều ĐỊA CHỈ IP ĐÍCH (Destination IP Dimension)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_dim_destination_ip AS
SELECT
    destination_ip,
    COUNT(*) AS flow_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        4
    ) AS flow_share_pct,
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
    COUNT(DISTINCT destination_port) AS unique_destination_ports,
    COUNT(DISTINCT attack_type) FILTER (WHERE label_binary = 1) AS distinct_attack_types,
    MIN(timestamp) AS first_seen_at,
    MAX(timestamp) AS last_seen_at
FROM public.traffic_flows
GROUP BY destination_ip
ORDER BY flow_count DESC, destination_ip
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_dim_destination_ip_pk
    ON public.mv_dim_destination_ip (destination_ip);

CREATE INDEX IF NOT EXISTS idx_mv_dim_destination_ip_flow_count
    ON public.mv_dim_destination_ip (flow_count DESC);

CREATE INDEX IF NOT EXISTS idx_mv_dim_destination_ip_attack_flows
    ON public.mv_dim_destination_ip (attack_flow_count DESC);

COMMENT ON MATERIALIZED VIEW public.mv_dim_destination_ip IS
    'Tổng hợp lưu lượng, gói tin, dung lượng và tỷ lệ tấn công theo địa chỉ IP đích (destination_ip).';


-- -----------------------------------------------------------------------------
-- 5. Tổng hợp theo chiều CỔNG ĐÍCH / DỊCH VỤ (Destination Port Dimension)
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_dim_destination_port AS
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
        4
    ) AS flow_share_pct,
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
    COUNT(DISTINCT attack_type) FILTER (WHERE label_binary = 1) AS distinct_attack_types
FROM public.traffic_flows
GROUP BY destination_port
ORDER BY flow_count DESC, destination_port
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_dim_destination_port_pk
    ON public.mv_dim_destination_port (destination_port);

CREATE INDEX IF NOT EXISTS idx_mv_dim_destination_port_flow_count
    ON public.mv_dim_destination_port (flow_count DESC);

COMMENT ON MATERIALIZED VIEW public.mv_dim_destination_port IS
    'Tổng hợp lưu lượng, gói tin, dung lượng và tỷ lệ tấn công theo cổng đích (destination_port).';


-- -----------------------------------------------------------------------------
-- 6. Cube đa chiều GIỜ × GIAO THỨC × LOẠI TẤN CÔNG (Hourly Protocol-Attack Cube)
--    Phục vụ filter kết hợp (Date/Hour + Protocol + Attack Type) trên Dashboard
-- -----------------------------------------------------------------------------
CREATE MATERIALIZED VIEW IF NOT EXISTS public.mv_agg_hour_protocol_attack AS
SELECT
    date_trunc('hour', timestamp) AS bucket_hour,
    date_trunc('hour', timestamp)::date AS capture_day,
    protocol,
    CASE protocol
        WHEN 6 THEN 'TCP'
        WHEN 17 THEN 'UDP'
        WHEN 0 THEN 'HOPOPT_OR_UNKNOWN'
        ELSE 'OTHER_' || COALESCE(protocol::text, 'NULL')
    END AS protocol_name,
    attack_type,
    label_binary,
    CASE label_binary
        WHEN 0 THEN 'BENIGN'
        WHEN 1 THEN 'ATTACK'
    END AS traffic_class,
    COUNT(*) AS flow_count,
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
    ROUND(
        AVG(flow_iat_mean) FILTER (WHERE flow_iat_mean >= 0)::numeric,
        2
    ) AS avg_flow_iat_mean_us,
    SUM(syn_flag_count) AS total_syn_flags,
    SUM(ack_flag_count) AS total_ack_flags,
    SUM(psh_flag_count) AS total_psh_flags,
    SUM(rst_flag_count) AS total_rst_flags,
    SUM(fin_flag_count) AS total_fin_flags,
    COUNT(DISTINCT source_ip) AS unique_source_ips,
    COUNT(DISTINCT destination_ip) AS unique_destination_ips
FROM public.traffic_flows
GROUP BY 1, protocol, attack_type, label_binary
ORDER BY 1, flow_count DESC
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS idx_mv_agg_hour_proto_attack_pk
    ON public.mv_agg_hour_protocol_attack (bucket_hour, protocol, attack_type);

CREATE INDEX IF NOT EXISTS idx_mv_agg_hour_proto_attack_day
    ON public.mv_agg_hour_protocol_attack (capture_day, attack_type, protocol);

COMMENT ON MATERIALIZED VIEW public.mv_agg_hour_protocol_attack IS
    'Cube tổng hợp đa chiều theo (bucket_hour, protocol, attack_type) phục vụ bộ lọc tương tác trên Dashboard.';

