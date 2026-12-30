const faultNames = {
  ok: 'ตามเงื่อนไขอ้างอิง',
  pending: 'แอปนับงวดรอยืนยันเป็นงวดจริง',
  savings: 'แอปเก่ายังโชว์เงินออมเป็นยอดหลัก',
  eligible: 'เว็บบอกว่ารับเงินได้แล้ว',
  cutoff: 'ใช้วันยื่นแทนงวดสิทธิ',
  early: 'แอปบอกว่าโอนแล้วก่อนยืนยัน',
  cache: 'แอปแสดงยอดและรุ่นผลเก่า',
  protect: 'ส่งยอดใหม่ที่ต่ำกว่ายอดรับรอง',
  dupmonth: 'ข้อมูลกลางนับเดือนซ้ำ',
  employer: 'ข้อมูลกลางตกหล่นหนึ่งนายจ้าง',
  off: 'เว็บตอบว่าไม่พร้อมให้บริการ',
  fullagain: 'จ่ายยอดเต็มซ้ำแทนจ่ายส่วนต่าง',
  resume: 'คำสั่งจ่ายยังทำงานระหว่างงดจ่าย',
  zero: 'เว็บแสดง 0 แทนยังไม่มีประมาณการ',
  api: 'ข้อมูลกลางส่งยอดต่ำไป 200 บาท',
  wronglabel: 'แอปแสดงยอดประมาณการเป็นยอดอนุมัติ',
  web: 'เว็บแสดงยอดสูงไป 200 บาท',
  order: 'คำสั่งจ่ายขาด 200 บาท',
  duplicate: 'ส่งคำสั่งซ้ำ ผลที่สองยังไม่มา',
  twice: 'รับเงินซ้ำสองธุรกรรม',
  unknown: 'ขาดหลักฐานผลธนาคารหลังสั่งจ่าย',
  bank: 'ผลโอนต่ำกว่าคำสั่ง 200 บาท',
  bankplus: 'ผลโอนสูงกว่าคำสั่ง 200 บาท',
  stale: 'ธนาคารยืนยันแล้ว แอปยังรอโอน',
  version: 'ยอดตรงแต่เว็บใช้ข้อมูลคนละรุ่น',
  wrongperiod: 'แอปแสดงยอดงวดก่อน',
  retry: 'ธนาคารปฏิเสธแต่เว็บแจ้งสำเร็จ',
};
Object.assign(faultNames, {
  missingRE: 'เว็บแทนค่า RE ที่ขาดด้วยศูนย์',
  year: 'ใช้ผลของปีก่อนหน้า',
  restart: 'แอปยังแสดงงดจ่ายหลังเริ่มรับใหม่',
  re: 'API ยังใช้ RE รุ่นเก่า',
  wage: 'เว็บค้างค่าจ้างก่อนแก้ไข',
  identity: 'แอปแสดงข้อมูลผู้ใช้คนก่อน',
  callback: 'รับผลซ้ำแล้วบันทึกเงินเข้าสองครั้ง',
  receipt: 'เว็บทำเลขรับคำขอหาย',
  freeze: 'งานข้ามคืนเขียนทับรุ่นคำขอ',
  lost: 'ไม่มีคำสั่งและหลักฐานโอน',
  lower: 'จ่ายแล้วมากกว่าสิทธิที่แก้ไข',
  dest: 'สั่งจ่ายผิดผู้รับ ยอดตรง',
  floor: 'แอประบุขั้นต่ำเป็นยอดรับทันที',
  round: 'คำสั่งคลาดเคลื่อนหนึ่งสตางค์',
});
const names = ['ข้อมูลกลาง / API', 'SSO Plus', 'e-Self Service', 'คำสั่งจ่าย', 'ผลธนาคาร'];
const proofInfo = [
  [
    'สบท. และผู้ดูแล Core / CARE',
    'ผลสิทธิอ้างอิงที่รับรองแล้วกับข้อมูลตอบกลับ API ของคน งวด และรุ่นเดียวกัน รวมเวลาอ่านข้อมูลและรหัสอ้างอิง',
    'ค้นทุกรายที่ใช้รุ่นกฎหรือชุดข้อมูลเดียวกัน เทียบจำนวนงวดและค่ารายช่องก่อนกระจายข้อมูลใหม่',
  ],
  [
    'เจ้าของ SSO Plus และทีม API',
    'ภาพหน้าจอ รุ่นแอป เวลาซิงก์ ค่าใน cache และผล API ขณะเดียวกัน ทดสอบก่อนและหลังล้าง cache',
    'ค้นผู้ใช้รุ่นที่กระทบ เทียบจอเดิมกับรุ่นแก้ ยืนยันการหมดอายุ cache โดยไม่บังคับให้ผู้ใช้แก้เอง',
  ],
  [
    'เจ้าของ e-Self Service และทีม API',
    'ข้อมูลตอบกลับเว็บ ณ เวลาเดียวกับหน้าจอ รุ่นหน้าเว็บ สถานะ session บันทึกคำขอและรหัสเหตุ',
    'ทดสอบเปิดค้างข้ามวัน เข้าซ้ำ โหลดใหม่ และยืนยันว่าคำขอเดิมยังอยู่ครบ',
  ],
  [
    'ผู้ดูแล Core ระบบจ่าย และการเงิน',
    'เลขคำสั่งแยกตามงวด รายการปรับปรุง ยอดสุทธิ รหัสป้องกันการส่งซ้ำ และรายการที่ส่งไปธนาคาร',
    'แยกเฉพาะคำสั่งผิดที่ยังระงับได้ตามอำนาจ ตรวจผลเดิมก่อนสั่งใหม่และกระทบยอดรายคน',
  ],
  [
    'การเงินและผู้ประสานธนาคาร',
    'ผลตอบกลับรายธุรกรรม เวลา รหัสสำเร็จ ปฏิเสธ หรือคืนรายการ เทียบกับเลขคำสั่งและบัญชีแยกประเภท',
    'แยกยอดขาดและเกิน ตรวจรายการที่ยังไม่มีผล ห้ามสรุปว่าจ่ายซ้ำจากจำนวนครั้งที่ส่งคำสั่งเพียงอย่างเดียว',
  ],
];
const label = (k) => states[k] || k;
const kind = (s) =>
  s === 'less'
    ? 'สิทธิชราภาพสะสม'
    : s === 'age' || s === 'insured'
      ? 'ประมาณการบำนาญ'
      : s === 'review'
        ? 'รอผลวินิจฉัย'
        : s === 'saved'
          ? 'เงินออมสะสม'
          : s === 'paused'
            ? 'งวดที่งดจ่าย'
            : s === 'off'
              ? 'ยังโหลดไม่ได้'
              : 'บำนาญที่อนุมัติ';
