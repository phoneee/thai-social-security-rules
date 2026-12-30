const limitBytes = 25 * 1024 * 1024;
const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
function dateGood(d) {
  return (
    typeof d === 'string' &&
    /^\d{4}-\d\d-\d\d$/.test(d) &&
    Number.isFinite(Date.parse(d)) &&
    new Date(d).toISOString().slice(0, 10) === d
  );
}
const tsGood = (t) =>
  typeof t === 'string' &&
  dateGood(t.slice(0, 10)) &&
  /T([01]\d|2[0-3]):[0-5]\d:[0-5]\d(\.\d{1,3})?\+07:00$/.test(t) &&
  Number.isFinite(Date.parse(t));
const periodGood = (t) => typeof t === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(t);
const token = (t) => typeof t === 'string' && /^[A-Za-z][A-Za-z0-9_.:-]{0,63}$/.test(t) && !/\d{13}/.test(t);
const uint = (x) => Number.isSafeInteger(x) && x >= 0 && x <= 100000000000;
function validatePack(pack) {
  let path = 'ไฟล์',
    total = 0,
    allDays = new Set();
  const check = (cond, n) => {
    if (!cond) throw new Error(path + ' · ตรวจ ' + n);
  };
  const obj = (o, fields, name) =>
    check(
      o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).every((k) => fields.includes(k)),
      name + ' หรือพบฟิลด์นอกข้อตกลง'
    );
  const isId = (s, name) => check(token(s), name + ' ต้องใช้รหัสแทน');
  const dataRow = (d, required, type) => {
    if (d === null) return;
    obj(d, [...labelFields, ...(required ? ['locked'] : ['error'])], type);
    if ('error' in d) {
      check(
        Object.keys(d).length === 1 && ['UNAVAILABLE', 'TIMEOUT', 'DENIED'].includes(d.error),
        type + ' error'
      );
      return;
    }
    for (let k of labelFields) {
      let v = d[k];
      if (!required && v === undefined) continue;
      if (k === 'kind') check(typeof v === 'string' && has(typeMap, v), type + ' kind');
      else if (k === 'state') check(typeof v === 'string' && has(states, v), type + ' state');
      else if (k === 'period' || k === 'since')
        check((k === 'since' && v === null) || periodGood(v), type + ' ' + k);
      else if (['amountSat', 'floorSat'].includes(k)) check(v === null || uint(v), type + ' ' + k);
      else if (['months', 'pending'].includes(k)) check(uint(v) && v < 2000, type + ' ' + k);
      else if (k !== 'source' || v !== null) isId(v, type + ' ' + k);
    }
    if ('locked' in d) check(typeof d.locked === 'boolean', 'locked');
  };
  obj(pack, ['schema', 'nature', 'days'], 'โครงสร้างหลัก');
  check(
    pack.schema === 'care-monitor/1' && ['demo', 'uat', 'operational'].includes(pack.nature),
    'schema และ nature'
  );
  check(Array.isArray(pack.days) && pack.days.length && pack.days.length <= 31, 'จำนวนวัน 1–31');
  pack.days.forEach((d, n) => {
    path = 'วันลำดับ ' + (n + 1);
    obj(d, ['date', 'asOf', 'batch', 'total', 'records'], 'วัน');
    check(
      dateGood(d.date) && tsGood(d.asOf) && d.asOf.slice(0, 10) === d.date && !allDays.has(d.date),
      'วันและเวลาตัดชุดซ้ำหรือผิดรูปแบบ'
    );
    allDays.add(d.date);
    isId(d.batch, 'batch');
    check(Array.isArray(d.records) && uint(d.total) && d.total >= d.records.length, 'total และ records');
    let ids = new Set(),
      people = new Set(),
      orders = new Set(),
      tx = new Map();
    total += d.records.length;
    check(total <= 10000, 'เกิน 10,000 รายการ ให้แบ่งชุดที่ต้นทาง');
    d.records.forEach((r, j) => {
      path = 'วันที่ ' + d.date + ' แถว ' + (j + 1);
      obj(
        r,
        [
          'id',
          'scenario',
          'right',
          'api',
          'plus',
          'web',
          'expected',
          'orders',
          'bank',
          'ledger',
          'checks',
          'proof',
          'work',
        ],
        'รายการ'
      );
      isId(r.id, 'id');
      check(!ids.has(r.id), 'id ซ้ำ');
      ids.add(r.id);
      check(
        typeof r.scenario === 'string' && /^C\d\d$/.test(r.scenario) && Number(r.scenario.slice(1)) <= refs.length,
        'scenario'
      );
      dataRow(r.right, true, 'right');
      if (r.right) {
        let pk = r.right.person + '|' + r.right.period;
        check(!people.has(pk), 'คนและงวดซ้ำ ต้องรวมรุ่นที่ต้นทาง');
        people.add(pk);
      }
      for (let k of ['api', 'plus', 'web']) dataRow(r[k], false, k);
      check(
        r.expected === null || (Array.isArray(r.expected) && r.expected.length <= 64 && r.expected.every(uint)),
        'expected'
      );
      for (let f of ['orders', 'bank']) check(r[f] === null || (Array.isArray(r[f]) && r[f].length <= 64), f);
      for (let o of r.orders || []) {
        obj(o, ['id', 'key', 'person', 'period', 'amountSat'], 'คำสั่ง');
        for (let k of ['id', 'key', 'person']) isId(o[k], k);
        check(uint(o.amountSat) && periodGood(o.period) && !orders.has(o.id), 'ยอด งวด หรือเลขคำสั่งซ้ำ');
        orders.add(o.id);
      }
      for (let b of r.bank || []) {
        obj(b, ['tx', 'order', 'person', 'state', 'amountSat'], 'ผลโอน');
        for (let k of ['tx', 'order', 'person']) isId(b[k], k);
        check(['success', 'returned', 'pending'].includes(b.state) && uint(b.amountSat), 'ยอดหรือสถานะธนาคาร');
        check(!tx.has(b.tx) || tx.get(b.tx) === r.id, 'เลขธุรกรรมข้ามรายการ ต้องแยกตรวจการจับคู่');
        tx.set(b.tx, r.id);
      }
      if (r.ledger !== null) {
        obj(r.ledger, ['count', 'amountSat'], 'บัญชี');
        check(uint(r.ledger.count) && uint(r.ledger.amountSat), 'บัญชี');
      }
      check(Array.isArray(r.checks) && r.checks.length <= 512, 'checks');
      const auditKeys = new Set();
      for (const q of r.checks) {
        obj(q, ['code', 'month', 'expected', 'actual', 'ref', 'observed'], 'รายงวด');
        check(
          typeof q.code === 'string' &&
            /^A[1-7]$/.test(q.code) &&
            periodGood(q.month) &&
            [q.expected, q.actual].every((a) => a === null || uint(a)) &&
            [q.ref, q.observed].every((a) => a === null || token(a)),
          'การเทียบ A1–A7'
        );
        const qk = q.code + '|' + q.month;
        check(!auditKeys.has(qk), 'ตรวจรหัสและเดือนเดิมซ้ำ กรุณารวมตามกติกาแต่ละรหัส');
        auditKeys.add(qk);
      }
      obj(r.proof, Object.keys(nodeNames), 'proof');
      for (let [k, v] of Object.entries(r.proof)) {
        obj(v, ['id', 'at', 'build'], k);
        isId(v.id, k + ' id');
        isId(v.build, k + ' build');
        check(
          tsGood(v.at) && Date.parse(v.at) <= Date.parse(d.asOf),
          'เวลา ' + k + ' หลังจุดตัดหรือรูปแบบเวลาไม่ถูกต้อง'
        );
      }
      if (r.work !== null) {
        let w = r.work;
        obj(w, ['ticket', 'owner', 'openedAt', 'dueAt', 'fixed', 'verified', 'closedAt'], 'ใบงาน');
        isId(w.ticket, 'ticket');
        check(
          typeof w.owner === 'string' &&
            has(assigned, w.owner) &&
            tsGood(w.openedAt) &&
            tsGood(w.dueAt) &&
            Date.parse(w.dueAt) >= Date.parse(w.openedAt) &&
            Date.parse(w.openedAt) <= Date.parse(d.asOf),
          'เจ้าภาพและเวลาใบงาน'
        );
        for (let k of ['fixed', 'verified']) if (k in w) isId(w[k], k);
        if ('closedAt' in w)
          check(
            tsGood(w.closedAt) &&
              Date.parse(w.closedAt) >= Date.parse(w.openedAt) &&
              Date.parse(w.closedAt) <= Date.parse(d.asOf),
            'เวลาปิดงาน'
          );
      }
    });
    let gross = d.records.reduce(
      (a, r) => a + sum(r.expected || []) + sum((r.bank || []).map((t) => t.amountSat)),
      0
    );
    check(Number.isSafeInteger(gross), 'ยอดรวมเกินขอบเขตเลขจำนวนเต็ม');
  });
  pack.days.sort((a, b) => a.date.localeCompare(b.date));
  return pack;
}
