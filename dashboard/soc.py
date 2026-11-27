"""SOC layer: group labelled attack flows into incidents, enrich them, and score severity.

The dataset is a labelled, historical capture, so an "alert" here is an incident built
from flows whose ground-truth label is an attack. In a live deployment the same table
would be fed by the detection model. Severity, MITRE ATT&CK mapping and playbooks are
analyst rules written for this project (see RULES below), not outputs of a model.
"""
from __future__ import annotations

import pandas as pd

GAP_MINUTES = 15
SEVERITIES = ("critical", "high", "medium", "low")
VOLUME_ESCALATION_FLOWS = 50_000
TRIVIAL_FLOWS = 10

# label -> (base severity, tactic, technique id, technique name)
RULES = {
    "HEARTBLEED": ("critical", "Initial Access", "T1190", "Exploit Public-Facing Application"),
    "INFILTRATION": ("critical", "Execution", "T1204.002", "User Execution: Malicious File"),
    "WEB_ATTACK_SQL_INJECTION": ("critical", "Initial Access", "T1190", "Exploit Public-Facing Application"),
    "DDOS": ("high", "Impact", "T1498", "Network Denial of Service"),
    "DOS_HULK": ("high", "Impact", "T1499.002", "Service Exhaustion Flood"),
    "DOS_GOLDENEYE": ("high", "Impact", "T1499.002", "Service Exhaustion Flood"),
    "DOS_SLOWLORIS": ("high", "Impact", "T1499.002", "Service Exhaustion Flood"),
    "DOS_SLOWHTTPTEST": ("high", "Impact", "T1499.002", "Service Exhaustion Flood"),
    "BOT": ("high", "Command and Control", "T1071", "Application Layer Protocol"),
    "FTP_PATATOR": ("high", "Credential Access", "T1110", "Brute Force"),
    "SSH_PATATOR": ("high", "Credential Access", "T1110", "Brute Force"),
    "WEB_ATTACK_BRUTE_FORCE": ("medium", "Credential Access", "T1110", "Brute Force"),
    "WEB_ATTACK_XSS": ("medium", "Initial Access", "T1190", "Exploit Public-Facing Application"),
    "PORTSCAN": ("medium", "Discovery", "T1046", "Network Service Discovery"),
}

