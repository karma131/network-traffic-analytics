/* FlowLens SOC layer: Command Center, Alert Queue, incident drawer, replay stream.
   Loaded after app.js; shares its globals (S, api, esc, num, pct, bytes, badge ...). */
'use strict';

const SEV = {
  critical: {label: 'Critical', color: '#ff4d6d', rank: 0},
  high: {label: 'High', color: '#ff8a3d', rank: 1},
  medium: {label: 'Medium', color: '#f5c542', rank: 2},
  low: {label: 'Low', color: '#4cc3ff', rank: 3},
};
const STATUS = {new: 'Mới', investigating: 'Đang điều tra', escalated: 'Đã nâng cấp', resolved: 'Đã xử lý', false_positive: 'Báo động giả'};
const OPEN_STATUS = new Set(['new', 'investigating', 'escalated']);
const TACTICS = ['Initial Access', 'Execution', 'Credential Access', 'Discovery', 'Command and Control', 'Impact'];
const TACTIC_VI = {'Initial Access': 'Truy cập ban đầu', Execution: 'Thực thi', 'Credential Access': 'Đánh cắp thông tin xác thực', Discovery: 'Khám phá', 'Command and Control': 'Điều khiển từ xa', Impact: 'Gây gián đoạn'};
const SOC_VIEWS = ['overview', 'incidents'];
const STORE_KEY = 'flowlens.soc.v1';

const work = (() => {
  let data = null;
  try { data = JSON.parse(localStorage.getItem(STORE_KEY)); } catch { data = null; }
  return data && typeof data === 'object' ? {status: {}, notes: {}, checks: {}, log: {}, ...data} : {status: {}, notes: {}, checks: {}, log: {}};
})();
function saveWork() { try { localStorage.setItem(STORE_KEY, JSON.stringify(work)); } catch { /* private mode: state lives for this tab only */ } }

const statusOf = id => work.status[id] || 'new';
const isOpen = i => OPEN_STATUS.has(statusOf(i.id));
const incidents = () => S.inc?.items || [];
const sevBadge = s => `<span class="sev sev-${s}">${SEV[s].label.toUpperCase()}</span>`;
const statusBadge = id => `<span class="status status-${statusOf(id)}">${STATUS[statusOf(id)]}</span>`;
const incTitle = i => `${i.label_name} · ${i.source_ip} → ${i.target_ip}`;
const stampShort = v => v ? v.slice(8, 10) + '/' + v.slice(5, 7) + ' ' + v.slice(11, 19) : '—';
const duration = s => s < 60 ? `${s} giây` : s < 3600 ? `${Math.round(s / 60)} phút` : `${Math.floor(s / 3600)} giờ ${Math.round(s % 3600 / 60)} phút`;
const techniqueUrl = t => 'https://attack.mitre.org/techniques/' + t.replace('.', '/') + '/';
const byRank = (a, b) => SEV[a.severity].rank - SEV[b.severity].rank || b.first_seen.localeCompare(a.first_seen);
const roleText = r => r ? `<span class="role">${esc(r)}</span>` : '';
const isSoc = () => SOC_VIEWS.includes(S.view);

/* ---------- header, rail and status strip ---------- */
function threatLevel(items) {
  const open = items.filter(isOpen);
  const has = s => open.some(i => i.severity === s);
  if (has('critical')) return ['CRITICAL', 'critical'];
  if (has('high')) return ['HIGH', 'high'];
  if (has('medium')) return ['ELEVATED', 'medium'];
  if (has('low')) return ['GUARDED', 'low'];
  return ['NORMAL', 'ok'];
}
function updateHeader() {
  const items = incidents(), open = items.filter(isOpen);
  const [level, cls] = threatLevel(items);
  const el = $('#hdr-threat');
  if (el) { el.className = 'threat threat-' + cls; el.innerHTML = `<span>MỨC ĐE DỌA</span><strong>${level}</strong>`; }
  const pills = $('#hdr-sev');
  if (pills) pills.innerHTML = Object.keys(SEV).map(s => `<a class="sev-pill sev-${s}" href="#incidents" data-sev-link="${s}" ${tip(`${open.filter(i => i.severity === s).length} incident ${SEV[s].label} đang mở`)}><i></i>${SEV[s].label[0]}<b>${open.filter(i => i.severity === s).length}</b></a>`).join('');
  const badgeEl = $('#rail-open');
  if (badgeEl) { badgeEl.textContent = open.length; badgeEl.hidden = !items.length; }
}
function setClock(ts) { const el = $('#hdr-clock'); if (el) el.textContent = ts ? stamp(ts) : '—'; }

