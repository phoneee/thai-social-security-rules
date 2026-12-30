const labRows = new WeakMap();
const fmtT = (n) => n.toLocaleString('en-US'),
  fmtS = (n) => fmtT(n / 100n) + '.' + (n % 100n).toString().padStart(2, '0');
const exampleDate = '2027-09-03',
  cutTime = (d) => d + 'T17:00:00+07:00';
const auditList = [
  ['งวดท้ายหาย', 'จำนวนครั้งที่นับงวดสุดท้ายที่รับรอง', 1, 0, [66, 67, 68], 'เทียบวันรับแบบกับเวลาตัดงวด'],
  ['ค่าจ้างศูนย์', 'จำนวนครั้งที่รวมงวดศูนย์ซึ่งรับรองให้ตัด', 0, 1, [66], 'ทวนศูนย์จริง แยกจากข้อมูลยังไม่มา'],
  ['ม.39 ซ้ำ', 'จำนวนฐาน ม.39 ที่นับในงวดเดียว', 1, 2, [66, 67], 'จับคู่ใบรับกับธุรกรรม ตรวจการจัดสรรและยอดคืน'],
  [
    'งวดค้างชำระ',
    'จำนวนครั้งที่นับงวดซึ่งรับรองให้นับแม้ค้างชำระ',
    1,
    0,
    [67],
    'ตรวจแบบรายคนและหนี้จริงกับงานเร่งรัดหนี้',
  ],
  [
    'แบบนายจ้างซ้ำ',
    'จำนวนที่นำรายการเดียวกันของนายจ้างเดิมไปใช้',
    1,
    2,
    [67, 68],
    'แยกแบบแทนที่จากหลายสถานประกอบการ',
  ],
  [
    'ขัดวันแจ้งออก',
    'จำนวนงวดหลังสิ้นสภาพที่ผู้รับรองให้ตัด แต่ยังถูกนับ',
    0,
    1,
    [67],
    'ตรวจวันออกกับช่วงจ้างทุกช่วงและหลักฐานทำงาน',
  ],
  [
    'ฐานไม่ครบ',
    'ฐานที่รับรองเทียบฐานคำนวณรายเดือน (สตางค์)',
    1500000,
    1300000,
    [68],
    'เทียบแหล่งค่าจ้างกับรายการที่ถูกเลือกแยกนายจ้าง',
  ],
];
const sourceDocs = {
  66: [
    '2566 · พิมพ์ 34 / PDF 39',
    'https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/dbbc6f074c3c44ffad6f615d6c21b6f4.pdf#page=39',
  ],
  67: [
    '2567 · พิมพ์ 30 / PDF 33',
    'https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/7058b95cd2e1c1edbbe635bb81f79b86.pdf#page=33',
  ],
  68: ['2568 · พิมพ์ 33 / PDF 36', 'https://www.sso.go.th/wpr/Upload/sso/2026-03-111731.pdf#page=36'],
};
const sourceLinks = (ns) =>
  ns
    .map(
      (n) => `<a target="_blank" rel="noopener noreferrer" href="${sourceDocs[n][1]}">${sourceDocs[n][0]} ↗</a>`
    )
    .join('　');
const nodeNames = {
  base: 'ฐานรายงวด',
  right: 'ผลรับรอง',
  api: 'API กลาง',
  plus: 'SSO Plus',
  web: 'e-Self',
  orders: 'คำสั่งจ่าย',
  bank: 'ธนาคาร',
  ledger: 'บัญชี',
  work: 'งานแก้ไข',
};
const assigned = {
  base: 'เงินสมทบและทะเบียน',
  right: 'สิทธิประโยชน์',
  api: 'Core / CARE',
  plus: 'ทีม SSO Plus',
  web: 'ทีม e-Self Service',
  orders: 'การเงินจ่าย',
  bank: 'การเงินและธนาคาร',
  ledger: 'บัญชี',
  work: 'ผู้จัดการเหตุ',
};
const fieldName = {
  person: 'เจ้าของข้อมูล',
  period: 'งวด',
  version: 'รุ่นผล',
  source: 'รหัสต้นทาง',
  months: 'เดือนยืนยัน',
  pending: 'งวดรอ',
  state: 'สถานะ',
  kind: 'ชนิดยอด',
  amountSat: 'ยอด (สต.)',
  floorSat: 'ขั้นต่ำมีเงื่อนไข (สต.)',
  since: 'งวดครบ 180',
  rule: 'รุ่นกฎ',
  reason: 'เหตุผลที่แสดง',
};
const controls = { pass: 'ตรงตามจุดตรวจ', fix: 'พร้อมส่งแก้', wait: 'รอหลักฐาน', closed: 'แก้แล้วตรวจซ้ำ' };
const phaseText = controls;
const typeMap = {
  estimate: 'ประมาณการบำนาญ',
  approved: 'บำนาญที่อนุมัติ',
  savings: 'เงินออมสะสม',
  minimumNow: 'เริ่มรับขั้นต่ำได้ทันที',
  accrued: 'สิทธิชราภาพสะสม',
  review: 'รอผลวินิจฉัย',
  paused: 'งวดที่งดจ่าย',
  locked: 'ปิดการเข้าถึง',
};
const copyOf = (o) => JSON.parse(JSON.stringify(o));
const qty = (n) => n.toLocaleString('en-US');
const sat = (n) => (n == null ? '—' : fmtS(BigInt(Math.abs(n))));
const datestr = (s) =>
  new Date(s).toLocaleDateString('th-TH', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Bangkok',
  });