PLAYBOOKS = {
    "PORTSCAN": ["Chặn hoặc giới hạn tốc độ IP nguồn tại firewall", "Đối chiếu các port bị quét với danh mục dịch vụ được phép", "Rà soát log của asset bị quét trong cùng khung giờ", "Theo dõi các cảnh báo tiếp theo từ cùng nguồn (brute force, khai thác)"],
    "FTP_PATATOR": ["Khóa tạm tài khoản bị thử mật khẩu, bật khóa sau N lần sai", "Giới hạn truy cập FTP theo IP hoặc chuyển sang SFTP", "Kiểm tra đăng nhập thành công sau chuỗi thất bại", "Đặt lại mật khẩu các tài khoản nằm trong danh sách bị thử"],
    "SSH_PATATOR": ["Khóa tạm tài khoản bị thử mật khẩu, bật khóa sau N lần sai", "Chỉ cho phép SSH bằng khóa công khai, tắt đăng nhập mật khẩu", "Kiểm tra đăng nhập thành công sau chuỗi thất bại", "Giới hạn SSH theo IP quản trị"],
    "DDOS": ["Kích hoạt giảm thiểu DDoS và rate-limit tại biên", "Xác định tập IP nguồn và chặn theo ngưỡng", "Kiểm tra tình trạng dịch vụ và tài nguyên của asset đích", "Ghi nhận thời điểm bắt đầu và kết thúc cho báo cáo sự cố"],
    "DOS_HULK": ["Bật rate-limit HTTP và bộ lọc request bất thường", "Kiểm tra tải CPU, kết nối của web server", "Chặn IP nguồn tại firewall hoặc WAF", "Ghi nhận thời gian gián đoạn dịch vụ"],
    "DOS_GOLDENEYE": ["Bật rate-limit HTTP và bộ lọc request bất thường", "Kiểm tra tải CPU, kết nối của web server", "Chặn IP nguồn tại firewall hoặc WAF", "Ghi nhận thời gian gián đoạn dịch vụ"],
    "DOS_SLOWLORIS": ["Giảm thời gian chờ kết nối và giới hạn kết nối mỗi IP", "Kiểm tra số kết nối mở dở trên web server", "Chặn IP nguồn tại firewall hoặc WAF", "Cân nhắc đặt reverse proxy trước web server"],
    "DOS_SLOWHTTPTEST": ["Giảm thời gian chờ kết nối và giới hạn kết nối mỗi IP", "Kiểm tra số kết nối mở dở trên web server", "Chặn IP nguồn tại firewall hoặc WAF", "Cân nhắc đặt reverse proxy trước web server"],
    "HEARTBLEED": ["Xác minh phiên bản OpenSSL của asset đích và vá lỗ hổng", "Thu hồi và cấp lại chứng chỉ, khóa riêng có thể bị lộ", "Đặt lại thông tin xác thực đã đi qua dịch vụ TLS này", "Cách ly asset đến khi vá xong"],
    "INFILTRATION": ["Cách ly máy bị nghi nhiễm khỏi mạng nội bộ", "Thu thập bằng chứng bộ nhớ và file đã tải về", "Kiểm tra kết nối từ máy này đến các host nội bộ khác", "Quét IOC trên toàn bộ máy cùng phân đoạn mạng"],
    "BOT": ["Cách ly máy có kết nối C2 và chặn IP/domain C2 tại firewall", "Thu thập tiến trình, persistence và file nghi ngờ", "Tìm máy khác liên lạc với cùng đích C2", "Đặt lại thông tin xác thực người dùng trên máy bị nhiễm"],
    "WEB_ATTACK_BRUTE_FORCE": ["Bật CAPTCHA hoặc khóa tạm sau nhiều lần đăng nhập sai", "Kiểm tra đăng nhập thành công sau chuỗi thất bại", "Chặn IP nguồn tại WAF", "Đặt lại mật khẩu tài khoản bị thử"],
    "WEB_ATTACK_SQL_INJECTION": ["Kiểm tra log ứng dụng và cơ sở dữ liệu theo khung giờ", "Xác định endpoint bị tác động và vá bằng truy vấn tham số hóa", "Đánh giá dữ liệu có thể bị truy xuất", "Bật luật SQLi trên WAF"],
    "WEB_ATTACK_XSS": ["Xác định endpoint phản chiếu dữ liệu và vá bằng mã hóa đầu ra", "Bật luật XSS trên WAF", "Kiểm tra nội dung đã lưu có chứa script", "Rà soát cookie phiên có thể bị lộ"],
}

# Roles written in the CIC-IDS2017 testbed description (UNB); IPs not listed stay unlabelled.
ASSETS = {
    "172.16.0.1": "Firewall / NAT",
    "192.168.10.3": "DNS · Domain Controller",
    "192.168.10.50": "Web server (Ubuntu 16.04)",
    "192.168.10.51": "Ubuntu 12.04 server",
    "192.168.10.5": "Windows 8.1",
    "192.168.10.8": "Windows Vista",
    "192.168.10.9": "Windows 7",
    "192.168.10.12": "Ubuntu 16.04 (64-bit)",
    "192.168.10.14": "Windows 10 (32-bit)",
    "192.168.10.15": "Windows 10 (64-bit)",
    "192.168.10.17": "Ubuntu 14.04 (64-bit)",
    "205.174.165.73": "Máy ngoài mạng · Kali (testbed)",
}

INCIDENT_COLUMNS = ["timestamp", "source_ip", "destination_ip", "destination_port", "attack_type", "label_binary", "packets", "bytes"]


def severity_for(label: str, flows: int) -> str:
    """Base severity from the attack class, then one step up for volume or down for noise."""
    base = RULES.get(label, ("medium",))[0]
    level = SEVERITIES.index(base)
    if flows >= VOLUME_ESCALATION_FLOWS:
        level -= 1
    elif flows < TRIVIAL_FLOWS and base != "critical":
        level += 1
    return SEVERITIES[min(max(level, 0), len(SEVERITIES) - 1)]