/* ---------- shared pieces ---------- */
function socKpi(label, value, foot, cls = '', icon = '') {
  return `<article class="card kpi ${cls}"><div class="label">${label}</div>${icon ? `<span class="kpi-icon" aria-hidden="true">${icon}</span>` : ''}<strong>${value}</strong><div class="kpi-footer">${foot}</div></article>`;
}
function replayNotice() {
  return `<div class="replay-note" role="note"><span class="replay-dot"></span><b>HISTORICAL REPLAY</b><span>Dữ liệu CIC-IDS2017 có nhãn, thu 03–07/07/2017. Incident được gom từ flow mang nhãn tấn công (cùng nhãn và IP nguồn, nghỉ quá ${S.inc?.gap_minutes || 15} phút thì tách). Đây không phải cảnh báo thời gian thực.</span></div>`;
}
function groupSum(rows, keyFn) {
  const m = new Map();
  for (const r of rows) for (const [k, v, extra] of keyFn(r)) {
    const cur = m.get(k) || {key: k, flows: 0, incidents: 0, labels: new Set(), extra: extra};
    cur.flows += v; cur.incidents += 1; cur.labels.add(r.label_name); m.set(k, cur);
  }
  return [...m.values()].sort((a, b) => b.flows - a.flows);
}

/* ---------- Gantt of incidents ---------- */
function gantt(items) {
  if (!items.length) return empty('Không có incident trong phạm vi đã chọn.');
  const days = S.meta.days.filter(d => d >= S.filters.start && d <= S.filters.end);
  const cov = new Map(S.data.coverage.map(c => [c.day, c]));
  const W = 900, L = 168, R = 14, T = 28, row = 24;
  const labels = [...new Map(items.map(i => [i.label, i.label_name])).entries()];
  const H = T + labels.length * row + 12;
  const dayW = (W - L - R) / days.length;
  const span = d => { const c = cov.get(d); if (!c) return null; const t0 = Date.parse(c.min.slice(0, 13) + ':00:00'); return [t0, Date.parse(c.max.slice(0, 13) + ':00:00') + 3600000]; };
  const x = (ts, anchorDay) => {
    const d = ts.slice(0, 10), di = days.indexOf(anchorDay || d), s = span(anchorDay || d);
    if (di < 0 || !s) return null;
    const f = Math.min(1, Math.max(0, (Date.parse(ts) - s[0]) / (s[1] - s[0])));
    return L + di * dayW + f * dayW;
  };
  let svg = '';
  days.forEach((d, di) => {
    svg += `<rect x="${L + di * dayW}" y="${T - 6}" width="${dayW}" height="${labels.length * row + 6}" fill="${di % 2 ? 'transparent' : '#ffffff06'}"/><text x="${L + di * dayW + dayW / 2}" y="${T - 12}" text-anchor="middle">${date(d)}</text>`;
    const s = span(d);
    if (s) for (let h = 0; h <= (s[1] - s[0]) / 3600000; h += 3) { const px = L + di * dayW + h * 3600000 / (s[1] - s[0]) * dayW; svg += `<line x1="${px}" x2="${px}" y1="${T - 6}" y2="${T + labels.length * row}" style="stroke:var(--line)" stroke-dasharray="2 4"/>`; }
  });
  labels.forEach(([k, name], r) => {
    const y = T + r * row;
    svg += `<line x1="${L}" x2="${W - R}" y1="${y + row}" y2="${y + row}" style="stroke:var(--line)"/><circle cx="12" cy="${y + row / 2}" r="4" fill="${labelColor(k)}"/><text x="24" y="${y + row / 2 + 4}">${esc(name)}</text>`;
    for (const i of items.filter(i => i.label === k)) {
      const a = x(i.first_seen), day = i.first_seen.slice(0, 10);
      const sameDay = i.last_seen.slice(0, 10) === day;
      const b = sameDay ? x(i.last_seen) : x(i.first_seen.slice(0, 10) + 'T23:59:59', day);
      if (a === null || b === null) continue;
      const w = Math.max(6, b - a);
      svg += `<rect class="gantt-bar ${isOpen(i) ? '' : 'closed'}" x="${a}" y="${y + 5}" width="${w}" height="${row - 10}" rx="3" fill="${SEV[i.severity].color}" data-inc="${i.id}" tabindex="0" role="button" aria-label="${esc(i.id + ' ' + incTitle(i))}" ${tip(`${i.id} · ${SEV[i.severity].label}\n${incTitle(i)}\n${num(i.flows)} flow · ${duration(i.duration_s)}\n${stampShort(i.first_seen)} → ${stampShort(i.last_seen)}\nChọn để mở chi tiết`)}/>`;
    }
  });
  return `<div class="chart gantt"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Dòng thời gian incident theo loại tấn công">${svg}</svg></div><div class="chart-legend">${Object.entries(SEV).map(([k, v]) => `<span><i class="legend-dot" style="background:${v.color}"></i>${v.label}</span>`).join('')}<span class="muted">Mỗi thanh là một incident · giờ thu thập dataset · tách từng ngày</span></div>`;
}

