# Raw File Verification — 2026-10-12

- Input: `/home/babbyboo/Project/network-traffic-analytics/data/raw/cicids2017_kaggle_v1`
- Files OK: 8/8
- Total size: 843.6 MB
- Overall: **PASS**

| File | Status | Size (MB) | Cols | Encoding | Delimiter | Rows |
|---|---|---:|---:|---|---|---:|
| Monday-WorkingHours.pcap_ISCX.csv | OK | 168.7 | 79 | utf-8 | ',' | - |
| Tuesday-WorkingHours.pcap_ISCX.csv | OK | 128.8 | 79 | utf-8 | ',' | - |
| Wednesday-workingHours.pcap_ISCX.csv | OK | 214.7 | 79 | utf-8 | ',' | - |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | OK | 49.6 | 79 | utf-8 | ',' | - |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | OK | 79.3 | 79 | utf-8 | ',' | - |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | OK | 55.6 | 79 | utf-8 | ',' | - |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | OK | 73.3 | 79 | utf-8 | ',' | - |
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | OK | 73.6 | 79 | utf-8 | ',' | - |

## Key fields

- `label`: present as `label`
- `flow_id`: **NOT FOUND**
- `timestamp`: **NOT FOUND**
- `src_ip`: **NOT FOUND**
- `dst_ip`: **NOT FOUND**
- `src_port`: **NOT FOUND**
- `dst_port`: present as `destination port`
- `protocol`: **NOT FOUND**
- `flow_duration`: present as `flow duration`
- `flow_bytes_s`: present as `flow bytes/s`
- `flow_packets_s`: present as `flow packets/s`

## Schema consistency

- Consistent: True
