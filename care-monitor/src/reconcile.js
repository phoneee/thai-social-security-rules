const descField = (f, v) =>
  v == null
    ? 'ว่าง'
    : f === 'kind'
      ? typeMap[v] || v
      : f === 'state'
        ? label(v)
        : f.endsWith('Sat')
          ? sat(v) + ' บาท'
          : v;
const labelFields = Object.keys(fieldName);
function evaluate(r, asOf) {
  let flags = [],
    logs = [],
    values = {},
    money = null,
    known = 0,
    s = 0,
    mismatch = false;
  const p = r.proof,
    R = r.right;
  function flag(node, code, detail, wait = false) {
    flags.push({ node, code, detail, wait });
  }
  const record = (node, what, expect, actual, status, ref = '') =>
    logs.push({ node, what, expect, actual, status, ref });
  const same = (node, field, a, b, code, detail, ref = '') => {
    let state = a === undefined || b === undefined ? 'unknown' : a === b ? 'ok' : 'diff';
    record(node, field, a ?? 'ไม่ทราบ', b ?? 'ไม่ทราบ', state, ref);
    if (state !== 'ok')
      flag(
        node,
        code,
        state === 'unknown' ? 'ยังตรวจ ' + field + ' ไม่ได้' : detail || field + ' · ต้องเป็น ' + a + ' พบ ' + b,
        state === 'unknown'
      );
  };
  const usable = (node, val) => {
    if (!p[node] || val == null) {
      record(node, 'หลักฐาน', 'ข้อมูลและเลขอ้างอิง', !p[node] ? 'ไม่มีเลขหลักฐาน' : 'ไม่มีข้อมูล', 'unknown');
      flag(node, 'gap', 'ขาดข้อมูลหรือรหัสหลักฐาน ' + nodeNames[node], true);
      return false;
    }
    return true;
  };
  for (const q of [...r.checks].sort((x, y) => x.code.localeCompare(y.code) || x.month.localeCompare(y.month))) {
    let a = auditList[+q.code[1] - 1],
      ok = q.ref && q.observed && p.base;
    same(
      'base',
      q.code + ' · ' + q.month + ' · ' + a[1],
      q.expected ?? undefined,
      ok ? (q.actual ?? undefined) : undefined,
      q.code,
      a[0] + ' · ' + q.month + ' ควรเป็น ' + q.expected + ' พบ ' + q.actual,
      [q.ref, q.observed].filter(Boolean).join(' ↔ ')
    );
  }
  const valid = usable('right', R),
    rightReady = valid && r.expected != null;
  if (valid) {
    if (
      ['ordered', 'returned', 'paid'].includes(R.state) &&
      r.expected &&
      R.amountSat != null &&
      sum(r.expected) !== R.amountSat
    )
      flag('right', 'plan', 'แผนสุทธิไม่ตรงยอดอ้างอิงงวดเดียวกัน ต้องตรวจรายการปรับปรุงและรายการหักก่อน', true);
    if (['age', 'insured', 'less', 'review'].includes(R.state) && r.expected?.length)
      flag('right', 'prepay', 'ชุดอ้างอิงมีคำสั่งขณะยังรอเงื่อนไข ตรวจผลวินิจฉัยก่อน', true);
    if (['paid', 'ordered', 'returned'].includes(R.state) && !r.expected?.length)
      flag('right', 'noplan', 'มีสถานะการโอน แต่ไม่มีแผนจ่ายที่รับรอง', true);
    if (R.kind === 'approved' && R.amountSat === null)
      flag('right', 'empty', 'ผลรับรองสถานะอนุมัติขาดยอดอ้างอิง', true);
    record(
      'right',
      R.person + ' · ' + R.period,
      'ชุดอ้างอิง ' + R.version,
      (typeMap[R.kind] || R.kind) + ' · ' + descField('amountSat', R.amountSat) + ' · ' + R.months + ' เดือน',
      'ok'
    );
    if (R.state === 'paused' && r.expected?.length) flag('right', 'paused', 'สถานะงดจ่ายแต่มีแผนรอบนี้', true);
    if (!rightReady) flag('right', 'gap', 'ไม่มีชุดยอดที่ควรสั่งจ่าย', true);
  }
  for (const node of ['api', 'plus', 'web']) {
    let seen = r[node];
    if (!usable(node, seen) || !valid) continue;
    if (seen.error) {
      flag(node, 'error', 'มีหลักฐานข้อขัดข้อง ' + seen.error);
      record(node, 'การเข้าถึง', 'อ่านข้อมูลได้', seen.error, 'diff');
      continue;
    }
    const target = R.locked && node !== 'api' ? { kind: 'locked', person: R.person } : R;
    let before = logs.length;
    for (const f of labelFields) {
      if (!(f in target)) continue;
      let view = descField(f, target[f]),
        obs = descField(f, seen[f]);
      const mismatch = !(f in seen) || target[f] !== seen[f];
      if (mismatch)
        same(
          node,
          fieldName[f],
          view,
          !(f in seen) ? undefined : obs,
          f,
          fieldName[f] + ' · ควรเป็น ' + view + ' พบ ' + obs
        );
    }
    if (target.kind === 'locked' && Object.keys(seen).some((k) => !['kind', 'person'].includes(k)))
      flag(node, 'identity', 'ช่องทางที่ปิดสิทธิยังส่งค่ารายบุคคล');
    if (before === logs.length)
      record(
        node,
        'ผลเทียบกับชุดอ้างอิง',
        target.kind === 'locked' ? 'ต้องไม่ส่งข้อมูลส่วนบุคคล' : R.version + ' · ' + R.period,
        target.kind === 'locked'
          ? 'ปิดการเข้าถึง'
          : seen.version +
              ' · ' +
              seen.period +
              ' · ' +
              seen.months +
              ' เดือน · ' +
              descField('amountSat', seen.amountSat) +
              ' · ' +
              label(seen.state),
        'ok'
      );
  }
  const got = usable('orders', r.orders),
    bankOK = usable('bank', r.bank),
    posted = usable('ledger', r.ledger);
  const orders = got ? r.orders : [],
    events = bankOK ? r.bank : [];
  const expected = rightReady ? sum(r.expected) : null,
    command = got ? sum(orders.map((t) => t.amountSat)) : null;
  let manual = R?.state === 'returned',
    uncertain = false,
    dup = 0;
  if (got && rightReady) {
    same('orders', 'จำนวนคำสั่ง', r.expected.length, orders.length, 'orderCount');
    same('orders', 'ยอดคำสั่ง', sat(expected), sat(command), 'orderAmt');
    if (
      command === expected &&
      r.expected.length === orders.length &&
      [...r.expected].sort().join() !==
        orders
          .map((t) => t.amountSat)
          .sort()
          .join()
    )
      flag('orders', 'components', 'ยอดรวมตรงแต่แยกยอดปรับปรุงไม่ตรง');
    if (uniq(orders.map((o) => o.key)).length !== orders.length)
      flag('orders', 'duplicate', 'คำสั่งซ้ำด้วยกุญแจธุรกิจเดียวกัน');
    for (const o of orders)
      if (o.person !== R.person || o.period !== R.period) {
        mismatch = true;
        flag('orders', 'destination', 'ผู้รับหรืองวดผิดที่ ' + o.id);
        record('orders', 'ผู้รับ · งวด', R.person + ' · ' + R.period, o.person + ' · ' + o.period, 'diff', o.id);
      }
    if (r.expected.length && !orders.length) {
      uncertain = true;
      flag('orders', 'lost', 'ต้องตามรายการตกหล่นจากรายการถึงกำหนด', true);
    }
  }
  let seen = new Map(),
    settled = new Map(),
    failed = false;
  if (bankOK) {
    for (const t of events) {
      if (seen.has(t.tx)) {
        const a = seen.get(t.tx);
        if (['person', 'state', 'amountSat', 'order'].some((f) => a[f] !== t[f])) {
          uncertain = true;
          flag('bank', 'conflict', 'ธุรกรรม ' + t.tx + ' มีผลขัดกัน', true);
        } else dup++;
        continue;
      }
      seen.set(t.tx, t);
      const o = orders.find((o) => o.id === t.order);
      if (!o) {
        uncertain = true;
        flag('bank', 'orphan', 'ธุรกรรมไม่มีคำสั่งคู่กัน ' + t.tx, true);
      }
      if (!valid || t.person !== R.person || (o && o.person !== t.person)) {
        mismatch = true;
        flag('bank', 'destination', 'ยังยืนยันผู้รับไม่ได้ ' + t.tx, true);
      }
      if (t.state !== 'success') {
        failed = failed || t.state === 'returned';
        uncertain = true;
        flag('bank', t.state, t.state === 'pending' ? 'ธนาคารยังไม่ยืนยัน ' + t.tx : 'ธนาคารตีกลับ ' + t.tx, true);
        continue;
      }
      s += t.amountSat;
      known++;
      if (o) {
        settled.set(o.id, (settled.get(o.id) || 0) + 1);
        same(
          'bank',
          'ยอดโอนต่อคำสั่ง',
          sat(o.amountSat),
          sat(t.amountSat),
          'bankAmount',
          null,
          o.id + ' → ' + t.tx
        );
      }
    }
    for (const o of orders) {
      if (!settled.has(o.id) && !events.some((t) => t.order === o.id)) {
        uncertain = true;
        flag('bank', 'pending', 'ยังไม่มีผลสำหรับ ' + o.id, true);
      }
      if (settled.get(o.id) > 1) flag('bank', 'twice', 'หลายธุรกรรมสำเร็จต่อคำสั่ง ' + o.id);
    }
    if (dup) record('bank', 'การตอบกลับซ้ำ', 'นับหนึ่งต่อ tx', 'ตัดข้อความซ้ำ ' + dup + ' ครั้ง', 'ok');
    if (!orders.length && !events.length) record('bank', 'ธุรกรรม', 'ยังไม่ควรมีเมื่อไม่มีคำสั่ง', 'ไม่พบ', 'ok');
    if (
      rightReady &&
      !flags.some((f) => f.node === 'right' && f.wait) &&
      got &&
      !uncertain &&
      !mismatch &&
      known
    ) {
      money = s - expected;
      same('bank', 'รับสุทธิเทียบสิทธิ', sat(expected), sat(s), 'cash');
    }
    if (posted && !uncertain && !mismatch) {
      same('ledger', 'จำนวนที่ลงบัญชี', known, r.ledger.count, 'posting');
      same('ledger', 'ยอดลงบัญชี', sat(s), sat(r.ledger.amountSat), 'postingAmt');
    } else if (posted) record('ledger', 'ยอดลงบัญชี', 'รอตรวจผลต้นทาง', sat(r.ledger.amountSat), 'unknown');
    if (known && !uncertain && valid && R.state !== 'paid' && R.state !== 'paused')
      flag('right', 'status', 'การโอนสำเร็จขัดกับสถานะอ้างอิง');
  }
  if (manual && !failed) flag('bank', 'returned', 'ต้องติดตามรายการตีกลับ', true);
  if (valid && R.state === 'ordered' && !known && !flags.some((f) => f.node === 'bank'))
    flag('bank', 'pending', 'รอผลการโอน', true);
  let w = r.work,
    closed = !!(
      w?.verified &&
      w?.fixed &&
      w?.fixed !== w?.verified &&
      w?.closedAt &&
      p.work &&
      Date.parse(p.work.at) >= Date.parse(w.closedAt)
    );
  if (w?.closedAt && flags.length) flag('work', 'reopen', 'แจ้งปิดแล้วแต่ยังมีข้อยกเว้น เปิดทบทวน');
  else if (!flags.length && w && !closed)
    flag('work', 'verify', 'พบงานที่ยังไม่มีหลักฐานแก้ไข ทดสอบซ้ำ หรือยืนยันปิดครบ', true);
  if (w && w.fixed && (!p.work || !w.verified || !w.closedAt) && !flags.some((f) => f.node === 'work'))
    flag('work', 'verify', 'รอผลตรวจซ้ำหรือหลักฐานปิดงาน', true);
  if (w)
    record(
      'work',
      'ผลดำเนินงาน',
      w.ticket,
      [w.fixed, w.verified, w.closedAt].filter(Boolean).join(' · ') || 'ติดตามอยู่',
      closed && !flags.length ? 'ok' : 'unknown'
    );
  const gap = flags.filter((f) => f.wait),
    errors = flags.filter((f) => !f.wait);
  const expectedWait = (f) =>
    f.node === 'bank' &&
    f.wait &&
    ((R?.state === 'ordered' && f.code === 'pending') || (R?.state === 'returned' && f.code === 'returned')) &&
    events.some((t) => t.state === f.code);
  const follow = flags.length > 0 && flags.every(expectedWait);
  let primary =
    flags.find((f) => ['person', 'identity', 'destination'].includes(f.code)) ||
    flags.find((f) => f.code === 'duplicate' || f.code === 'lost') ||
    flags.find((f) => f.node === 'right' && f.wait) ||
    flags.find((f) => f.node === 'bank' && f.wait && !expectedWait(f)) ||
    errors[0] ||
    gap.find((f) => !expectedWait(f)) ||
    gap[0];
  let phase = !flags.length ? (closed ? 'closed' : 'pass') : gap.length ? 'wait' : 'fix';
  let lead = primary?.node || 'right';
  let cashPending =
    money === null &&
    (flags.some((f) => f.node === 'right' && f.wait) ||
      !rightReady ||
      !got ||
      !bankOK ||
      expected > 0 ||
      orders.length ||
      events.length);
  let tags = uniq(flags.map((f) => (/^A[1-7]$/.test(f.code) ? f.code : f.node)));
  if (!tags.length) tags = [phase];
  return {
    r,
    asOf,
    flags,
    errors,
    gap,
    primary,
    lead,
    phase,
    follow,
    tags,
    money,
    expected,
    command,
    known,
    paid: bankOK ? s : null,
    dup,
    cashPending,
    mismatch,
    logs,
    late: !!(flags.length && w?.dueAt && Date.parse(w.dueAt) < Date.parse(asOf)),
    hasScreen: errors.some((f) => ['plus', 'web'].includes(f.node)),
    owner: w?.owner || lead,
    trigger: errors.length > 0,
  };
}
function summarize(rows) {
  let people = (list) =>
    new Set(
      list
        .filter((z) => z.r.proof.right)
        .map((z) => z.r.right?.person)
        .filter(Boolean)
    ).size;
  let short = rows.filter((z) => z.money < 0),
    excess = rows.filter((z) => z.money > 0),
    netShort = sum(short.map((z) => -z.money)),
    netOver = sum(excess.map((z) => z.money)),
    warnings = rows.filter((z) => z.trigger);
  let open = rows.filter((z) => z.flags.length);
  return {
    total: rows.length,
    people: people(rows),
    affected: people(warnings),
    open: open.length,
    unowned: open.filter((z) => !z.r.work).length,
    due: open.filter((z) => z.late).length,
    waiting: rows.filter((z) => z.phase === 'wait').length,
    fixed: rows.filter((z) => z.phase === 'closed').length,
    ready: rows.filter((z) => z.phase === 'fix').length,
    passed: rows.filter((z) => z.phase === 'pass').length,
    seen: people(rows.filter((z) => z.hasScreen)),
    cash: people(short.concat(excess)),
    under: people(short),
    over: people(excess),
    netShort,
    netOver,
    gross: netShort + netOver,
    net: Math.abs(netShort - netOver),
    unknown: rows.filter((z) => z.cashPending).length,
    alerts: warnings.length,
    types: uniq(warnings.map(primaryFactor)).length,
  };
}
