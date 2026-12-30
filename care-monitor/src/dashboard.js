let filterOwner = 'all',
  external = false,
  imported = null,
  sample,
  dayNo = 2,
  scope = 'all',
  grouping = 'list',
  chosen = '',
  filterSc = 'all',
  filterPoint = 'all',
  auditFilter = 'all',
  cursor = 0,
  seq = 0,
  inFlight = null,
  apiDay = '',
  refreshJob = null,
  lastRead = '',
  stale = '',
  origin = '',
  cacheDay,
  rowsMemo;
const currentDay = () => (external ? imported : sample)?.days[dayNo];
function getRows() {
  let d = currentDay();
  if (cacheDay !== d) {
    cacheDay = d;
    rowsMemo = d ? d.records.map((r) => evaluate(r, d.asOf)) : [];
  }
  return rowsMemo;
}
function setNav(t) {
  for (let b of $('tabs').children)
    b.hidden = external && ['one', 'pop', 'matrix', 'simulate'].includes(b.dataset.tab);
  $('share').hidden = external || !!imported || !['one', 'pop', 'matrix'].includes(t);
  $('print').hidden = external;
  if (t !== 'simulate') $('simulate').replaceChildren();
  if (t !== 'lineage') {
    $('lineage').replaceChildren();
    lookupText = '';
    sourceFilter = 'all';
  }
  if (t !== 'review') $('review').replaceChildren();
  if (t !== 'daily') $('daily').replaceChildren();
  if (t !== 'connect') $('connect').replaceChildren();
  let label = external
    ? imported.nature === 'operational'
      ? 'ชุดปฏิบัติงาน · ตามที่ต้นทางระบุ'
      : imported.nature === 'uat'
        ? 'ชุดทดสอบ UAT'
        : 'ตัวอย่างที่นำเข้า'
    : 'ข้อมูลจำลอง';
  let note = external
    ? origin + ' · ' + lastRead
    : seedSession
      ? 'ชุดสุ่ม · Seed ' +
        seedSession.recipe.seed +
        ' · ' +
        seedSession.injected +
        ' จาก ' +
        seedSession.recipe.size +
        ' รายการ'
      : 'ชุดตัวอย่าง 3 วัน · ตั้ง Seed และสัดส่วนได้ในขั้นตอนและการสุ่ม';
  $('originBar').innerHTML =
    `<div class="origin ${external ? 'live' : ''}"><div><span class="eyebrow">CARE　/　${esc(sourceBook.edition)}　/　${label}</span><h1>${{ simulate: 'จำลองตามขั้นตอนบริการ', lineage: 'จากหลักฐานต้นทางถึงตัวเลขรายวัน', daily: 'ติดตามผลรายวัน', one: 'ผู้ประกันตนเห็นอะไร ได้รับเงินเท่าไร', pop: 'ผลกระทบเมื่อเกิดซ้ำทั้งกลุ่ม', matrix: 'กรอบทดสอบข้ามระบบ', review: 'ตรวจหน้าจอกับข้อกำหนด', connect: 'เชื่อมข้อมูลแบบอ่านอย่างเดียว' }[t]}</h1><p class="sub">${esc(note)}${stale && external ? ' · ' + esc(stale) : ''}</p></div>
 <div class="modeBtns"><button data-env="demo" class="${external ? '' : 'on'}">จำลอง</button><button data-env="import" class="${external ? 'on' : ''}">${imported ? 'ชุดนำเข้า' : 'ใช้ข้อมูลจริง'}</button></div></div>`;
  document.querySelector('main>details').hidden = external;
}
function resetFilters() {
  filterOwner = 'all';
  scope = 'all';
  grouping = 'list';
  chosen = '';
  filterSc = 'all';
  filterPoint = 'all';
  auditFilter = 'all';
  cursor = 0;
}
function switchData(on) {
  lookupText = '';
  sourceFilter = 'all';
  if (on && !imported) {
    show('connect');
    return;
  }
  stopAuto();
  external = on;
  dayNo = (on ? imported : sample).days.length - 1;
  resetFilters();
  show('daily');
}
$('originBar').onclick = (e) => {
  let env = e.target.dataset.env;
  if (env) switchData(env === 'import');
};
function renderMonitor(t) {
  if (t === 'simulate') simulationUI();
  if (t === 'lineage') tracePage();
  if (t === 'daily') daily();
  if (t === 'review') reviewUI();
  if (t === 'connect') connectUI();
}
const tabsPhase = {
  short: 'จ่ายขาด',
  excess: 'จ่ายเกิน',
  ...Object.fromEntries(auditList.map((a, i) => [auditRef(i), 'ส่งตรวจ ' + auditRef(i)])),
  new: 'เปิดวันนี้',
  resolved: 'ปิดวันนี้',
  carry: 'ค้างจากวันก่อน',
  open: 'งานค้าง',
  all: 'ทั้งหมด',
  fix: 'พร้อมส่งแก้',
  wait: 'รอหลักฐาน',
  closed: 'แก้แล้วตรวจซ้ำ',
  pass: 'ตรงตามจุดตรวจ',
  late: 'เกินนัด',
  cash: 'เงินขาด / เกิน',
  known: 'พบผลต่าง',
  users: 'จอคลาดเคลื่อน',
  pending: 'รอสรุปเงิน',
  audit: 'มีผลตรวจรายงวด',
  work: 'ไม่มีใบงาน',
};
function inScope(z, k) {
  let w = z.r.work,
    day = currentDay().date;
  return (
    (k === 'short' && z.money < 0) ||
    (k === 'excess' && z.money > 0) ||
    (/^A[1-7]$/.test(k) && z.r.checks.some((q) => q.code === k)) ||
    (k === 'new' && w?.openedAt?.startsWith(day)) ||
    (k === 'resolved' && z.phase === 'closed' && w?.closedAt?.startsWith(day)) ||
    (k === 'carry' && z.flags.length && w?.openedAt.slice(0, 10) < day) ||
    (k === 'open' && z.flags.length) ||
    k === 'all' ||
    k === z.phase ||
    (k === 'late' && z.late) ||
    (k === 'cash' && !!z.money) ||
    (k === 'known' && z.trigger) ||
    (k === 'users' && z.hasScreen) ||
    (k === 'pending' && z.cashPending) ||
    (k === 'audit' && z.r.checks.length) ||
    (k === 'work' && z.flags.length && !z.r.work)
  );
}
function frame() {
  return getRows().filter(
    (z) =>
      inScope(z, scope) &&
      (filterOwner === 'all' || (z.r.work?.owner || 'unowned') === filterOwner) &&
      (filterSc === 'all' || scenarioIndex(z) === filterSc) &&
      (filterPoint === 'all' || primaryKey(z) === filterPoint) &&
      (auditFilter === 'all' || z.flags.some((f) => f.node + '.' + f.code === auditFilter))
  );
}
function daySelect() {
  return `<select id="whichDay" aria-label="วันรายงาน">${options(
    (external ? imported : sample).days.map((d, i) => [i, datestr(d.date) + ' · ' + timefmt(d.asOf) + ' น.']),
    dayNo
  )}</select>`;
}
const stageTags = {
  pass: 'ตรง',
  follow: 'ตรง · ตามผล',
  closed: 'แก้แล้ว',
  ...Object.fromEntries(auditList.map((t, i) => [auditRef(i), auditRef(i)])),
  ...nodeNames,
};
function heat(rows) {
  return groupHeat(rows);
}
function queue(rows) {
  let x = frame();
  if (!x.length)
    return '<div class="empty">ไม่มีรายการตรงตัวกรอง <button data-d="clear">ล้างตัวกรอง</button></div>';
  let sel = x.find((t) => t.r.id === chosen) || x[0];
  chosen = sel.r.id;
  cursor = Math.floor(x.indexOf(sel) / 8) * 8;
  let left = x
    .slice(cursor, cursor + 8)
    .map(
      (z) =>
        `<button class="qitem ${z === sel ? 'isSel' : ''}" data-rec="${z.r.id}"><span class="between">${badge(z)} <small>${z.late ? 'เกินนัด • ' : ''}${z.r.id}</small></span><b>${scenarioTitle(z.r)}</b><span>${esc(z.primary?.detail || amtText(z))}</span></button>`
    )
    .join('');
  return `<div class="split"><div class="qleft"><div class="between"><b>${qty(x.length)} รายการ</b><span><button data-d="prev" ${cursor ? '' : 'disabled'}>‹</button> ${Math.floor(cursor / 8) + 1} / ${Math.ceil(x.length / 8)} <button data-d="next" ${cursor + 8 < x.length ? '' : 'disabled'}>›</button></span></div>${left}</div><article class="detail" id="selItem">${!external && labRows.has(sel.r) ? '<div class="miniLine" style="justify-content:flex-end;margin-bottom:9px"><button class="primary" data-d="branch">เทียบกับกรณีปกติในหน้าจำลอง ↗</button></div>' : ''}${workflow(sel)}</article></div>`;
}
function daily() {
  let rows = getRows(),
    d = currentDay(),
    a = summarize(rows),
    by = Object.keys(phaseText),
    total = a.total || 1;
  const counts = { fix: a.ready, wait: a.waiting, pass: a.passed, closed: a.fixed };
  let stat = (k, t, v, n, cl = '') =>
    `<button data-scope="${k}" class="kpi ${cl}"><span>${t} ↗</span><strong>${v}</strong><small>${n}</small></button>`;
  let types = uniq(rows.flatMap((z) => z.flags.map((f) => f.node + '.' + f.code))).sort();
  const head = `<div class="between wrap dayHead"><div><b>${esc(d.batch)}　</b><small>${qty(rows.length)} จาก ${qty(d.total)} รายการ · ${qty(a.people)} คนที่ระบุได้ · ${uniq(rows.map(scenarioIndex)).length} สถานะอ้างอิง · เวลาไทย</small></div><div class="miniLine">${daySelect()}<button data-d="trace">ที่มาของตัวเลข ↗</button>${external ? '<button data-d="open">ต้นทาง</button>' : '<button data-d="lab">ลองเหตุขัดข้อง ↗</button>'}</div></div>
 ${d.total > rows.length ? '<p class="notice">ข้อมูลมาไม่ครบ ยังขาด ' + qty(d.total - rows.length) + ' รายการ ผลด้านล่างจำกัดเฉพาะชุดที่ส่งมา</p>' : ''}
 ${external ? '<p class="notice">' + (stale ? '⚠ ' + esc(stale) + ' · แสดงชุดล่าสุดที่อ่านได้' : 'เวลาตัด ' + datestr(d.date) + ' ' + timefmt(d.asOf) + ' น. · ' + (refreshJob ? 'อ่านใหม่ทุก 60 วินาที' : 'ไม่ได้ติดตามอัตโนมัติ') + ' · จำนวนและสถานะขึ้นกับข้อมูลจากต้นทาง') + '</p>' : ''}
 <div class="deck">
 ${stat('known', 'แบบงานหลักที่พบผลต่าง', a.types + ' แบบ', a.alerts + ' รายการ · ' + a.affected + ' คน', 'dark')}
 ${stat('users', 'คนที่ผลจอต่างหรือขัดข้อง', qty(a.seen) + ' คน', 'เทียบผลจอที่ส่งเป็นหลักฐาน')}
 ${stat('cash', 'ผู้ได้รับเงินคลาดเคลื่อน', qty(a.cash) + ' คน', 'ขาด ' + a.under + ' คน · เกิน ' + a.over + ' คน')}
 ${stat('open', 'รายการรอติดตาม', qty(a.open) + ' รายการ', 'เกินนัด ' + a.due + ' · ยังไม่มีใบงาน ' + a.unowned, 'warn')}
 </div>
 <div class="panel moneyline"><div><small>ขาด · บาท</small><b class="neg">${sat(a.netShort)}</b></div><div><small>เกิน · บาท</small><b class="violet">${sat(a.netOver)}</b></div><div><small>ผลต่างสุทธิ |ขาด − เกิน|</small><b>${sat(a.net)}</b></div><div><small>คลาดเคลื่อนรวม</small><b>${sat(a.gross)}</b></div><button data-scope="pending">รอสรุปเงิน ${a.unknown} รายการ ↗</button></div>
 <div class="bar">${by.map((k) => `<i class="ph${k}" style="width:${(100 * counts[k]) / total}%"></i>`).join('')}</div>
 <div class="counts">${by.map((k) => `<button data-scope="${k}" class="${scope === k ? 'sel' : ''}"><i class="ph${k}"></i>${phaseText[k]} <b>${counts[k]}</b></button>`).join('')}</div>
 ${officeView(rows)}<details class="definitions"><summary>วิธีนับและขอบเขตการติดตาม</summary><p>หนึ่งรายการคือคน × งวดบำนาญหนึ่งงวด ณ เวลาตัดล่าสุดของวัน จำนวนแบบคือจุดหลักและประเภทงานหลักที่ต่างกันในกลุ่มที่มีผลต่างยืนยันแล้ว ปัจจัยร่วมใช้เป็นตัวกรองและเก็บทุกข้อไว้ในหลักฐาน นับเป็นภาพ ณ เวลาตัด รวมงานค้างที่ส่งมา คนเดียวอาจอยู่หลายกลุ่ม ขาดและเกินคิดแยกรายงวดก่อนรวมค่าสัมบูรณ์และนับคนไม่ซ้ำ</p><p>ข้อมูลจอต้องมาจากผลแสดงจริงที่มีรหัสหลักฐาน ไม่อนุมานจาก API ยอดเงินจริงเทียบยอดสุทธิที่รับรองกับธุรกรรมสำเร็จที่ทราบผลครบและยืนยันผู้รับ ตัดข้อความ tx ซ้ำ ผลหาย ตีกลับ ผิดคน หรือคำสั่งที่ไม่มีผลตอบแยกไว้รอสรุป ส่วนต่างบัญชีแยกจากเงินเข้าจริง</p><p>พร้อมส่งแก้หมายถึงมีหลักฐานผลต่างพอส่งตรวจ ยังไม่ยืนยันสาเหตุ งานรอมีขั้นที่ขาดหลักฐานแม้พบผลต่างแล้ว งานปิดต้องไม่มีข้อยกเว้นค้างและมีหลักฐานแก้ ทดสอบซ้ำ และวันที่ปิด งานเกินนัดใช้ dueAt ตามใบงาน ขอบเขต A1–A7 ครอบคลุมเฉพาะ ${rows.filter((z) => z.r.checks.length).length} รายการที่ส่งตัวชี้วัดรายงวด</p></details>`;
  let cases = Object.keys(stateAxis).filter((k) => rows.some((z) => scenarioIndex(z) === k)),
    typesMenu = types.map((s) => {
      let [n, c] = s.split('.');
      return [s, nodeNames[n] + ' · ' + (fieldName[c] || c)];
    });
  $('daily').innerHTML =
    (external ? '' : seedBanner()) +
    head +
    `<section class="panel box board"><div class="between wrap"><h2>${grouping === 'list' ? 'รายการและเส้นทางแก้ไข' : 'สถานการณ์ × จุดตรวจ'}</h2><div class="segment"><button data-d="list" class="${grouping === 'list' ? 'on' : ''}">รายกรณี</button><button data-d="grid" class="${grouping === 'grid' ? 'on' : ''}">ตารางปัจจัย</button></div></div>
 <div class="filters"><select aria-label="สถานการณ์" id="fsc">${options([['all', 'ทุกสถานการณ์'], ...cases.map((c) => [c, stateAxis[c]])], filterSc)}</select>
 <select aria-label="สถานะ" id="fstate">${options(Object.entries(tabsPhase), scope)}</select><select id="fpoint" aria-label="จุดตรวจ">${options([['all', 'ทุกจุดหลัก'], ...Object.entries(stageTags).filter(([k]) => k !== 'base')], filterPoint)}</select>
 <select id="fcode" aria-label="ชนิดผลต่าง">${options([['all', 'ทุกรหัสร่วม'], ...typesMenu], auditFilter)}</select><select id="fowner" aria-label="เจ้าภาพ">${options([['all', 'ทุกเจ้าภาพ'], ['unowned', 'ไม่มีใบงาน'], ...Object.entries(assigned)], filterOwner)}</select><button data-d="clear">ล้างตัวกรอง</button></div><small>กรองเฉพาะรายการด้านล่าง ตัวเลขด้านบนสรุปทั้งวัน</small>
 ${grouping === 'grid' ? heat(frame()) : queue(rows)}</section>`;
}
$('daily').onchange = (e) => {
  let k = e.target.id,
    v = e.target.value;
  if (k === 'whichDay') {
    dayNo = +v;
    resetFilters();
  } else {
    if (k === 'fowner') filterOwner = v;
    if (k === 'fsc') filterSc = v;
    if (k === 'fstate') scope = v;
    if (k === 'fpoint') filterPoint = v;
    if (k === 'fcode') auditFilter = v;
    chosen = '';
  }
  daily();
};
$('daily').onclick = (e) => {
  let b = e.target.closest('button');
  if (!b) return;
  let t = b.dataset;
  if (t.scope) {
    resetFilters();
    scope = t.scope;
    if (t.team) filterOwner = t.team;
  } else if (t.cell) {
    grouping = 'list';
    filterSc = t.cell;
    filterPoint = t.col;
    chosen = '';
  } else if (t.rec) chosen = t.rec;
  else if (t.d === 'branch' && !external) {
    const selected = frame().find((z) => z.r.id === chosen),
      spec = selected && labRows.get(selected.r);
    if (!spec) return;
    idx = spec.i;
    fault = spec.k;
    lastFault = fault === 'ok' ? defaultFault(idx) : fault;
    mode = 'app';
    pickIssue();
    auditPick.clear();
    labState = String(idx);
    for (let a of selected.r.checks)
      if (a.actual !== null && a.actual !== a.expected) auditPick.add(+a.code[1] - 1);
    show('one');
    window.scrollTo(0, 0);
    return;
  } else if (t.d === 'trace') {
    show('lineage');
    return;
  } else if (t.d === 'lab') {
    show('one');
    return;
  } else if (t.d === 'open') {
    show('connect');
    return;
  } else if (t.d === 'clear') resetFilters();
  else if (t.d === 'grid' || t.d === 'list') grouping = t.d;
  else if (['next', 'prev'].includes(t.d)) chosen = frame()[cursor + (t.d === 'next' ? 8 : -8)]?.r.id || '';
  else return;
  daily();
  let anchor = t.rec || t.cell ? $('selItem') : t.scope ? document.querySelector('.board') : null;
  if (anchor) anchor.scrollIntoView?.({ block: 'start' });
};