const timefmt = (s) =>
  new Date(s).toLocaleTimeString('th-TH', { hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Bangkok' });
const esc = (s) =>
  String(s ?? '—').replace(
    /[&<>"']/g,
    (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[m]
  );
const uniq = (a) => [...new Set(a)],
  byNode = (z, k) => z.flags.filter((x) => x.node === k),
  strn = (n, l = 2) => String(n).padStart(l, '0');
const auditRef = (n) => 'A' + (n + 1),
  cn = (i) => 'C' + strn(i + 1);
const cnIdx = (sc) => Number(sc.slice(1)) - 1;
const scenarioTitle = (r) => refs[canonical(cnIdx(r.scenario))]?.[0] || 'นอกกลุ่มตัวอย่าง';
const toS = (n) => (n == null ? null : Math.round(n * 100));
const toPeriod = (s) =>
  s === 'ก.ย. 71'
    ? '2028-09'
    : s === 'ส.ค. 71'
      ? '2028-08'
      : s === 'ก.ย. 70'
        ? '2027-09'
        : s === 'ส.ค. 70'
          ? '2027-08'
          : '2027-07';
const codeMap = (d) => Object.keys(typeMap).find((k) => typeMap[k] === d.type) || 'accrued';
function makeCase(i, k, n, date) {
  const v = run(i, k),
    good = run(i, 'ok'),
    p = 'P-' + strn(n, 4),
    ticket = 'T-' + strn(n, 4),
    at = cutTime(date),
    period = toPeriod(v.x.period);
  function payload(d, screen = false) {
    if (!d) return null;
    let kind = codeMap(d),
      locked = screen && i === 24,
      person = d.id === v.x.id ? p : 'P-X99';
    if (locked) return { kind: 'locked', person };
    return {
      person,
      period: toPeriod(d.period),
      version: d.ver,
      source: d.source.replace('RE รอประกาศ', 'RE-PENDING').replace('RE = 0', 'RE-ZERO') || null,
      months: d.months,
      pending: d.pending,
      state: d.state,
      kind,
      amountSat: toS(d.amount),
      floorSat: kind === 'estimate' ? 72000 : null,
      since: [1, 2, 9, 14].includes(i) && d.months === 180 ? period : null,
      rule: i === 3 || i === 20 ? 'PRE' : i === 25 ? (d.source === 'Y1' ? 'CARE-Y1' : 'CARE-Y2') : 'CARE-Y1',
      reason: d.state.toUpperCase(),
    };
  }
  let target = k === 'dest' ? 'P-X99' : p,
    orders = v.orders.map((a, j) => ({
      id: 'O-' + n + '-' + j,
      key: 'K-' + n + '-' + (['twice', 'duplicate'].includes(k) ? 0 : j),
      person: target,
      period,
      amountSat: toS(a),
    }));
  let bank = v.bank.map((a, j) => ({
    tx: 'B-' + n + '-' + j,
    order: orders[j].id,
    person: target,
    amountSat: toS(a),
    state: 'success',
  }));
  if (v.rejected)
    bank.push({
      tx: 'B-' + n + '-0',
      order: orders[0].id,
      person: p,
      amountSat: orders[0].amountSat,
      state: 'returned',
    });
  if (k === 'callback') bank.push({ ...bank[0] });
  const proof = {};
  for (let node of Object.keys(nodeNames))
    proof[node] = {
      id: 'E-' + n + '-' + node,
      at,
      build: node === 'plus' ? (k === 'savings' ? 'app-1' : 'app-2') : node === 'web' ? 'web-2' : 'r-2',
    };
  let right = payload(v.x);
  if (i === 24) right.locked = true;
  let r = {
    id: ticket,
    scenario: cn(i),
    right,
    api: payload(v.api),
    plus: payload(v.app, true),
    web: payload(v.web, true),
    expected: good.orders.map(toS),
    orders,
    bank,
    ledger: {
      count: bank.filter((t) => t.state === 'success').length,
      amountSat: sum(bank.filter((t) => t.state === 'success').map((t) => t.amountSat)),
    },
    proof,
    checks: [],
    work: null,
  };
  if (k === 'off') r.web = { error: 'UNAVAILABLE' };
  if (k === 'unknown') delete proof.bank;
  if (r.bank.length === 0 && i === 5)
    r.bank = [
      { tx: 'B-' + n + '-0', order: orders[0].id, person: p, amountSat: orders[0].amountSat, state: 'pending' },
    ];
  return r;
}
function addAudit(r, n, bad, missing = false) {
  const a = auditList[n];
  r.checks.push({
    code: auditRef(n),
    month:
      r.scenario === 'C12' ? (n === 5 ? '2018-01' : '2017-0' + (n + 1)) : n === 0 ? '2027-08' : '2026-0' + (n + 1),
    expected: a[2],
    actual: missing ? null : bad ? a[3] : a[2],
    ref: 'IN-' + r.id + '-' + n,
    observed: missing ? null : 'OUT-' + r.id + '-' + n,
  });
}
function examplePack() {
  const seeds = [
    [6, 'order'],
    [6, 'stale'],
    [6, 'duplicate'],
    [6, 'unknown'],
    [6, 'twice'],
    [6, 'dest'],
    [15, 're'],
    [6, 'bankplus'],
    [12, 'fullagain'],
    [20, 'freeze'],
    [1, 'savings'],
    [0, 'pending'],
    [6, 'identity'],
    [6, 'callback'],
    [6, 'cache'],
    [9, 'dupmonth'],
    [7, 'retry'],
    [23, 'missingRE'],
    [6, 'round'],
    [16, 'wage'],
    [6, 'lost'],
    [19, 'receipt'],
    [6, 'off'],
    [2, 'eligible'],
    [6, 'version'],
    [3, 'cutoff'],
  ];
  return {
    schema: 'care-monitor/1',
    nature: 'demo',
    days: [0, 1, 2].map((day) => {
      let date = '2027-09-0' + (day + 1),
        asOf = cutTime(date),
        recs = [];
      const add = (i, k, tag, done = false) => {
        let n = recs.length + 1,
          r = makeCase(i, done ? 'ok' : k, n, date);
        if (tag != null) addAudit(r, tag, !done);
        if (!done) labRows.set(r, { i, k });
        if (k !== 'ok' || tag != null || [5, 7].includes(i)) {
          let node =
            tag != null
              ? 'base'
              : ['lost', 'dest', 'order', 'twice', 'duplicate', 'fullagain', 'round', 'lower'].includes(k)
                ? 'orders'
                : ['unknown', 'bankplus'].includes(k)
                  ? 'bank'
                  : k === 'callback'
                    ? 'ledger'
                    : ['pending', 'identity', 'stale', 'savings', 'cache'].includes(k)
                      ? 'plus'
                      : ['off', 'receipt', 'eligible', 'retry', 'wage', 'version', 'missingRE'].includes(k)
                        ? 'web'
                        : k === 'ok'
                          ? 'bank'
                          : 'api';
          r.work = {
            owner: node,
            ticket: 'INC-' + n,
            openedAt: (n >= 65 ? date : '2027-09-01') + 'T09:00:00+07:00',
            dueAt: n % 3 === 0 && n < 65 ? '2027-09-01T16:00:00+07:00' : '2027-09-05T16:00:00+07:00',
          };
          if (done)
            Object.assign(r.work, {
              fixed: 'FIX-' + n,
              verified: 'TEST-' + n,
              closedAt: (['pending', 'savings'].includes(k) ? '2027-09-02' : date) + 'T15:30:00+07:00',
            });
        }
        recs.push(r);
        return r;
      };
      for (let [i, k] of seeds)
        add(
          i,
          k,
          null,
          day === 1
            ? ['pending', 'savings'].includes(k)
            : day === 2 &&
                ['pending', 'savings', 'version', 'wage', 'eligible', 'retry', 'off'].includes(k) &&
                k !== 'retry'
        );
      for (let n = 0; n < 7; n++) add([1, 6, 10, 1, 10, 11, 10][n], 'ok', n, n === 1 && day === 2);
      for (let i = 0; i < refs.length; i++) if (i !== 25) add(canonical(i), 'ok');
      let gap = add(6, 'ok');
      labRows.delete(gap);
      delete gap.proof.plus;
      gap.plus = null;
      let combined = add(6, 'bank');
      addAudit(combined, 6, true);
      combined.work.owner = 'base';
      let b = add(6, 'ok');
      labRows.delete(b);
      addAudit(b, 0, false, true);
      let e = add(6, 'ok');
      labRows.delete(e);
      e.work = {
        owner: 'web',
        ticket: 'INC-RETEST',
        openedAt: '2027-09-01T09:00:00+07:00',
        dueAt: '2027-09-01T16:00:00+07:00',
        fixed: 'FIX-R',
      };
      let t = add(6, 'ok');
      labRows.delete(t);
      t.right.period = t.api.period = t.plus.period = t.web.period = t.orders[0].period = '2027-08';
      t.right.person =
        t.api.person =
        t.plus.person =
        t.web.person =
        t.orders[0].person =
        t.bank[0].person =
          'P-0001';
      for (let n = 0; n < day * 3; n++) {
        let nr = add(6, n === 2 ? 'bankplus' : n === 5 ? 'stale' : 'ok');
        if (n === 2) nr.work.openedAt = '2027-09-02T10:30:00+07:00';
      }
      return { date, asOf, batch: 'SIM-' + (day + 1), total: recs.length, records: recs };
    }),
  };
}