function reference(i) {
  const [title, desc, months, state, amount, fault, id] = refs[i],
    estimate = ['age', 'insured'].includes(state),
    paid = state === 'paid',
    sent = ['paid', 'ordered', 'returned'].includes(state),
    period = [3, 20].includes(i) ? 'ส.ค. 70' : i === 25 ? 'ก.ย. 71' : 'ก.ย. 70';
  const obj = {
    id,
    months,
    state,
    amount,
    period,
    source:
      i === 15
        ? 'RE-02'
        : i === 16
          ? 'W2'
          : i === 20
            ? 'FR-01'
            : i === 19
              ? 'R-019'
              : i === 23
                ? 'RE รอประกาศ'
                : i === 25
                  ? 'Y2'
                  : i === 3
                    ? 'FR-03'
                    : '',
    ver: [12, 15, 22].includes(i) ? 'v3' : i === 0 ? 'v1' : 'v2',
    type: kind(state),
    pending: i === 0 ? 1 : 0,
  };
  return { i, title, desc, estimate, paid, sent, fault, obj };
}
function legacyChoices(i) {
  const r = reference(i),
    list = ['ok', r.fault, 'off', 'version', 'wrongperiod'];
  if (r.estimate && r.obj.amount != null) list.push('savings', 'wronglabel', 'eligible', 'web');
  if (i === 24) return ['ok', 'resume'];
  if (r.estimate) list.push('floor');
  if (r.paid && ![12, 15, 22].includes(i))
    list.push(
      'cache',
      'api',
      'web',
      'order',
      'duplicate',
      'twice',
      'unknown',
      'bank',
      'bankplus',
      'stale',
      'dest',
      'round'
    );
  if (i === 7) list.push('retry');
  if (i === 5) list.push('duplicate');
  if ([12, 15].includes(i)) list.push('cache', 'stale');
  return [...new Set(list)];
}
function run(i, key) {
  const r = reference(i),
    x = r.obj,
    a = x.amount,
    api = { ...x },
    rev = [12, 15].includes(i),
    base = r.sent ? (rev ? [3000, 200] : [a]) : [];
  let orders = base.slice(),
    bank = r.paid ? base.slice() : [],
    outcome = r.paid ? 'success' : r.sent ? (i === 7 ? 'reject' : 'pending') : 'none';
  if (key === 'year') Object.assign(api, { source: 'Y1', amount: 3700 });
  if (key === 're') Object.assign(api, { source: 'RE-01', amount: 3000, ver: 'v2' });
  if (key === 'freeze') api.source = 'FR-02';
  if (key === 'cutoff') api.period = 'ก.ย. 70';
  if (key === 'dupmonth') api.months++;
  if (['api', 'protect', 'employer'].includes(key)) api.amount = key === 'protect' ? 3200 : a - 200;
  let app = { ...api },
    web = { ...api };
  switch (key) {
    case 'restart':
      Object.assign(app, { state: 'paused', amount: null, type: kind('paused') });
      break;
    case 'missingRE':
      web.source = 'RE = 0';
      web.amount = 2900;
      break;
    case 'identity':
      app.id = 'B99';
      break;
    case 'wage':
      web.source = 'W1';
      web.amount = 3000;
      break;
    case 'receipt':
      web.source = '';
      break;
    case 'floor':
      app.type = 'เริ่มรับขั้นต่ำได้ทันที';
      app.amount = 720;
      break;
    case 'round':
      orders = [a - 0.01];
      bank = orders.slice();
      break;
    case 'lost':
      orders = [];
      bank = [];
      outcome = 'pending';
      app.state = web.state = 'approved';
      break;
    case 'lower':
      orders = [3400];
      bank = [3400];
      break;
    case 'pending':
      Object.assign(app, { months: 180, pending: 0, state: 'age', type: kind('age'), amount: 3200 });
      break;
    case 'savings':
      Object.assign(app, { state: 'saved', type: kind('saved'), amount: 105600 });
      break;
    case 'eligible':
      Object.assign(web, { state: 'approved', type: kind('approved') });
      break;
    case 'early':
      app.state = 'paid';
      break;
    case 'retry':
      web.state = 'paid';
      break;
    case 'cache':
      app.amount = a - 200;
      app.ver = rev ? 'v2' : 'v1';
      break;
    case 'version':
      web.ver = i === 0 ? 'v0' : 'v1';
      break;
    case 'wrongperiod':
      app.period = [3, 20].includes(i) ? 'ก.ค. 70' : i === 25 ? 'ส.ค. 71' : 'ส.ค. 70';
      break;
    case 'zero':
      web.amount = 0;
      break;
    case 'off':
      web = null;
      break;
    case 'wronglabel':
      app.type = kind('approved');
      break;
    case 'web':
      web.amount = a + 200;
      break;
    case 'order':
      orders = [a - 200];
      bank = [a - 200];
      break;
    case 'bank':
      bank = [a - 200];
      break;
    case 'bankplus':
      bank = [a + 200];
      break;
    case 'duplicate':
      orders.push(a);
      outcome = 'incomplete';
      break;
    case 'twice':
      orders.push(a);
      bank.push(a);
      break;
    case 'unknown':
      bank = [];
      outcome = 'pending';
      app.state = 'ordered';
      web.state = 'ordered';
      break;
    case 'stale':
      app.state = 'ordered';
      break;
    case 'resume':
      orders = [3150];
      bank = [3150];
      outcome = 'success';
      break;
    case 'fullagain':
      orders = [3000, 3200];
      bank = [3000, 3200];
      break;
  }
  const diffs = (d) =>
    !d
      ? ['โหลดข้อมูลไม่ได้']
      : [
          ['id', 'ผิดคน'],
          ['source', 'รหัสอ้างอิง'],
          ['amount', 'ยอดเงิน'],
          ['months', 'จำนวนงวด'],
          ['state', 'สถานะ'],
          ['type', 'ชนิดยอด'],
          ['period', 'งวดสิทธิ'],
          ['ver', 'รุ่นข้อมูล'],
          ['pending', 'งวดรอ'],
        ]
          .filter(([f]) => x[f] !== d[f])
          .map((v) => v[1]);
  const issues = [diffs(api), diffs(app), diffs(web), [], []];
  if (key === 'dest') issues[3].push('ผู้รับ B99 แทน ' + x.id);
  if (key === 'callback') issues[4].push('ลงบัญชี 2 ครั้งต่อ TX-101');
  if (key === 'lower') issues[3].push('ยอดเดิมก่อนแก้ผลสิทธิ');
  if (orders.length !== base.length) issues[3].push(orders.length > base.length ? 'คำสั่งเกิน' : 'คำสั่งขาด');
  if (sum(orders) !== sum(base)) issues[3].push('ยอดคำสั่งต่าง');
  if (outcome === 'success' && sum(bank) !== sum(r.paid ? base : [])) issues[4].push('ยอดรับต่าง');
  if (outcome === 'success' && bank.length !== base.length) issues[4].push('จำนวนผลโอนต่าง');
  const unresolved = ['pending', 'incomplete'].includes(outcome),
    rejected = outcome === 'reject';
  const first = key === 'lost' ? 3 : key === 'unknown' ? 4 : issues.findIndex((v) => v.length);
  const fail = first >= 0 || outcome === 'incomplete';
  const delta =
    outcome === 'success' && key !== 'dest' ? Math.round((sum(bank) - sum(r.paid ? base : [])) * 100) / 100 : null;
  const cash =
    key === 'dest'
      ? 'ยอดตรงแต่ผิดคน แยกสอบสวนทั้งสองบัญชี'
      : key === 'lost'
        ? 'ไม่พบคำสั่ง ตรวจรายการตกหล่นก่อนส่งใหม่'
        : unresolved
          ? 'รอผลธนาคาร ยังปิดยอดไม่ได้'
          : rejected
            ? 'โอนไม่สำเร็จ ต้องติดตาม'
            : delta === null
              ? 'ยังไม่มีการจ่ายงวดนี้'
              : delta === 0
                ? 'โอนตรงกับสิทธิ'
                : (delta < 0 ? 'จ่ายขาด ' : 'จ่ายเกิน ') + baht(Math.abs(delta)) + ' บาท';
  return {
    r,
    x,
    api,
    app,
    web,
    orders,
    bank,
    outcome,
    issues,
    first,
    fail,
    delta,
    cash,
    unresolved,
    rejected,
    focus: first >= 0 ? first : unresolved || rejected || r.paid ? 4 : 0,
  };
}
const reasons = {
  pending: 'แอปรวมงวดที่รอยืนยัน ทำให้เห็นว่าครบ 180 เดือนเร็วกว่าผลสิทธิ',
  savings:
    'แอปรุ่นเดิมยังเน้นเงินก้อน ผู้ประกันตนอาจเข้าใจว่าถอนยอดนี้ได้ ทั้งที่ผลอ้างอิงให้แสดงบำนาญรายเดือนแบบมีเงื่อนไข',
  eligible: 'เว็บแสดงว่าอนุมัติแล้ว ทั้งที่ยังมีเงื่อนไขค้างอยู่',
  cutoff: 'ข้อมูลกลางใช้เดือนยื่นคำขอแทนงวดสิทธิ ทั้งสองหน้าจอจึงตรงกันแต่ผิดจากต้นทาง',
  early: 'แอปแจ้งว่าเงินเข้าแล้วทั้งที่ยังไม่มีผลโอนสำเร็จ',
  cache: 'แอปแสดงยอดจากรุ่นก่อนหน้า ขณะที่ข้อมูลกลาง เว็บ และยอดโอนตรงกับผลล่าสุด',
  protect: 'ทั้งแอปและเว็บได้รับยอดที่ต่ำกว่าผลรับรองสำหรับผู้รับเดิม แต่คำสั่งจ่ายยังถูกต้อง',
  dupmonth: 'ข้อมูลกลางเพิ่มจำนวนเดือนทั้งที่ผลอ้างอิงนับไว้เดือนเดียว ยอดเงินยังตรงจึงตรวจจากยอดอย่างเดียวไม่ได้',
  employer: 'ยอดที่ส่งไปแสดงขาดข้อมูลจากหนึ่งนายจ้าง แม้คำสั่งจ่ายจะตรงกับผลสิทธิ',
  off: 'หน้าเว็บรับข้อมูลไม่ได้ ต้องแยกจากกรณีไม่มีสิทธิหรือยอดเป็นศูนย์',
  fullagain: 'มีการจ่ายเดิม 3,000 บาทแล้ว ควรเพิ่มเพียง 200 บาท แต่ส่งยอดใหม่เต็มจำนวนอีกครั้ง',
  resume: 'หน้าจอแจ้งงดจ่ายถูกต้อง แต่ชุดคำสั่งอัตโนมัติยังดึงยอดเดิมไปจ่าย',
  zero: 'เว็บแทนค่าว่างด้วย 0 บาท ทำให้ตีความว่ายอดเป็นศูนย์ทั้งที่ยังไม่มีประมาณการ',
  api: 'ข้อมูลที่ส่งให้แอปและเว็บต่ำกว่าผลสิทธิทั้งคู่ แม้สองช่องทางจะแสดงตรงกัน',
  wronglabel: 'จำนวนเงินเท่ากัน แต่แอปเรียกยอดประมาณการว่ายอดอนุมัติ',
  web: 'เว็บแสดงยอดเกินจากข้อมูลที่ได้รับ 200 บาท',
  order: 'หน้าจอทั้งสองแสดงถูกต้อง แต่ยอดในคำสั่งจ่ายต่ำกว่าเป้าหมาย',
  duplicate: 'พบคำสั่งเกินหนึ่งรายการ ต้องตรวจผลของคำสั่งเดิมและคำสั่งใหม่ก่อนสรุปยอดโอน',
  twice: 'มีรหัสธุรกรรมสำเร็จสองรายการในงวดเดียวกัน ทั้งที่ควรจ่ายเพียงครั้งเดียว',
  unknown: 'คำสั่งถูกส่งแล้ว แต่ผลธนาคารยังไม่ถึงระบบติดตาม ตรวจสถานะจากธนาคารก่อนสั่งซ้ำ',
  bank: 'คำสั่งจ่ายถูกต้อง แต่ผลโอนสำเร็จต่ำกว่าคำสั่ง',
  bankplus: 'คำสั่งจ่ายถูกต้อง แต่ผลโอนสำเร็จสูงกว่าคำสั่ง',
  stale: 'แอปยังแจ้งว่ารอโอน แม้ธุรกรรมธนาคารสำเร็จแล้ว',
  version: 'ยอดเท่ากัน แต่เว็บยังอ้างข้อมูลคนละรุ่น ต้องตรวจเวลาซิงก์ก่อนยืนยันความตรงกัน',
  wrongperiod: 'แอปแสดงยอดเงินเท่ากันจากคนละงวด การตรวจยอดอย่างเดียวจะไม่พบปัญหา',
  retry: 'เว็บแจ้งโอนสำเร็จทั้งที่ธนาคารปฏิเสธรายการ',
};
Object.assign(reasons, {
  year: 'API เลือกผลคนละปี แม้จำนวนเดือนและวันยื่นของสองจอจะตรงกัน',
  restart: 'แอปใช้สถานะเก่าแม้ฝ่ายสิทธิฯ รับรองการเริ่มจ่ายใหม่แล้ว',
  missingRE: 'เว็บแสดงยอดจากข้อมูลที่ไม่ครบ ควรแสดงว่ารอข้อมูลเฉพาะประมาณการ',
  re: 'แอปกับเว็บอ่าน RE-01 เหมือนกัน แต่สิทธิและยอดจ่ายใช้ RE-02 ต้องหาให้ครบทุกคนที่พึ่งงวดนี้',
  wage: 'ยอดเว็บอ้างค่าจ้าง W1 แม้ผลสิทธิใช้ W2 ต้องไล่ตั้งแต่ประวัติค่าจ้างถึงหน้าเว็บ',
  identity: 'ยอดเงินตรงแต่เป็นข้อมูลของอีกคน ให้ปิดการแสดงผลและแจ้งทีมคุ้มครองข้อมูลทันที',
  callback: 'TX-101 เดิมถูกรับสองครั้ง เงินเข้าจริงครั้งเดียว 3,200 บาท แต่บัญชีบันทึก 6,400 บาท',
  receipt: 'เว็บไม่มีเลขรับ R-019 ตรวจทะเบียนรับก่อนให้ยื่นซ้ำ',
  freeze: 'ระบบเขียนทับ FR-01 เป็น FR-02 จึงย้อนตรวจชุดข้อมูลเมื่อรับเรื่องไม่ได้',
  lost: 'ผลรับรองไม่มีคู่ในชุดคำสั่ง ตรวจจากรายชื่อผู้มีสิทธิทั้งชุด การตรวจจากคำสั่งอย่างเดียวจะไม่พบ',
  lower: 'พบเงินเกินหลังทบทวน 200 บาท ต้องรักษาประวัติเดิมและส่งการเงินพิจารณา ห้ามหักคืนอัตโนมัติ',
  dest: 'คำสั่งและเงินโอนไป B99 แทนเจ้าของสิทธิ ระบบที่ดูเฉพาะผลรวมจะพลาดกรณีนี้',
  floor: 'ขั้นต่ำตามเงื่อนไขกลายเป็นยอดรับทันที ทั้งที่ยังไม่เริ่มจ่าย',
  round: 'ผลต่างเพียงหนึ่งสตางค์ต่อคน ตรวจที่กติกาปัดเศษและหน่วยจัดเก็บก่อนออกคำสั่ง',
});
const pill = (s, cls = 'info') => '<span class="pill ' + cls + '">' + s + '</span>';
const pair = (a, b) => '<div class="pair"><span>' + a + '</span><b>' + b + '</b></div>';
function money(a, unit = 'บาท') {
  return '<div class="amount">' + baht(a) + (a == null ? '' : '<span class="unit">' + unit + '</span>') + '</div>';
}
function floorTag(d) {
  if (!d || d.type === 'เริ่มรับขั้นต่ำได้ทันที' || !['age', 'insured'].includes(d.state)) return '';
  return '<div style="margin:8px 0 3px;padding:8px 9px;background:#dff6ed;color:#005b53;border-radius:7px;font-size:.86rem">ขั้นต่ำเมื่อเข้าเงื่อนไขบำนาญ · ตัวเลขสมมติ<b style="display:block;font-size:1.05rem">720 บาท/เดือน</b></div>';
}
function projection(o) {
  if (!o) return 'ยังตรวจข้อมูลไม่ได้ โปรดลองอีกครั้ง';
  if (o.state === 'less') return 'อีก ' + (180 - o.months) + ' เดือนที่ยืนยันจึงครบเกณฑ์บำนาญ';
  if (o.state === 'age' || o.state === 'insured')
    return 'ยังไม่เริ่มจ่ายบำนาญ' + (o.amount === null ? ' · รอข้อมูลประมาณการ' : '');
  return (
    {
      review: 'รับคำขอแล้ว รอผลการพิจารณา',
      ordered: 'ยังไม่มีผลยืนยันจากธนาคาร',
      approved: 'รอขั้นตอนสั่งจ่าย',
      paid: 'ธนาคารยืนยันการโอนแล้ว',
      returned: 'ติดต่อสำนักงานเพื่อตรวจสอบการรับเงิน',
      paused: 'ไม่มีคำสั่งจ่ายสำหรับงวดนี้',
      saved: 'เงินสะสมกรณีชราภาพ',
    }[o.state] || ''
  );
}
const status = (v, idx) =>
  v.issues[idx].length
    ? pill('ต่างจากสิทธิ', 'err')
    : idx === 4 && v.unresolved
      ? pill('ยังไม่ยืนยัน', 'pending')
      : idx === 4 && v.rejected
        ? pill('ตีกลับ', 'pending')
        : idx > 2 && !v.r.sent
          ? pill('ยังไม่ถึงขั้น')
          : pill('ตรงกัน', 'ok');
