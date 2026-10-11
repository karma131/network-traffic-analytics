-- Lược đồ PostgreSQL cho bộ dữ liệu CIC-IDS2017 TrafficLabelling đã làm sạch.
-- 89 cột nguồn khớp với data/processed/clean_cicids2017.parquet.
-- flow_id là dữ liệu nguồn, không phải khóa chính vì giá trị không duy nhất.
-- Importer tạo record_hash từ toàn bộ bản ghi đã xử lý để chống nạp trùng.

CREATE TABLE IF NOT EXISTS public.traffic_flows (
    flow_record_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    record_hash CHAR(64) NOT NULL UNIQUE,

    flow_id TEXT,
    source_ip TEXT NOT NULL,
    source_port INTEGER,
    destination_ip TEXT NOT NULL,
    destination_port INTEGER,
    protocol INTEGER,
    timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL,

    flow_duration BIGINT,
    total_fwd_packets BIGINT,
    total_backward_packets BIGINT,
    total_length_of_fwd_packets BIGINT,
    total_length_of_bwd_packets BIGINT,
    fwd_packet_length_max BIGINT,
    fwd_packet_length_min BIGINT,
    fwd_packet_length_mean DOUBLE PRECISION,
    fwd_packet_length_std DOUBLE PRECISION,
    bwd_packet_length_max BIGINT,
    bwd_packet_length_min BIGINT,
    bwd_packet_length_mean DOUBLE PRECISION,
    bwd_packet_length_std DOUBLE PRECISION,
    flow_bytes_s DOUBLE PRECISION,
    flow_packets_s DOUBLE PRECISION,
    flow_iat_mean DOUBLE PRECISION,
    flow_iat_std DOUBLE PRECISION,
    flow_iat_max BIGINT,
    flow_iat_min BIGINT,
    fwd_iat_total BIGINT,
    fwd_iat_mean DOUBLE PRECISION,
    fwd_iat_std DOUBLE PRECISION,
    fwd_iat_max BIGINT,
    fwd_iat_min BIGINT,
    bwd_iat_total BIGINT,
    bwd_iat_mean DOUBLE PRECISION,
    bwd_iat_std DOUBLE PRECISION,
    bwd_iat_max BIGINT,
    bwd_iat_min BIGINT,
    fwd_psh_flags BIGINT,
    bwd_psh_flags BIGINT,
    fwd_urg_flags BIGINT,
    bwd_urg_flags BIGINT,
    fwd_header_length BIGINT,
    bwd_header_length BIGINT,
    fwd_packets_s DOUBLE PRECISION,
    bwd_packets_s DOUBLE PRECISION,
    min_packet_length BIGINT,
    max_packet_length BIGINT,
    packet_length_mean DOUBLE PRECISION,
    packet_length_std DOUBLE PRECISION,
    packet_length_variance DOUBLE PRECISION,
    fin_flag_count BIGINT,
    syn_flag_count BIGINT,
    rst_flag_count BIGINT,
    psh_flag_count BIGINT,
    ack_flag_count BIGINT,
    urg_flag_count BIGINT,
    cwe_flag_count BIGINT,
    ece_flag_count BIGINT,
    down_up_ratio BIGINT,
    average_packet_size DOUBLE PRECISION,
    avg_fwd_segment_size DOUBLE PRECISION,
    avg_bwd_segment_size DOUBLE PRECISION,
    fwd_header_length_1 BIGINT,
    fwd_avg_bytes_bulk BIGINT,
    fwd_avg_packets_bulk BIGINT,
    fwd_avg_bulk_rate BIGINT,
    bwd_avg_bytes_bulk BIGINT,
    bwd_avg_packets_bulk BIGINT,
    bwd_avg_bulk_rate BIGINT,
    subflow_fwd_packets BIGINT,
    subflow_fwd_bytes BIGINT,
    subflow_bwd_packets BIGINT,
    subflow_bwd_bytes BIGINT,
    init_win_bytes_forward BIGINT,
    init_win_bytes_backward BIGINT,
    act_data_pkt_fwd BIGINT,
    min_seg_size_forward BIGINT,
    active_mean DOUBLE PRECISION,
    active_std DOUBLE PRECISION,
    active_max BIGINT,
    active_min BIGINT,
    idle_mean DOUBLE PRECISION,
    idle_std DOUBLE PRECISION,
    idle_max BIGINT,
    idle_min BIGINT,

    label_raw TEXT NOT NULL,
    source_file TEXT NOT NULL,
    capture_day DATE,
    attack_type TEXT NOT NULL,
    label_binary SMALLINT NOT NULL CHECK (label_binary IN (0, 1))
);

-- Tạo chỉ mục cho các truy vấn lọc timestamp và chuỗi thời gian.
CREATE INDEX IF NOT EXISTS idx_traffic_flows_timestamp
    ON public.traffic_flows (timestamp);

CREATE INDEX IF NOT EXISTS idx_traffic_flows_label_timestamp
    ON public.traffic_flows (label_binary, timestamp);

CREATE INDEX IF NOT EXISTS idx_traffic_flows_attack_type
    ON public.traffic_flows (attack_type);

CREATE INDEX IF NOT EXISTS idx_traffic_flows_protocol
    ON public.traffic_flows (protocol);

CREATE INDEX IF NOT EXISTS idx_traffic_flows_source_ip
    ON public.traffic_flows (source_ip);

CREATE INDEX IF NOT EXISTS idx_traffic_flows_destination_ip
    ON public.traffic_flows (destination_ip);

COMMENT ON TABLE public.traffic_flows IS
    'Các bản ghi flow CIC-IDS2017 đã làm sạch; đơn vị feature theo định nghĩa của dữ liệu nguồn.';
COMMENT ON COLUMN public.traffic_flows.flow_record_id IS
    'Khóa chính thay thế do database sinh; flow_id trong dữ liệu nguồn không duy nhất.';
COMMENT ON COLUMN public.traffic_flows.record_hash IS
    'SHA-256 của bản ghi đã chuẩn hóa, dùng để bảo đảm import lặp có tính idempotent.';
COMMENT ON COLUMN public.traffic_flows.timestamp IS
    'Timestamp được lưu không kèm múi giờ vì dữ liệu nguồn chưa xác định timezone.';