/* ---------- replay stream ---------- */
const replay = {idx: null, timer: null, speed: 1};
function feedItems() {
  const asc = [...incidents()].sort((a, b) => a.first_seen.localeCompare(b.first_seen));
  return replay.idx === null ? asc : asc.slice(0, replay.idx);
}
function feedHtml() {
  const shown = feedItems().reverse();
  if (!shown.length) return empty('Đang chờ sự kiện đầu tiên…');
  return shown.map((i, n) => `<button class="feed-item ${n === 0 && replay.idx !== null ? 'fresh' : ''}" data-inc="${i.id}"><span class="feed-time">${stampShort(i.first_seen)}</span>${sevBadge(i.severity)}<span class="feed-main"><strong>${esc(i.label_name)}</strong><small>${esc(i.source_ip)} → ${esc(i.target_ip)} · ${num(i.flows)} flow</small></span><span class="tag mono">${esc(i.technique)}</span></button>`).join('');
}
function feedCard() {
  const total = incidents().length;
  return `<section class="card feed-card"><div class="card-header"><div><div class="eyebrow">ALERT STREAM</div><h2>Luồng cảnh báo</h2><p id="feed-count">${replay.idx === null ? `${num(total)} incident trong phạm vi` : `${num(replay.idx)} / ${num(total)} incident đã phát`}</p></div><div class="replay-controls"><button class="icon-btn" data-replay="toggle" id="replay-toggle" aria-label="Phát hoặc tạm dừng">${replay.timer ? '❚❚' : '▶'}</button><button class="icon-btn" data-replay="reset" aria-label="Về trạng thái đầy đủ">⟲</button><button class="speed-btn" data-replay="speed" id="replay-speed" aria-label="Đổi tốc độ phát">${replay.speed}×</button></div></div><div class="feed" id="feed">${feedHtml()}</div></section>`;
}
function renderFeed() {
  const feed = $('#feed');
  if (!feed) { stopReplay(); return; }
  feed.innerHTML = feedHtml();
  const total = incidents().length;
  $('#feed-count').textContent = replay.idx === null ? `${num(total)} incident trong phạm vi` : `${num(replay.idx)} / ${num(total)} incident đã phát`;
  const t = $('#replay-toggle'); if (t) t.textContent = replay.timer ? '❚❚' : '▶';
}
function stopReplay() { clearInterval(replay.timer); replay.timer = null; }
function tick() {
  const total = incidents().length;
  if (!$('#feed') || replay.idx >= total) { stopReplay(); renderFeed(); return; }
  replay.idx += 1;
  const last = feedItems().at(-1);
  if (last) { setClock(last.first_seen); if (SEV[last.severity].rank <= 1) toast(`${SEV[last.severity].label.toUpperCase()} · ${incTitle(last)}`); }
  renderFeed();
  if (replay.idx >= total) { stopReplay(); renderFeed(); }
}
function replayAction(action) {
  if (action === 'toggle') {
    if (replay.timer) { stopReplay(); renderFeed(); return; }
    if (replay.idx === null || replay.idx >= incidents().length) replay.idx = 0;
    replay.timer = setInterval(tick, 1800 / replay.speed);
    renderFeed(); tick();
  } else if (action === 'reset') { stopReplay(); replay.idx = null; setClock(''); renderFeed(); }
  else if (action === 'speed') {
    replay.speed = {1: 2, 2: 4, 4: 1}[replay.speed];
    $('#replay-speed').textContent = replay.speed + '×';
    if (replay.timer) { stopReplay(); replay.timer = setInterval(tick, 1800 / replay.speed); }
  }
}

