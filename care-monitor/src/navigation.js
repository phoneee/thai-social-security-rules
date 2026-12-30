const init = JSON.parse($('init').textContent);
let idx = refs[init.i] ? canonical(init.i) : 1,
  fault = choices(idx).includes(init.f) ? init.f : 'ok',
  tab = init.t || 'daily',
  focus = 0,
  group = init.g || 0;
let lastFault = fault === 'ok' ? defaultFault(idx) : fault;
const options = (a, k) =>
  a
    .map(([val, txt]) => '<option value="' + val + '" ' + (val === k ? 'selected' : '') + '>' + txt + '</option>')
    .join('');
$('refStage').onchange = (e) => {
  idx = active.find((i) => refs[i][3] === e.target.value);
  auditPick.clear();
  lastFault = defaultFault(idx);
  fault = 'ok';
  pickIssue();
  render();
};
const path1 = [
    [0, '179 + 1 รอ'],
    [1, 'ยืนยันครบ 180'],
  ],
  path2 = [
    [4, 'อนุมัติ'],
    [5, 'ส่งคำสั่ง'],
    [6, 'โอนสำเร็จ'],
    [7, 'อีกทาง · ตีกลับ'],
  ];
function showProof(v) {
  const brief = (d) =>
    d ? d.ver + ' · ' + d.period + ' · ' + (d.amount == null ? 'ยังไม่มียอด' : baht(d.amount)) : 'โหลดไม่ได้';
  $('trace').innerHTML = names
    .map(
      (name, n) =>
        '<button data-node="' +
        n +
        '" class="' +
        (focus === n ? 'selected ' : '') +
        (v.issues[n].length ? 'issue' : '') +
        '" aria-pressed="' +
        (n === focus) +
        '">' +
        status(v, n) +
        '<b>' +
        (n === 4 && fault === 'callback' ? 'ผลธนาคาร / บัญชี' : name) +
        '</b><small>' +
        [brief(v.api), brief(v.app), brief(v.web), v.orders.length + ' คำสั่ง', v.bank.length + ' ธุรกรรมสำเร็จ'][
          n
        ] +
        '</small></button>'
    )
    .join('');
  let [team, proof, action] =
    focus === 4 && fault === 'callback'
      ? [
          'ทีมบัญชีและระบบรับผล',
          'เทียบเลขธุรกรรมเดียวกันกับเลขบันทึกบัญชีทั้งสองรายการ',
          'ยืนยันยอดเข้าครั้งเดียว หยุดลงบัญชีซ้ำและตรวจบัญชีทั้งชุด',
        ]
      : proofInfo[focus];
  $('proof').innerHTML =
    '<div><b>ประสานใคร</b>' +
    team +
    '</div><div><b>หลักฐานที่ขอ</b>' +
    proof +
    '</div><div><b>ติดตามจนจบอย่างไร</b>' +
    action +
    '</div>';
}
function pickIssue() {
  let point = run(idx, fault).focus;
  if (point === 1 || point === 2) mode = point === 2 ? 'web' : 'app';
  else if (mode === 'ref') mode = 'app';
}
function render() {
  let v = run(idx, fault);
  focus = v.focus;
  if (fault !== 'ok') lastFault = fault;
  else if (!choices(idx).includes(lastFault)) lastFault = defaultFault(idx);
  selectState();
  $('case').value = idx;
  $('fault').innerHTML = chooseFault(idx, fault);
  $('faultlabel').className = fault !== 'ok' ? 'fault' : '';
  $('normal').textContent = fault === 'ok' ? 'จำลองข้อผิดพลาด' : 'ดูผลที่ถูกต้อง';
  let path = idx <= 1 ? path1 : [4, 5, 6, 7].includes(idx) ? path2 : [];
  $('journey').hidden = !path.length;
  $('journey').innerHTML = path.length
    ? '<span class="sub" style="align-self:center">เลือกเหตุการณ์ของ ' +
      v.x.id +
      '</span>' +
      path
        .map(
          ([n, t]) => '<button data-stage="' + n + '" class="' + (idx === n ? 'on' : '') + '">' + t + '</button>'
        )
        .join('')
    : '';
  const hold = v.unresolved || v.rejected;
  let headline = v.fail
    ? 'ตรวจที่ ' + factorLanes[factorPoint(idx, fault)]
    : hold
      ? 'ข้อมูลสอดคล้อง แต่ต้องติดตามการโอน'
      : 'ข้อมูลสอดคล้องกับสถานะอ้างอิง';
  let detail = v.fail
    ? reasons[fault]
    : v.rejected
      ? 'แสดงผลธนาคารปฏิเสธตรงกันทั้งสองช่องทาง ต้องตรวจสาเหตุและติดตามการจ่ายใหม่'
      : v.unresolved
        ? 'ยังไม่มีใครควรเห็นคำว่า “โอนสำเร็จ” จนกว่าจะได้รับผลจากธนาคาร'
        : v.r.paid
          ? 'ผลแสดงทั้งสองช่องทาง คำสั่ง และยอดโอนสำเร็จตรงกันสำหรับกรณีนี้'
          : 'หน้าจอแสดงตามขั้นตอนปัจจุบัน ยังไม่มีรายการที่ควรนำไปตรวจยอดโอน';
  $('summary').innerHTML =
    '<div class="topstatus ' +
    (v.fail ? 'fail' : hold ? 'hold' : '') +
    '">' +
    pill(
      v.fail ? 'พบความคลาดเคลื่อน' : hold ? 'รอติดตาม' : 'ตรงตามตัวอย่าง',
      v.fail ? 'err' : hold ? 'pending' : 'ok'
    ) +
    '<div><b>' +
    headline +
    '</b><p>' +
    detail +
    '</p></div></div>';
  $('cards').innerHTML = referenceCard(v) + channel(v.app, v, 1) + channel(v.web, v, 2) + payment(v);
  $('printcase').textContent = refs[idx][0] + ' · ' + faultNames[fault];
  showProof(v);
  drawVisual(v);
  renderLab();
}
$('case').onchange = (e) => {
  idx = +e.target.value;
  auditPick.clear();
  lastFault = defaultFault(idx);
  fault = 'ok';
  pickIssue();
  render();
};
$('fault').onchange = (e) => {
  fault = e.target.value;
  pickIssue();
  render();
};
$('normal').onclick = () => {
  if (auditPick.size) {
    auditPick.clear();
    fault = 'ok';
    render();
    return;
  }
  fault = fault === 'ok' ? lastFault : 'ok';
  if (fault !== 'ok') pickIssue();
  render();
};
$('trace').onclick = (e) => {
  let el = e.target.closest('[data-node]');
  if (el) {
    focus = +el.dataset.node;
    showProof(run(idx, fault));
  }
};
$('journey').onclick = (e) => {
  if (e.target.dataset.stage) {
    idx = +e.target.dataset.stage;
    lastFault = defaultFault(idx);
    fault = 'ok';
    pickIssue();
    render();
  }
};
const scenarios = [
  ['จ่ายขาดและเกินหักกลบกัน', { order: 10, bankplus: 10, cache: 20, unknown: 5 }],
  ['แอปเก่าค้างยอด', { cache: 50 }],
  ['ระบบกลางส่งผิดทั้งสองจอ', { api: 30 }],
  ['ส่งคำสั่งซ้ำ', { duplicate: 12, twice: 3 }],
  ['หลังแก้และยืนยันครบ', {}],
  ['RE เปลี่ยน แต่แก้ข้อมูลไม่ครบ', { api: 25, order: 15, bankplus: 8, stale: 12, unknown: 10 }],
];
function population(g) {
  let kinds = Object.entries(scenarios[g][1]).flatMap(([k, n]) => Array(n).fill(k));
  let records = Array.from({ length: 200 }, (_, i) => {
    let key = kinds[(i * 37) % 200] || 'ok';
    let v = run(6, key);
    for (let o of [v.x, v.app, v.api, v.web]) if (o) o.id = 'M' + (1001 + i);
    return { ...v, key };
  });
  let under = records.filter((v) => v.delta < 0),
    over = records.filter((v) => v.delta > 0),
    open = records.filter((v) => v.delta === null),
    affected = records.filter((v) => v.fail),
    screens = records.filter((v) => v.issues[1].length || v.issues[2].length),
    short = sum(under.map((v) => -v.delta)),
    extra = sum(over.map((v) => v.delta));
  return { records, under, over, open, affected, screens, short, extra };
}
function cohort() {
  const data = population(group),
    { records, under, over, open, affected, screens, short, extra } = data;
  $('groups').innerHTML = scenarios
    .map(([t], i) => '<button data-g="' + i + '" class="' + (group === i ? 'on' : '') + '">' + t + '</button>')
    .join('');
  const metric = (a, b, c = '') => '<div class="' + c + '"><small>' + a + '</small><b>' + b + '</b></div>';
  let cards =
    metric('รายการต้องตรวจ (คนไม่ซ้ำ)', affected.length + ' / 200') +
    metric('หน้าจอต่างจากที่ควรเห็น', screens.length + ' คน') +
    metric('ยอดขาด · ' + under.length + ' คน', baht(short), short ? 'errtext' : '') +
    metric('ยอดเกิน · ' + over.length + ' คน', baht(extra), extra ? 'errtext' : '');
  cards +=
    metric('ผลต่างสุทธิ |ขาด − เกิน|', baht(Math.abs(short - extra))) +
    metric('คลาดเคลื่อนรวม ขาด + เกิน', baht(short + extra)) +
    metric('ผลโอนยังไม่ครบ', open.length + ' คน') +
    metric('งวดที่ตรวจ', 'ก.ย. 70');
  let msg =
    short && short === extra
      ? 'ส่วนต่างสุทธิเป็นศูนย์ แต่ผู้รับ ' +
        (under.length + over.length) +
        ' คนได้เงินผิด รวมความคลาดเคลื่อน ' +
        baht(short + extra) +
        ' บาท'
      : open.length
        ? 'ยังปิดการกระทบยอดไม่ได้'
        : affected.length
          ? 'ยังมีผู้ได้รับผลกระทบ แม้บางรายได้รับเงินถูกต้อง'
          : 'ตรวจครบทั้ง 200 คนตามข้อมูลจำลอง';
  let body =
    '<div class="runs">' +
    cards +
    '</div><h3>' +
    msg +
    '</h3><p class="sub">นับส่วนต่างเฉพาะ ' +
    (200 - open.length) +
    ' คนที่มีผลครบแล้ว · รอตรวจผลอีก ' +
    open.length +
    ' คน · ไม่นำยอดที่รอตรวจมานับเป็นศูนย์</p>';
  if (group === 5)
    body +=
      '<div class="target"><b>ตัวอย่างค้นย้อนกลับจาก RE มิ.ย. 69</b><p>ใช้ในคะแนน 140 คน ใช้ในช่วงเฉลี่ย 110 คน อยู่ทั้งสองกลุ่ม 50 คน รวมต้องตรวจ 200 คน ผลจำลองมีจุดผิด 70 คน ที่เหลือ 130 คนไม่พบความต่าง เป็นการจำลองผลปลายทางหลังแก้ RE โดยใช้ยอดที่รับรองใหม่เป็นฐาน</p></div>';
  body +=
    '<div class="popgrid" aria-label="ผลจำลอง 200 คน">' +
    records
      .map(
        (v, n) =>
          '<i title="คนที่ ' +
          (n + 1) +
          ' · ' +
          faultNames[v.key] +
          '" class="' +
          (v.delta === null ? 'wait' : v.delta < 0 ? 'minus' : v.delta > 0 ? 'plus' : v.fail ? 'display' : '') +
          '"></i>'
      )
      .join('') +
    '</div><p class="footnote">เขียวอ่อน = ตรงกัน　เหลือง = จอผิดแต่โอนถูก　แดง = ขาด　ม่วง = เกิน　เทา = รอผล</p>';
  body +=
    '<div class="tablebox"><table><thead><tr><th>เหตุจำลอง</th><th>จำนวนคน</th><th>จุดที่ควรเริ่มตรวจ</th><th>ดูตัวอย่าง</th></tr></thead><tbody>';
  for (const k of [...Object.keys(scenarios[group][1]), 'ok']) {
    const subset = records.filter((v) => v.key === k);
    body +=
      '<tr><td>' +
      faultNames[k] +
      '</td><td>' +
      subset.length +
      '</td><td>' +
      (k === 'ok' ? 'ผ่านจุดตรวจ' : names[subset[0].focus]) +
      '</td><td><button data-key="' +
      k +
      '">เปิดรายคน</button></td></tr>';
  }
  $('cohort').innerHTML =
    body +
    '</tbody></table></div><p class="footnote">สัดส่วนและการกระจายเป็นข้อมูลสังเคราะห์ ปุ่มหลังแก้แสดงเป้าหมายเมื่อได้หลักฐานครบ การติดตามจริงต้องค้นทั้งกลุ่มตามรุ่นแอป รุ่นผลสิทธิ และชุดคำสั่ง แล้วแยกจำนวนคนที่ซ้ำกันก่อนรายงาน</p>';
}
const tests = refs.flatMap((r, i) => choices(i).map((k) => [i, k]));
function matrix() {
  let rows = visibleTests().map(([i, k]) => {
    let v = run(i, k);
    return (
      '<tr><td>' +
      testID(i, k) +
      '<br>' +
      refs[i][0] +
      '</td><td>' +
      faultNames[k] +
      '</td><td>' +
      (v.fail ? factorLanes[factorPoint(i, k)] : v.unresolved || v.rejected ? 'ติดตามผลธนาคาร' : 'ตรงตามอ้างอิง') +
      '</td><td>' +
      v.cash +
      '</td><td>' +
      route(v, k) +
      '</td><td><button data-index="' +
      i +
      '" data-key="' +
      k +
      '">ลองกรณีนี้</button></td></tr>'
    );
  });
  $('tests').innerHTML =
    compareCatalog() +
    '<div class="modeHint">9 สถานะอ้างอิง · ' +
    active.length +
    ' ประวัติตัวอย่าง · ' +
    tests.length +
    ' กรณี รวมกรณีควบคุม ' +
    active.length +
    ' กรณี · กำลังแสดง ' +
    rows.length +
    ' แถว</div><div class="tablebox"><table><thead><tr><th>ผลสิทธิอ้างอิง</th><th>เงื่อนไข</th><th>เริ่มตรวจที่</th><th>ผลทางการเงิน</th><th>ทีมประสานเบื้องต้น</th><th>ทดลอง</th></tr></thead><tbody>' +
    rows.join('') +
    '</tbody></table></div>';
}
function show(t) {
  if (external && ['one', 'pop', 'matrix', 'simulate'].includes(t)) t = 'daily';
  setNav(t);

  tab = t;
  for (let btn of $('tabs').children) {
    btn.classList.toggle('on', btn.dataset.tab === tab);
    btn.setAttribute('aria-pressed', btn.dataset.tab === tab);
    $(btn.dataset.tab).hidden = btn.dataset.tab !== tab;
  }
  if (tab === 'one') render();
  else if (tab === 'pop') cohort();
  else if (tab === 'matrix') matrix();
  else renderMonitor(t);
}
$('tabs').onclick = (e) => {
  if (e.target.dataset.tab) show(e.target.dataset.tab);
};
$('groups').onclick = (e) => {
  if (e.target.dataset.g) {
    group = +e.target.dataset.g;
    cohort();
  }
};
$('tests').onclick = $('cohort').onclick = (e) => {
  if (e.target.id === 'aliases') {
    saveCSV('CARE-crosswalk.csv', migrateList());
    return;
  }
  let d = e.target.dataset;
  if (d.key) {
    idx = d.index === undefined ? 6 : +d.index;
    fault = d.key;
    auditPick.clear();
    pickIssue();
    show('one');
    window.scrollTo(0, 0);
  }
};
$('print').onclick = () => window.print();
function summary() {
  if (tab === 'pop') {
    let p = population(group);
    return [
      'CARE · ผลจำลอง 200 คน • ' + scenarios[group][0],
      'ต้องตรวจ ' + p.affected.length + ' คน รวมจอที่แสดงผิด ' + p.screens.length + ' คน',
      'จ่ายขาด ' + p.under.length + ' คน ' + baht(p.short) + ' บาท',
      'จ่ายเกิน ' + p.over.length + ' คน ' + baht(p.extra) + ' บาท',
      'สุทธิ ' + baht(Math.abs(p.short - p.extra)) + ' บาท · คลาดเคลื่อนรวม ' + baht(p.short + p.extra) + ' บาท',
      calcText(),
      'รอผลครบ ' + p.open.length + ' คน',
      'ข้อมูลสังเคราะห์ทั้งหมด ยังไม่ใช่ผลตรวจระบบจริง',
    ].join('\n');
  }
  if (tab === 'matrix')
    return (
      'CARE · เสนอให้ทีมทดสอบตรวจ ' +
      tests.length +
      ' กรณีจำลองจาก ' +
      active.length +
      ' ประวัติใน 9 สถานะ โดยเทียบผลสิทธิอ้างอิงกับ API, SSO Plus, e-Self Service, คำสั่งจ่ายและผลโอน พร้อมหลักฐานรายจุด ผลนี้ยังไม่ได้ทดสอบกับข้อมูลจริง'
    );
  let v = run(idx, fault),
    point = fault === 'callback' ? ['ทีมบัญชีและระบบรับผล', request.callback] : proofInfo[focus];
  return [
    'CARE • กรณีจำลอง ' + refs[idx][0],
    faultNames[fault],
    ...[...auditPick].map((n) => auditRef(n) + ' ' + auditList[n][0] + ' · ปัจจัยร่วมสมมติ'),
    $('summary').innerText || $('summary').textContent,
    'ผลทางการเงิน · ' + v.cash,
    'ขอประสาน ' + point[0],
    'หลักฐาน · ' + point[1],
    'ตัวอย่างเพื่อทดสอบ ไม่ใช่เหตุการณ์จริง',
  ].join('\n');
}
$('share').onclick = () => {
  $('text').value = summary();
  $('toast').textContent = '';
  $('dialog').showModal();
};
$('close').onclick = () => $('dialog').close();
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('text').value);
    $('toast').textContent = 'คัดลอกแล้ว';
  } catch {
    $('text').select();
    $('toast').textContent = 'เลือกข้อความแล้ว กดคัดลอกบนอุปกรณ์ของคุณ';
  }
};
$('save').onclick = () => {
  if (external || imported || !['one', 'pop', 'matrix'].includes(tab)) return;
  let doc = document.documentElement.cloneNode(true);
  doc.querySelector('#dialog').removeAttribute('open');
  doc.querySelector('#zoom img').removeAttribute('src');
  doc.querySelector('#init').textContent = JSON.stringify({
    i: idx,
    f: fault,
    t: tab,
    g: group,
    node: focus,
    mode,
    audit: [...auditPick],
    variables: getValues(),
    fil: $('filter').value,
  });
  for (const id of [
    'simulate',
    'joint',
    'daily',
    'review',
    'lineage',
    'refStage',
    'axisCue',
    'connect',
    'labflow',
    'originBar',
    'overview',
    'visual',
    'guard',
    'estimator',
    'filter',
    'requirements',
    'tests',
    'trace',
    'proof',
    'summary',
    'cards',
    'cohort',
    'case',
    'fault',
    'groups',
    'journey',
    'text',
    'toast',
  ])
    doc.querySelector('#' + id).replaceChildren();
  let a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['<!DOCTYPE html>' + doc.outerHTML], { type: 'text/html;charset=utf-8' }));
  a.download = 'CARE-' + (tab === 'one' ? refs[idx][6] + '-' + fault : tab) + '.html';
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  $('toast').textContent = 'ตรวจไฟล์สำเนาในรายการดาวน์โหลด';
};