def build_incidents(df: pd.DataFrame, names: dict[str, str], gap_minutes: int = GAP_MINUTES) -> list[dict]:
    """One incident = flows with the same label and source IP, split when idle for gap_minutes."""
    attack = df.loc[df.label_binary.eq(1), INCIDENT_COLUMNS].copy()
    if attack.empty:
        return []
    for col in ("source_ip", "destination_ip", "attack_type"):
        attack[col] = attack[col].astype(str)
    attack = attack.sort_values(["attack_type", "source_ip", "timestamp"], kind="stable")
    new = (
        attack.attack_type.ne(attack.attack_type.shift())
        | attack.source_ip.ne(attack.source_ip.shift())
        | attack.timestamp.diff().gt(pd.Timedelta(minutes=gap_minutes))
    )
    attack["inc"] = new.cumsum()
    agg = attack.groupby("inc").agg(
        label=("attack_type", "first"), source_ip=("source_ip", "first"),
        flows=("inc", "size"), first_seen=("timestamp", "min"), last_seen=("timestamp", "max"),
        bytes=("bytes", "sum"), packets=("packets", "sum"), targets=("destination_ip", "nunique"),
    )
    top_targets = (attack.groupby(["inc", "destination_ip"]).size().rename("n").reset_index()
                   .sort_values(["inc", "n"], ascending=[True, False]))
    top_ports = (attack.groupby(["inc", "destination_port"]).size().rename("n").reset_index()
                 .sort_values(["inc", "n"], ascending=[True, False]))
    target_map = {k: [(r.destination_ip, int(r.n)) for r in g.head(5).itertuples()] for k, g in top_targets.groupby("inc")}
    port_map = {k: [(int(r.destination_port), int(r.n)) for r in g.head(5).itertuples()] for k, g in top_ports.groupby("inc")}
    ordered = agg.sort_values(["first_seen", "label", "source_ip"], kind="stable")
    out = []
    for number, (inc, row) in enumerate(ordered.iterrows(), start=1):
        label = row.label
        _, tactic, technique, technique_name = RULES.get(label, ("medium", "Unmapped", "", ""))
        targets = target_map[inc]
        out.append(dict(
            id=f"INC-{number:04d}", label=label, label_name=names.get(label, label),
            severity=severity_for(label, int(row.flows)),
            source_ip=row.source_ip, source_role=ASSETS.get(row.source_ip, ""),
            target_ip=targets[0][0], target_role=ASSETS.get(targets[0][0], ""),
            targets=[dict(ip=ip, flows=n, role=ASSETS.get(ip, "")) for ip, n in targets],
            ports=[dict(port=p, flows=n) for p, n in port_map[inc]],
            target_count=int(row.targets), flows=int(row.flows), packets=int(row.packets), bytes=int(row.bytes),
            first_seen=row.first_seen.isoformat(), last_seen=row.last_seen.isoformat(),
            duration_s=int((row.last_seen - row.first_seen).total_seconds()),
            tactic=tactic, technique=technique, technique_name=technique_name,
            playbook=PLAYBOOKS.get(label, []),
        ))
    return out


def in_scope(incident: dict, f) -> bool:
    """Apply the dashboard filters that make sense for incidents (days, window, label, IP)."""
    first, last = incident["first_seen"], incident["last_seen"]
    if last[:10] < f.start or first[:10] > f.end:
        return False
    if f.after and last < f.after:
        return False
    if f.before and first >= f.before:
        return False
    if f.label == "benign":
        return False
    if f.label not in ("all", "attack") and incident["label"] != f.label:
        return False
    if f.ip and f.ip not in incident["source_ip"] and not any(f.ip in t["ip"] for t in incident["targets"]):
        return False
    if f.source and incident["source_ip"] != f.source:
        return False
    if f.destination and not any(t["ip"] == f.destination for t in incident["targets"]):
        return False
    return True