/* ---------- Command Center ---------- */
function mitreStrip(items) {
  const cols = TACTICS.map(t => {
    const rows = items.filter(i => i.tactic === t);
    const techs = [...new Map(rows.map(i => [i.technique, i.technique_name])).entries()];
    return {t, rows, techs, flows: rows.reduce((a, i) => a + i.flows, 0)};
  });
  const maxRows = Math.max(1, ...cols.map(c => c.rows.length));
  return `<div class="mitre">${cols.map(c => `<div class="mitre-col ${c.rows.length ? 'hit' : ''}"><div class="mitre-head"><small>${esc(TACTIC_VI[c.t])}</small><strong>${esc(c.t)}</strong></div><div class="mitre-count"><b>${c.rows.length}</b><span>incident</span></div><div class="bar-track"><span class="bar-fill" style="width:${c.rows.length / maxRows * 100}%;background:${c.rows.some(i => i.severity === 'critical') ? SEV.critical.color : c.rows.some(i => i.severity === 'high') ? SEV.high.color : COLORS.blue}"></span></div><div class="mitre-techs">${c.techs.length ? c.techs.map(([id, name]) => `<a class="tech" href="${techniqueUrl(id)}" target="_blank" rel="noopener" ${tip(name + '\nMở MITRE ATT&CK')}>${esc(id)}</a>`).join('') : '<span class="muted">Không có</span>'}</div><small class="muted">${num(c.flows)} flow</small></div>`).join('')}</div>`;
}
function attackerCard(items) {
  const rows = groupSum(items, i => [[i.source_ip, i.flows, i.source_role]]).slice(0, 6);
  if (!rows.length) return empty();
  const max = rows[0].flows;
  return rows.map(r => `<div class="bar-item"><div class="bar-label">${filterButton('source', r.key, esc(r.key), 'cell-button')}${roleText(r.extra)}<span class="bar-value">${num(r.flows)} flow</span></div><div class="bar-track"><span class="bar-fill" style="width:${r.flows / max * 100}%;background:${SEV.high.color}"></span></div><div class="bar-meta"><span>${r.incidents} incident</span><span>${[...r.labels].slice(0, 2).map(esc).join(', ')}${r.labels.size > 2 ? ` +${r.labels.size - 2}` : ''}</span></div></div>`).join('');
}
function targetCard(items) {
  const rows = groupSum(items, i => i.targets.map(t => [t.ip, t.flows, t.role])).slice(0, 6);
  if (!rows.length) return empty();
  const max = rows[0].flows;
  return rows.map(r => `<div class="bar-item"><div class="bar-label">${filterButton('destination', r.key, esc(r.key), 'cell-button')}${roleText(r.extra)}<span class="bar-value">${num(r.flows)} flow</span></div><div class="bar-track"><span class="bar-fill" style="width:${r.flows / max * 100}%;background:${SEV.critical.color}"></span></div><div class="bar-meta"><span>${r.incidents} incident</span><span>${[...r.labels].slice(0, 2).map(esc).join(', ')}${r.labels.size > 2 ? ` +${r.labels.size - 2}` : ''}</span></div></div>`).join('');
}
function incidentRows(list, withStatus = true) {
  return list.map(i => `<tr class="inc-row" data-inc="${i.id}" tabindex="0"><td>${sevBadge(i.severity)}</td><td class="mono">${i.id}</td><td class="inc-title"><strong>${esc(i.label_name)}</strong><small>${esc(i.source_ip)}${roleText(i.source_role)} → ${esc(i.target_ip)}${roleText(i.target_role)}${i.target_count > 1 ? ` · +${i.target_count - 1} đích` : ''}</small></td>${withStatus ? `<td>${statusBadge(i.id)}</td>` : ''}<td><a class="tech" href="${techniqueUrl(i.technique)}" target="_blank" rel="noopener">${esc(i.technique)}</a><small class="muted block">${esc(i.tactic)}</small></td><td class="mono">${num(i.flows)}</td><td class="mono">${bytes(i.bytes)}</td><td class="mono">${stampShort(i.first_seen)}<small class="muted block">${duration(i.duration_s)}</small></td></tr>`).join('');
}
function detectionHealth() {
  const all = S.models?.models;
  if (!all) return empty('Chưa tải được kết quả mô hình.');
  const time = all.find(m => m.model_name === S.model && m.split === 'time_based'), random = all.find(m => m.model_name === S.model && m.split === 'random_stratified');
  if (!time || !random) return empty();
  const row = (name, key, tone) => `<div class="health-row"><span>${name}</span><div class="bar-track"><span class="bar-fill" style="width:${time.metrics[key] * 100}%;background:${tone}"></span></div><strong>${pct(time.metrics[key])}</strong></div>`;
  return `<div class="health"><div class="health-model"><strong>${esc(time.display_name)}</strong><span class="tag">TIME SPLIT</span></div>${row('Recall', 'recall', COLORS.blue)}${row('Precision', 'precision', COLORS.teal)}${row('FPR', 'fpr', SEV.medium.color)}<div class="health-drift"><span>Recall random split</span><b>${pct(random.metrics.recall)}</b><span class="arrow">→</span><b class="red">${pct(time.metrics.recall)}</b></div></div><div class="card-note">Kết quả đánh giá đã lưu trên tập test cố định, không chạy suy luận trực tiếp. Chênh lệch giữa hai split cho thấy giới hạn khái quát theo thời gian.</div>`;
}
function commandCenter() {
  const items = incidents(), open = items.filter(isOpen), t = S.data.totals;
  const count = s => open.filter(i => i.severity === s).length;
  const targets = new Set(items.flatMap(i => i.targets.map(x => x.ip))), sources = new Set(items.map(i => i.source_ip));
  const ranked = [...open].sort(byRank).slice(0, 8);
  return `${intro('Command Center', 'Giám sát incident, kỹ thuật tấn công và tình trạng phát hiện trên toàn bộ dữ liệu.', `<div class="intro-actions">${segment('preset', [['all', 'Toàn bộ 5 ngày'], ['2017-07-05', '05/07 · DoS'], ['2017-07-07', '07/07 · PortScan / DDoS']], S.filters.start === S.filters.end ? S.filters.start : 'all')}</div>`)}${replayNotice()}
<section class="kpis soc-kpis">${socKpi('INCIDENT ĐANG MỞ', num(open.length), `${num(items.length)} incident trong phạm vi`, 'kpi-open', '◎')}${socKpi('CRITICAL', num(count('critical')), 'Cần xử lý ngay', 'kpi-critical', '▲')}${socKpi('HIGH', num(count('high')), 'Ưu tiên cao', 'kpi-high', '▲')}${socKpi('MEDIUM · LOW', `${num(count('medium'))} · ${num(count('low'))}`, 'Theo dõi và xếp lịch', 'kpi-medium', '△')}${socKpi('FLOW ĐỘC HẠI', num(t.attacks), `${pct(t.attacks, t.flows)} trên ${num(t.flows)} flow`, '', '♧')}${socKpi('TÀI SẢN BỊ NHẮM', num(targets.size), `${num(sources.size)} IP nguồn tấn công`, '', '◈')}</section>
<div class="grid main-grid"><div class="stack"><section class="card">${heading('Lưu lượng và hoạt động tấn công', 'Kéo trên biểu đồ để chọn cửa sổ thời gian cho toàn bộ trang', segment('metric', [['flows', 'Flow'], ['bytes', 'Bytes'], ['packets', 'Packets']], S.metric))}<div class="card-content">${timeline()}</div></section><section class="card">${heading('Dòng thời gian incident', 'Mỗi thanh là một incident, màu theo mức độ nghiêm trọng', badge(`${items.length} INCIDENT`, 'red'))}<div class="card-content">${gantt(items)}</div></section></div>${feedCard()}</div>
<section class="card section-spacer">${heading('Kill chain theo MITRE ATT&CK', 'Số incident theo chiến thuật; kỹ thuật được gán theo luật của dự án, không phải đầu ra mô hình', badge('ATT&CK MAPPING'))}<div class="card-content">${mitreStrip(items)}</div></section>
<div class="grid three"><section class="card">${heading('Nguồn tấn công hàng đầu', 'Gộp theo IP nguồn của incident')}<div class="card-content">${attackerCard(items)}</div><div class="card-note">172.16.0.1 là firewall/NAT của testbed, nên IP attacker thực có thể bị che. Vai trò lấy từ mô tả testbed CIC-IDS2017.</div></section><section class="card">${heading('Tài sản bị nhắm hàng đầu', 'Tổng flow tấn công theo IP đích')}<div class="card-content">${targetCard(items)}</div></section><section class="card">${heading('Tình trạng phát hiện', 'Mô hình đã chọn ở Detection Engineering', `<a href="#models" class="caption">Chi tiết →</a>`)}<div class="card-content">${detectionHealth()}</div></section></div>
<section class="card section-spacer">${heading('Incident ưu tiên', 'Đang mở, sắp theo mức độ rồi theo thời gian', `<a href="#incidents" class="caption">Mở Alert Queue →</a>`)}<div class="table-wrap"><table class="inc-table"><thead><tr><th>Mức độ</th><th>ID</th><th>Incident</th><th>Trạng thái</th><th>ATT&CK</th><th>Flow</th><th>Bytes</th><th>Bắt đầu</th></tr></thead><tbody>${incidentRows(ranked)}</tbody></table>${ranked.length ? '' : empty('Không còn incident đang mở trong phạm vi.')}</div></section>`;
}

