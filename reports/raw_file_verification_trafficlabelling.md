# Raw File Verification — 2026-10-10

- Input: `E:\Documents\Vũ-Đình-Hoàn-20239751\Năm 4\Kì 1\Quản trị dữ liệu và trực quan hóa 2\network-traffic-analytics\data\raw\cicids2017_trafficlabelling_v1`
- Files OK: 8/8
- Total size: 1147.4 MB
- Overall: **PASS**

| File | Status | Size (MB) | Cols | Encoding | Delimiter | Rows |
|---|---|---:|---:|---|---|---:|
| Monday-WorkingHours.pcap_ISCX.csv | OK | 256.2 | 85 | utf-8 | ',' | - |
| Tuesday-WorkingHours.pcap_ISCX.csv | OK | 166.6 | 85 | utf-8 | ',' | - |
| Wednesday-workingHours.pcap_ISCX.csv | OK | 272.4 | 85 | utf-8 | ',' | - |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | OK | 87.8 | 85 | utf-8 | ',' | - |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | OK | 103.7 | 85 | utf-8 | ',' | - |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | OK | 71.9 | 85 | utf-8 | ',' | - |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | OK | 97.2 | 85 | utf-8 | ',' | - |
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | OK | 91.6 | 85 | utf-8 | ',' | - |

## Key fields

- `label`: present as `label`
- `flow_id`: present as `flow id`
- `timestamp`: present as `timestamp`
- `src_ip`: present as `source ip`
- `dst_ip`: present as `destination ip`
- `src_port`: present as `source port`
- `dst_port`: present as `destination port`
- `protocol`: present as `protocol`
- `flow_duration`: present as `flow duration`
- `flow_bytes_s`: present as `flow bytes/s`
- `flow_packets_s`: present as `flow packets/s`

## Schema consistency

- Consistent: True