function channel(d, v, idx) {
  if (v.r.i === 24)
    return '<article class="panel card"><h3>' + names[idx] + '</h3><p>ปิดการเข้าถึงบัญชีส่วนตัว</p></article>';
  const mobile = idx === 1,
    issues = v.issues[idx],
    bad = issues.length > 0;
  return (
    '<article class="panel card ' +
    (bad ? 'errline' : '') +
    '"><div class="captop"><span class="cap">' +
    names[idx] +
    '</span>' +
    status(v, idx) +
    '</div><div class="mock ' +
    (mobile ? '' : 'web') +
    '"><div class="mockhead"><span>' +
    (mobile ? 'SSO Plus' : 'e-Self Service') +
    '</span><span>ชราภาพ</span></div><div class="screen">' +
    (d
      ? '<small>' +
        d.id +
        ' · ' +
        d.period +
        ' · ' +
        d.ver +
        (d.source ? ' · ' + d.source : '') +
        '</small>' +
        floorTag(d) +
        '<div class="tile"><h3>' +
        d.type +
        '</h3>' +
        money(d.amount, d.state === 'saved' ? 'บาท' : 'บาท/เดือน') +
        pill(label(d.state), ['returned', 'ordered', 'review', 'less'].includes(d.state) ? 'pending' : 'info') +
        '</div><b style="font-size:.89rem">ยืนยัน ' +
        d.months +
        ' เดือน' +
        (d.pending ? ' · รอ ' + d.pending : '') +
        '</b><div class="meter"><i style="width:' +
        Math.min(100, (d.months / 180) * 100) +
        '%"></i></div><p class="desc">' +
        projection(d) +
        '</p>'
      : '<div class="tile"><h3>โหลดข้อมูลไม่ได้</h3><p class="desc">กรุณาลองใหม่อีกครั้ง</p></div>') +
    '</div></div><div class="cardfoot ' +
    (bad ? 'errtext' : '') +
    '">' +
    (bad ? 'ตรวจพบ · ' + issues.join(' / ') : 'ตรงกับผลสิทธิอ้างอิง') +
    '</div></article>'
  );
}
function referenceCard(v) {
  let { x, r } = v;
  return (
    '<article class="panel card ref"><div class="captop"><span class="cap">สิทธิอ้างอิง</span>' +
    pill('ข้อมูลตั้งต้น') +
    '</div><h3>' +
    x.type +
    '</h3>' +
    money(x.amount, 'บาท/เดือน') +
    '<p class="casecopy">' +
    r.desc +
    '</p><hr>' +
    pair('รหัสจำลอง', x.id + ' · ' + x.ver) +
    pair('งวดอ้างอิง', x.period) +
    (x.source ? pair('อ้างอิง', x.source) : '') +
    pair('เดือนยืนยัน', x.months + (x.pending ? ' + รอ 1' : '')) +
    pair('สถานะเป้าหมาย', label(x.state)) +
    floorTag(x) +
    '<p class="note" style="color:#bce9e0">' +
    projection(x) +
    '</p></article>'
  );
}
function payment(v) {
  let bad = v.issues[3].length || v.issues[4].length,
    outcome = {
      success: 'สำเร็จ',
      reject: 'ธนาคารปฏิเสธ',
      pending: 'รอยืนยัน',
      none: 'ยังไม่มีผลโอน',
      incomplete: 'ยังได้ผลไม่ครบ',
    }[v.outcome];
  const detail = (a, pre) => a.map((n, j) => pre + '-' + (101 + j) + ' · ' + baht(n)).join('<br>') || '—';
  return (
    '<article class="card panel ' +
    (bad ? 'errline' : '') +
    '"><div class="captop"><span class="cap">ระบบจ่ายเงิน</span>' +
    (bad ? pill('พบส่วนต่าง', 'err') : status(v, 4)) +
    '</div><div class="paycell ' +
    (v.issues[3].length ? 'bad' : '') +
    '"><h3>คำสั่งจ่าย · ' +
    v.orders.length +
    ' รายการ</h3>' +
    money(v.orders.length ? sum(v.orders) : null) +
    '<small>' +
    detail(v.orders, 'PO') +
    '</small></div><div class="connector"></div><div class="paycell ' +
    (v.issues[4].length ? 'bad' : '') +
    '"><h3>ธนาคาร · ' +
    outcome +
    '</h3>' +
    money(v.bank.length ? sum(v.bank) : null) +
    '<small>' +
    (v.bank.length ? detail(v.bank, 'TX') : v.rejected ? 'รหัสจำลอง R01 · ตีกลับ' : 'ยังไม่มียอดสำเร็จ') +
    '</small></div><p class="cardfoot ' +
    (bad ? 'errtext' : '') +
    '">' +
    v.cash +
    (fault === 'dest' ? ' · ปลายทาง B99' : fault === 'callback' ? ' · บัญชี 6,400 บาท' : '') +
    '</p></article>'
  );
}