/* ---------- Alert Queue ---------- */
const queue = {sev: new Set(Object.keys(SEV)), status: 'open', sort: 'severity'};
function queueItems() {
  let list = incidents().filter(i => queue.sev.has(i.severity));
  if (queue.status === 'open') list = list.filter(isOpen);
  else if (queue.status !== 'all') list = list.filter(i => statusOf(i.id) === queue.status);
  const sorters = {severity: byRank, time: (a, b) => b.first_seen.localeCompare(a.first_seen), flows: (a, b) => b.flows - a.flows};
  return list.sort(sorters[queue.sort]);
}
function alertQueue() {
  const items = incidents(), shown = queueItems();
  const sevCount = s => items.filter(i => i.severity === s).length;
  return `${intro('Alert Queue', 'Danh sách incident cần phân loại. Chọn một dòng để xem chứng cứ, kỹ thuật ATT&CK và quy trình xử lý.', `<button class="button soft" data-inc-export="csv">↓ CSV · ${num(shown.length)} incident</button>`)}${replayNotice()}
<section class="card queue-toolbar"><div class="queue-group"><span class="control-label">MỨC ĐỘ</span>${Object.entries(SEV).map(([k, v]) => `<button class="sev-toggle sev-${k} ${queue.sev.has(k) ? 'on' : ''}" data-queue-sev="${k}" aria-pressed="${queue.sev.has(k)}"><i></i>${v.label}<b>${sevCount(k)}</b></button>`).join('')}</div><div class="queue-group"><label class="control-label" for="queue-status">TRẠNG THÁI</label><select id="queue-status" class="queue-select"><option value="open" ${queue.status === 'open' ? 'selected' : ''}>Đang mở</option><option value="all" ${queue.status === 'all' ? 'selected' : ''}>Tất cả</option>${Object.entries(STATUS).map(([k, v]) => `<option value="${k}" ${queue.status === k ? 'selected' : ''}>${v}</option>`).join('')}</select><label class="control-label" for="queue-sort">SẮP XẾP</label><select id="queue-sort" class="queue-select"><option value="severity" ${queue.sort === 'severity' ? 'selected' : ''}>Mức độ</option><option value="time" ${queue.sort === 'time' ? 'selected' : ''}>Mới nhất</option><option value="flows" ${queue.sort === 'flows' ? 'selected' : ''}>Số flow</option></select></div></section>
<section class="card"><div class="table-wrap"><table class="inc-table"><thead><tr><th>Mức độ</th><th>ID</th><th>Incident</th><th>Trạng thái</th><th>ATT&CK</th><th>Flow</th><th>Bytes</th><th>Bắt đầu</th></tr></thead><tbody>${incidentRows(shown)}</tbody></table>${shown.length ? '' : empty('Không có incident khớp bộ lọc hiện tại.')}</div><div class="table-footer"><span>${num(shown.length)} / ${num(items.length)} incident · trạng thái và ghi chú lưu trên trình duyệt này</span><span>Mức độ = loại tấn công, tăng bậc khi từ ${num(50000)} flow, giảm bậc khi dưới 10 flow</span></div></section>`;
}
function exportIncidents() {
  const rows = queueItems().map(i => ({id: i.id, severity: i.severity, status: STATUS[statusOf(i.id)], label: i.label_name, source_ip: i.source_ip, target_ip: i.target_ip, targets: i.target_count, tactic: i.tactic, technique: i.technique, flows: i.flows, bytes: i.bytes, first_seen: i.first_seen, last_seen: i.last_seen}));
  downloadCSV(rows, 'flowlens-incidents.csv'); toast(`Đã xuất ${rows.length} incident.`);
}