function historyView(z) {
  let d = currentDay(),
    p = external ? imported : sample;
  if (!d || p.days.length < 2) return '';
  let timeline = p.days
    .filter((day) => day.date <= d.date)
    .map((day) => {
      let match = day.records.find(
        (r) => r.id === z.r.id && r.right?.person === z.r.right?.person && r.right?.period === z.r.right?.period
      );
      if (!match) return '';
      let h = evaluate(match, day.asOf);
      return `<div><small>${datestr(day.date)}</small>${badge(h)}<p>${esc(h.primary?.detail || h.r.work?.verified || amtText(h))}</p></div>`;
    })
    .filter(Boolean);
  if (timeline.length < 2) return '';
  return `<details class="trail" ${z.phase === 'closed' ? 'open' : ''}><summary>ประวัติรายการเดียวกัน · ${timeline.length} วัน</summary><div>${timeline.join('')}</div></details>`;
}
function officeView(rows) {
  let key = (z) => z.r.work?.owner || 'unowned',
    open = rows.filter((z) => z.flags.length);
  let cards = [
    ['new', 'เปิดวันนี้'],
    ['carry', 'ค้างจากก่อนหน้า'],
    ['late', 'เกินนัด'],
    ['resolved', 'ปิดวันนี้'],
    ['work', 'ไม่มีใบงาน'],
  ];
  let teams = uniq(open.map(key));
  const nd = (a) => uniq(a.map((z) => z.r.work?.ticket).filter(Boolean)).length;
  return `<details class="definitions office"><summary>สำนักงาน · ใบงานเปิดค้าง ${nd(open)} ใบ　เปิดวันนี้ ${nd(rows.filter((z) => inScope(z, 'new')))}　ปิดวันนี้ ${nd(rows.filter((z) => inScope(z, 'resolved')))}　ดูตามทีม ↗</summary>
 <div class="miniLine">${cards.map(([k, t]) => `<button data-scope="${k}">${t} · ${rows.filter((z) => inScope(z, k)).length} รายการ</button>`).join('')}</div>
 <div class="tablebox"><table><thead><tr><th>เจ้าภาพในใบงาน</th><th>ค้าง (ใบ)</th><th>พร้อมแก้ (รายการ)</th><th>รอ (รายการ)</th><th>เกินนัด (รายการ)</th><th>ดูรายการ</th></tr></thead><tbody>${teams
   .map((k) => {
     let team = open.filter((z) => key(z) === k),
       s = summarize(team);
     return `<tr><td>${assigned[k] || 'ยังไม่เปิดงาน'}</td><td>${nd(team)}</td><td>${s.ready}</td><td>${s.waiting}</td><td>${s.due}</td><td><button data-scope="open" data-team="${k}">ตรวจ ${team.length} รายการ</button></td></tr>`;
   })
   .join(
     ''
   )}</tbody></table></div><p>นับเลขใบงานไม่ซ้ำ แยกจากจำนวนคนและงวดที่เกี่ยวข้อง ใบงานหนึ่งอาจกระทบหลายคน คำว่าเปิดวันนี้และปิดวันนี้พิจารณาจากเวลาตามใบงานที่มากับชุดประจำวัน</p></details>`;
}