/* ---------- incident drawer ---------- */
function drawerOpen() { const d = $('#drawer'); d.hidden = false; document.body.classList.add('drawer-open'); requestAnimationFrame(() => d.classList.add('open')); }
function drawerClose() { const d = $('#drawer'); d.classList.remove('open'); document.body.classList.remove('drawer-open'); S.drawer = null; setTimeout(() => { if (!d.classList.contains('open')) d.hidden = true; }, 180); }
function miniTimeline(rows) {
  if (!rows.length) return empty();
  const W = 520, H = 120, L = 40, T = 8, B = 22, max = Math.max(1, ...rows.map(r => r.flows));
  const bw = (W - L - 6) / rows.length;
  const bars = rows.map((r, i) => `<rect x="${L + i * bw}" y="${T + (H - T - B) * (1 - r.flows / max)}" width="${Math.max(1, bw - 1)}" height="${(H - T - B) * r.flows / max}" fill="${COLORS.blue}" ${tip(`${stampShort(r.timestamp)}\n${num(r.flows)} flow · ${bytes(r.bytes)}`)}/>`).join('');
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Số flow mỗi phút của incident"><line x1="${L}" x2="${W - 6}" y1="${H - B}" y2="${H - B}" style="stroke:var(--line)"/><text x="${L - 6}" y="${T + 8}" text-anchor="end">${short(max)}</text><text x="${L - 6}" y="${H - B}" text-anchor="end">0</text>${bars}<text x="${L}" y="${H - 6}">${stampShort(rows[0].timestamp)}</text><text x="${W - 6}" y="${H - 6}" text-anchor="end">${stampShort(rows.at(-1).timestamp)}</text></svg></div>`;
}
function drawerHtml(d) {
  const i = d.incident, log = work.log[i.id] || [], checks = work.checks[i.id] || [];
  const kv = [['Nhãn (ground truth)', esc(i.label_name)], ['IP nguồn', `${esc(i.source_ip)}${roleText(i.source_role)}`], ['Đích chính', `${esc(i.target_ip)}${roleText(i.target_role)}`], ['Số IP đích', num(i.target_count)], ['Số flow', num(i.flows)], ['Packets', num(i.packets)], ['Bytes', bytes(i.bytes)], ['Giao thức', d.protocols.map(p => `${proto(p.protocol)} ${num(p.flows)}`).join(' · ')], ['Bắt đầu', stamp(i.first_seen)], ['Kết thúc', stamp(i.last_seen)], ['Thời lượng', duration(i.duration_s)]];
  return `<div class="drawer-head"><div><div class="eyebrow">INCIDENT · ${i.id}</div><h2>${esc(i.label_name)}</h2><p>${esc(i.source_ip)} → ${esc(i.target_ip)}</p></div><div class="drawer-badges">${sevBadge(i.severity)}<button class="icon-button" data-drawer-close aria-label="Đóng">×</button></div></div>
<div class="drawer-body">
<section class="drawer-sec"><h3>Trạng thái xử lý</h3><div class="status-row">${Object.entries(STATUS).map(([k, v]) => `<button class="status-btn status-${k} ${statusOf(i.id) === k ? 'active' : ''}" data-set-status="${k}" data-inc-id="${i.id}" aria-pressed="${statusOf(i.id) === k}">${v}</button>`).join('')}</div></section>
<section class="drawer-sec"><h3>Tóm tắt</h3><div class="kv">${kv.map(([k, v]) => `<div><span>${k}</span><strong>${v}</strong></div>`).join('')}</div></section>
<section class="drawer-sec"><h3>MITRE ATT&CK</h3><div class="mitre-line"><span class="tag">${esc(i.tactic)}</span><a class="tech" href="${techniqueUrl(i.technique)}" target="_blank" rel="noopener">${esc(i.technique)}</a><span>${esc(i.technique_name)}</span></div><p class="muted small">Kỹ thuật được gán theo luật của dự án cho từng loại nhãn; chưa phải kết luận của analyst.</p></section>
<section class="drawer-sec"><h3>Hoạt động theo phút</h3>${miniTimeline(d.timeline)}</section>
<section class="drawer-sec two-col"><div><h3>Cổng đích</h3>${i.ports.map(p => `<div class="mini-row"><span class="mono">${esc(p.port)}</span><div class="bar-track"><span class="bar-fill" style="width:${p.flows / i.ports[0].flows * 100}%;background:${COLORS.blue}"></span></div><b>${num(p.flows)}</b></div>`).join('')}</div><div><h3>IP đích</h3>${i.targets.map(t => `<div class="mini-row"><span class="mono">${esc(t.ip)}</span><div class="bar-track"><span class="bar-fill" style="width:${t.flows / i.targets[0].flows * 100}%;background:${SEV.critical.color}"></span></div><b>${num(t.flows)}</b></div>`).join('')}</div></section>
<section class="drawer-sec"><h3>Quy trình đề xuất</h3><ul class="playbook">${i.playbook.map((s, n) => `<li><label><input type="checkbox" data-check="${i.id}:${n}" ${checks[n] ? 'checked' : ''}><span>${esc(s)}</span></label></li>`).join('')}</ul></section>
<section class="drawer-sec"><h3>Ghi chú của analyst</h3><textarea id="inc-note" data-note="${i.id}" rows="3" placeholder="Ghi nhận phát hiện, quyết định và bước tiếp theo…">${esc(work.notes[i.id] || '')}</textarea><p class="muted small">Ghi chú và trạng thái chỉ lưu trong trình duyệt này.</p></section>
${log.length ? `<section class="drawer-sec"><h3>Nhật ký thao tác</h3><ul class="audit">${log.slice().reverse().map(e => `<li><time>${esc(e.at)}</time>${esc(e.text)}</li>`).join('')}</ul></section>` : ''}
</div><div class="drawer-foot"><button class="button primary" data-hunt="${i.id}">Điều tra flow gốc →</button><button class="button soft" data-inc-json="${i.id}">↓ JSON</button></div>`;
}
async function openIncident(id) {
  S.drawer = id;
  const panel = $('#drawer-panel');
  panel.innerHTML = `<div class="loading-state"><span class="spinner"></span><p>Đang tải incident ${esc(id)}…</p></div>`;
  drawerOpen();
  try {
    const d = await api('incident', {id});
    if (S.drawer !== id) return;
    S.drawerData = d;
    panel.innerHTML = drawerHtml(d);
    panel.scrollTop = 0;
  } catch (e) { panel.innerHTML = `<div class="error-box"><p>${esc(e.message)}</p><button class="button soft" data-drawer-close>Đóng</button></div>`; }
}
function setStatus(id, status) {
  const prev = statusOf(id);
  if (prev === status) return;
  work.status[id] = status;
  (work.log[id] = work.log[id] || []).push({at: new Date().toLocaleString('vi-VN'), text: `${STATUS[prev]} → ${STATUS[status]}`});
  saveWork(); updateHeader();
  if (S.drawerData?.incident.id === id) $('#drawer-panel').innerHTML = drawerHtml(S.drawerData);
  if (isSoc()) { const y = window.scrollY; render(); window.scrollTo(0, y); }
}
function huntIncident(id) {
  const f = S.drawerData?.incident.id === id ? S.drawerData.filter : null;
  if (!f) return;
  S.filters = {...defaults, start: f.start, end: f.end, label: f.label, source: f.source, after: f.after, before: f.before};
  S.page = 1; drawerClose();
  if (S.view === 'attacks') refresh(); else location.hash = 'attacks';
  toast('Đã lọc đúng flow của incident trong Threat Hunting.');
}

/* ---------- events ---------- */
document.addEventListener('click', e => {
  const t = e.target;
  const sevLink = t.closest('[data-sev-link]');
  if (sevLink) { queue.sev = new Set([sevLink.dataset.sevLink]); queue.status = 'open'; if (S.view === 'incidents') render(); return; }
  if (t.closest('[data-drawer-close]') || t.classList.contains('drawer-scrim')) { drawerClose(); return; }
  const rep = t.closest('[data-replay]'); if (rep) { replayAction(rep.dataset.replay); return; }
  const inc = t.closest('[data-inc]'); if (inc && !t.closest('a.tech')) { openIncident(inc.dataset.inc); return; }
  const sev = t.closest('[data-queue-sev]');
  if (sev) { const k = sev.dataset.queueSev; queue.sev.has(k) ? queue.sev.delete(k) : queue.sev.add(k); if (!queue.sev.size) queue.sev = new Set([k]); render(); return; }
  const st = t.closest('[data-set-status]'); if (st) { setStatus(st.dataset.incId, st.dataset.setStatus); return; }
  const hunt = t.closest('[data-hunt]'); if (hunt) { huntIncident(hunt.dataset.hunt); return; }
  const js = t.closest('[data-inc-json]');
  if (js && S.drawerData) { download(new Blob([JSON.stringify({...S.drawerData.incident, status: statusOf(js.dataset.incJson), note: work.notes[js.dataset.incJson] || ''}, null, 2)], {type: 'application/json'}), js.dataset.incJson + '.json'); return; }
  if (t.closest('[data-inc-export]')) exportIncidents();
});
document.addEventListener('change', e => {
  if (e.target.id === 'queue-status') { queue.status = e.target.value; render(); }
  if (e.target.id === 'queue-sort') { queue.sort = e.target.value; render(); }
  if (e.target.dataset.check) { const [id, n] = e.target.dataset.check.split(':'); (work.checks[id] = work.checks[id] || [])[Number(n)] = e.target.checked; saveWork(); }
});
document.addEventListener('input', e => { if (e.target.dataset.note) { work.notes[e.target.dataset.note] = e.target.value; saveWork(); } });
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && S.drawer) drawerClose();
  if (['Enter', ' '].includes(e.key) && e.target.matches('.inc-row,.gantt-bar')) { e.preventDefault(); openIncident(e.target.dataset.inc); }
});
