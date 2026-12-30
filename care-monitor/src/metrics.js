const cashPath = 'RIGHT BEN FIP BANK',
  outPath = 'RIGHT BEN FIP',
  channelPath = 'RIGHT API PLUS WEB',
  allPath = 'SCOPE RIGHT BASE API PLUS WEB FIP BANK GL WORK',
  jobPath = 'WORK SCOPE';
const sourceFlags = {
  base: 'BASE',
  right: 'RIGHT',
  api: 'API',
  plus: 'PLUS',
  web: 'WEB',
  orders: 'FIP',
  bank: 'BANK',
  ledger: 'GL',
  work: 'WORK',
};
const metricBooks = [
  'สิทธิและผู้ใช้',
  'เงินและคำสั่ง',
  'งานที่สำนักงานต้องติดตาม',
  'ฐานเดือน A1–A7',
  'การตรวจ UI',
  'ขอบเขตการทดสอบ',
];
let metrics = [];
function m(id, b, title, unit, src, fields, calc, value, drill = '') {
  metrics.push({
    id,
    b,
    title,
    unit,
    src: src.split(' '),
    fields,
    calc,
    value: value || ((s) => qty(s[id])),
    drill,
  });
}
const cnt = (pred) => (s, rows) => qty(rows.filter(pred).length);
const affectedPoint = (node) => (s, rows) => qty(rows.filter((z) => z.errors.some((f) => f.node === node)).length);
const tickets = (mode) => (s, rows) =>
  qty(
    uniq(
      rows
        .filter((z) => inScope(z, mode))
        .map((z) => z.r.work?.ticket)
        .filter(Boolean)
    ).length
  );
const chFields =
  'person · period · version · source · months · pending · state · kind · amountSat · floorSat · since · rule · reason';
m(
  'total',
  0,
  'รายการที่นำมาตรวจ',
  'คน–งวด',
  'SCOPE RIGHT REG',
  'records[].id · right.person + period',
  'นับแถวคน × งวด ณ เวลาตัด เฉพาะที่ส่งมา แถวที่ขาดผลอ้างอิงนับด้วย id แยกไว้กลุ่ม 00',
  null,
  'all'
);
m(
  'expectedCount',
  0,
  'ขอบเขตที่ต้องตรวจ',
  'คน–งวด',
  'SCOPE',
  'days[].total',
  'ยอดควบคุมจากทะเบียนต้นทาง ก่อนเชื่อมผลปลายทาง ไม่ใช้จำนวนแถวจ่ายสำเร็จแทน',
  () => qty(currentDay().total)
);
m(
  'absent',
  0,
  'จำนวนที่ยังส่งไม่ครบ',
  'คน–งวด',
  'SCOPE',
  'total − records.length',
  'จำนวนที่ต้องมีลบจำนวนที่ได้รับ แสดงเฉพาะช่องว่างเชิงจำนวน ยังระบุตัวที่หายไม่ได้',
  (s) => qty(currentDay().total - s.total)
);
m(
  'people',
  0,
  'ผู้ประกันตนที่ระบุได้',
  'คน',
  'REG RIGHT',
  'right.person · proof.right',
  'จำนวนรหัสคนไม่ซ้ำที่มีหลักฐานอ้างอิง ไม่นับรหัสเคสเป็นรหัสคน'
);
m(
  'stateCount',
  0,
  'กลุ่มสถานะอ้างอิง',
  'กลุ่ม',
  'REG BASE RE CLAIM RIGHT BANK',
  'right.state · proof.right',
  'นับสถานะอ้างอิงต่างกัน รวม 00 เมื่อข้อมูลไม่พอ ผลอ้างอิงที่คาดว่าจะจ่ายแล้วอาจต่างจากผลธนาคารที่ตรวจ',
  (_, rows) => qty(uniq(rows.map(scenarioIndex)).length),
  'grid'
);
m(
  'alerts',
  0,
  'พบผลต่างยืนยันได้',
  'คน–งวด',
  allPath,
  'errors[] จากการตรวจที่มีค่าเทียบ',
  'นับรายการที่มีอย่างน้อยหนึ่งผลต่างที่วัดได้ แม้มีข้อรอยืนยันอื่นในรายการเดียวกัน',
  null,
  'known'
);
m(
  'types',
  0,
  'แบบงานหลักในกลุ่มพบผลต่าง',
  'แบบ',
  allPath,
  'primaryFactor · flags[].node + code',
  'นับประเภทงานหลักไม่ซ้ำของรายการที่มีผลต่าง ลำดับตรวจอาจยกการตามหลักฐานขึ้นก่อน รายละเอียดผลตรวจอื่นอยู่ในตัวกรองรหัสร่วม',
  null,
  'grid'
);
m(
  'affected',
  0,
  'คนที่พบผลต่าง',
  'คน',
  allPath,
  'right.person · proof.right · errors[]',
  'คนไม่ซ้ำจากรายการที่พบผลต่าง รวมกรณีข้อมูลต้นทางและกระบวนการ ยังสรุปไม่ได้ว่าทุกคนเปิดหน้าจอหรือเสียเงิน',
  null,
  'known'
);
m(
  'seen',
  0,
  'ผลจอต่างหรือขัดข้อง',
  'คน',
  channelPath,
  'right.person · plus.* / web.* · proof.plus / web',
  'นับคนไม่ซ้ำเมื่อพบผลต่างหรือ error ที่มีหลักฐานจออย่างน้อยหนึ่งช่อง หากมีแค่ API ห้ามนับเป็นผลจอ หลักฐานทดสอบไม่ยืนยันว่าผู้ใช้เปิดจริง',
  null,
  'users'
);
for (const [node, src] of [
  ['api', 'RIGHT CLAIM RE API'],
  ['plus', 'RIGHT API PLUS'],
  ['web', 'RIGHT API WEB'],
]) {
  m(
    node,
    0,
    nodeNames[node] + ' ต่างจากค่าที่รับรอง',
    'คน–งวด',
    src,
    'right ↔ ' + node + ' · ' + chFields + ' · proof.' + node,
    'นับครั้งเดียวต่อแถวที่ช่องนี้ต่างหรือมี error แยกข้อมูลหายไว้รอยืนยัน แต่ละช่องอาจพบคนเดียวกัน ห้ามบวกข้ามช่อง',
    affectedPoint(node)
  );
}
m(
  'months',
  0,
  'มีหลักฐานเดือนที่ครบ 180',
  'คน–งวด',
  'CON C39 BASE RIGHT',
  'right.months / pending / since · proof.right',
  'นับรายการที่ยืนยันอย่างน้อย 180 เดือนและระบุเดือนที่ครบ ต้องเรียงงวดที่รับรองหลังรวมทุกมาตราและนายจ้างเป็นหนึ่งเดือนก่อนหาลำดับ 180 ข้อมูลชุดนี้ตรวจการมีค่าเท่านั้น',
  cnt((z) => z.r.proof.right && z.r.right?.months >= 180 && z.r.right.since)
);
m(
  'monthMissing',
  0,
  'ครบงวดแต่ไม่มีเดือนที่ครบ',
  'คน–งวด',
  'CON C39 BASE RIGHT',
  'right.months / since · proof.right',
  'นับรายการที่ยืนยันอย่างน้อย 180 เดือนแต่ขาด since ต้องขอประวัติสะสม ห้ามอนุมานจากเดือนปัจจุบัน',
  cnt((z) => z.r.proof.right && z.r.right?.months >= 180 && !z.r.right.since)
);
m(
  'reRun',
  0,
  'คนที่ต้องตรวจซ้ำเมื่อแก้ RE',
  'คน',
  'RE BASE BEN RIGHT',
  'ต้องเพิ่มตาราง (เดือน RE, รุ่น RE, run, person, period, การใช้)',
  'หาคนไม่ซ้ำจากสหภาพของผู้ใช้ RE รุ่นเก่าในการคำนวณแต่ละส่วน แล้วทวนทุกงวดที่ได้รับผล ฟิลด์ source ตัวเดียวไม่พอ รุ่น 1 จึงไม่คิดยอดนี้',
  () => 'ยังวัดไม่ได้'
);
const deltaDef =
  'Δ = ยอดธนาคารสำเร็จที่ตัด tx ซ้ำแล้ว − ผลรวมแผนสุทธิที่รับรองในคนและงวดเดียวกัน คิดเป็นสตางค์เมื่อยืนยันผู้รับและผลครบ';
const moneyFields =
  'right.person + period · expected[] · orders[].id / person / period · bank[].tx / order / state / person / amountSat · proof';
for (let [key, name, formula] of [
  ['netShort', 'จ่ายขาด', 'รวม −Δ เฉพาะแถวที่ Δ < 0'],
  ['netOver', 'จ่ายเกิน', 'รวม Δ เฉพาะแถวที่ Δ > 0'],
  ['net', 'ผลต่างสุทธิ', 'ค่าสัมบูรณ์ของยอดขาดรวมลบยอดเกินรวม สุทธิศูนย์ยังอาจมีคนได้เงินผิด'],
  ['gross', 'ความคลาดเคลื่อนรวม', 'ยอดขาดรวมบวกยอดเกินรวม เท่ากับผลรวม |Δ| ทุกแถวที่สรุปได้'],
  ['under', 'ผู้ได้รับเงินขาด', 'นับคนไม่ซ้ำที่มี Δ < 0 อย่างน้อยหนึ่งงวด'],
  ['over', 'ผู้ได้รับเงินเกิน', 'นับคนไม่ซ้ำที่มี Δ > 0 อย่างน้อยหนึ่งงวด'],
  ['cash', 'ผู้ได้รับเงินคลาดเคลื่อน', 'นับคนไม่ซ้ำที่มี Δ ≠ 0 ขาดและเกินคนละงวดอาจเป็นคนเดียวกัน'],
]) {
  let amt = ['netShort', 'netOver', 'net', 'gross'].includes(key);
  m(
    key,
    1,
    name,
    amt ? 'บาท' : 'คน',
    cashPath,
    moneyFields,
    formula + ' · ' + deltaDef,
    amt ? (s) => sat(s[key]) : null,
    key === 'under' || key === 'netShort' ? 'short' : key === 'over' || key === 'netOver' ? 'excess' : 'cash'
  );
}
m(
  'unknown',
  1,
  'ยังสรุปเงินไม่ได้',
  'คน–งวด',
  cashPath,
  moneyFields,
  'ข้อมูลอ้างอิงหรือหลักฐานจ่ายไม่ครบ หรือมีแผน/คำสั่ง/ผลที่ยังจับคู่ไม่ลงตัว รวมตีกลับ รอ และผิดผู้รับ แยกจากยอดศูนย์และจากรายการที่ยังไม่ถึงรอบ',
  null,
  'pending'
);
m(
  'matched',
  1,
  'กระทบยอดเป็นเงินได้',
  'คน–งวด',
  cashPath,
  moneyFields,
  deltaDef + ' นับแถวที่มีค่า Δ รวมแถวที่ตรงกัน',
  cnt((z) => z.money != null)
);
m(
  'orders',
  1,
  'พบความต่างของคำสั่ง',
  'คน–งวด',
  outPath,
  'expected[] ↔ orders[].{key,amountSat,id,person,period}',
  'เทียบองค์ประกอบ จำนวน ยอด ผู้รับ งวด และ key ของคำสั่ง นับรายการที่มีผลต่าง กรณีไม่มีหลักฐานจะรอ',
  affectedPoint('orders')
);
m(
  'dupeOrder',
  1,
  'กุญแจคำสั่งซ้ำ',
  'คน–งวด',
  outPath,
  'orders[].key / id',
  'มากกว่าหนึ่ง id ที่ใช้กุญแจธุรกิจเดียวกันในแถวเดียวกัน ตรวจความต่างระหว่างจ่ายเพิ่มกับสั่งซ้ำ',
  cnt((z) => z.flags.some((f) => f.code === 'duplicate'))
);
m(
  'lost',
  1,
  'ตกหล่นทั้งคำสั่ง',
  'คน–งวด',
  outPath + ' SCOPE',
  'expected[].length > 0 · orders = [] · proof.orders',
  'มีแผนและหลักฐานว่าชุดคำสั่งว่าง หากไม่พบหลักฐานเลยให้ถือว่ายังตรวจไม่ได้',
  cnt((z) => z.flags.some((f) => f.code === 'lost'))
);
m(
  'bank',
  1,
  'ผลโอนผิดจากคำสั่งหรือสิทธิ',
  'คน–งวด',
  cashPath,
  moneyFields,
  'นับแถวที่ธนาคารมีผลต่างระบุได้ แม้พบหลายรหัสในแถวเดียว นับการรอผลแยกจากนี้',
  affectedPoint('bank')
);
m(
  'dupEvents',
  1,
  'ข้อความตอบกลับซ้ำที่ตัดออก',
  'ข้อความ',
  'FIP BANK',
  'bank[].tx / person / order / amountSat / state',
  'รวมข้อความส่วนเกินที่ tx และเนื้อหาเดียวกัน ถ้า tx เดียวกันแต่เนื้อหาขัดกันให้รอทวน ห้ามรวมเงินซ้ำ',
  (_, rows) => qty(sum(rows.map((z) => z.dup)))
);
m(
  'ledger',
  1,
  'ลงบัญชีต่างจากผลโอน',
  'คน–งวด',
  'RIGHT FIP BANK GL',
  'ledger.count / amountSat ↔ bank[].tx / amountSat · proof.ledger',
  'เทียบจำนวนและยอดหลังตัด tx ซ้ำ แม้ลงบัญชีซ้ำแต่เงินเข้าครั้งเดียว จะไม่นำยอดลงบัญชีมานับเป็นเงินจ่ายเกิน',
  affectedPoint('ledger')
);
for (const [k, labelM, calc, drill] of [
  ['open', 'รายการรอติดตาม', 'พบผลต่างหรือขาดหลักฐานอย่างน้อยหนึ่งข้อ เท่ากับพร้อมส่งแก้บวกรอหลักฐาน', 'open'],
  ['unowned', 'ค้างและไม่มีใบงาน', 'รายการค้างที่ work ว่าง เจ้าภาพแนะนำยังไม่นับเป็นการรับงาน', 'work'],
  ['due', 'รายการเกินนัด', 'ค้างและ dueAt < asOf นับโดยเวลาตามใบงาน ไม่ตั้ง SLA ในเครื่องมือเอง', 'late'],
  ['waiting', 'รอหลักฐาน', 'มีข้อที่ยังตัดสินไม่ได้อย่างน้อยหนึ่งข้อ รวมกรณีพบข้อผิดอื่นด้วย', 'wait'],
  ['ready', 'พร้อมส่งแก้', 'พบผลต่างและไม่มีข้อที่ต้องรอหลักฐาน', 'fix'],
  ['passed', 'ตรงตามจุดตรวจ', 'ไม่มีข้อผิดหรือค้างจากหลักฐานที่ส่งมา และไม่มีงานปิดผลสำเร็จ', 'pass'],
  [
    'fixed',
    'แก้แล้วตรวจซ้ำ',
    'ไม่มีข้อค้าง มีเลขแก้และเลขทวนต่างกัน มีเวลาปิดและหลักฐาน work ณ เวลาปิดหรือหลังจากนั้น',
    'closed',
  ],
]) {
  m(
    k,
    2,
    labelM,
    'คน–งวด',
    allPath,
    'flags[] · work.ticket / dueAt / fixed / verified / closedAt · proof.work.at · asOf',
    calc,
    null,
    drill
  );
}
for (const [k, labelM, calc] of [
  ['open', 'ค้าง', 'มีข้อยกเว้น ณ เวลาตัด'],
  ['new', 'เปิดวันนี้', 'เปิดตามวันที่ openedAt ในวันรายงาน'],
  ['carry', 'ค้างจากวันก่อน', 'ยังค้างและ openedAt ก่อนวันรายงาน'],
  ['resolved', 'ปิดวันนี้', 'ปิดพร้อมผลตรวจซ้ำและ closedAt ตรงกับวันรายงาน'],
]) {
  if (k !== 'open')
    m(
      k,
      2,
      labelM,
      'คน–งวด',
      jobPath,
      'work.ticket / openedAt / closedAt · phase',
      calc + ' นับเฉพาะแถวที่ส่งมา',
      cnt((z) => inScope(z, k)),
      k
    );
  m(
    'ticket_' + k,
    2,
    'ใบงาน' + labelM,
    'ใบ',
    jobPath,
    'work.ticket / openedAt / closedAt / owner · phase',
    'นับ ticket ไม่ซ้ำที่' + calc + ' ใช้ข้อมูล ณ จุดตัด เงื่อนไขเปิดและปิดอาจเกิดวันเดียวกัน ห้ามบวกใบกับรายการ',
    tickets(k),
    k
  );
}
m(
  'owners',
  2,
  'เจ้าภาพที่ยังมีงาน',
  'ทีม',
  jobPath,
  'work.owner · work.ticket',
  'นับเจ้าภาพต่างกันในงานค้างที่มีใบงาน ไม่รวมแถวที่ไม่มีเจ้าภาพ ทีมหนึ่งดูแลหลายคนได้',
  (_, r) => qty(uniq(r.filter((z) => z.flags.length && z.r.work).map((z) => z.r.work.owner)).length),
  'open'
);
m(
  'audit',
  3,
  'ส่งผลตรวจรายงวด',
  'คน–งวด',
  'REG CON C39 BASE RIGHT',
  'checks[].code / month',
  'นับแถวที่มีอย่างน้อยหนึ่งผลตรวจ อาจยังขาดหลักฐาน ขอบเขตไม่ได้ครอบคลุมทุกแถว',
  cnt((z) => z.r.checks.length),
  'audit'
);
auditList.forEach(([name, what, x, y, docs, note], i) => {
  const id = auditRef(i);
  m(
    id,
    3,
    id + ' · ' + name,
    'ต่าง / รอ / ส่งตรวจ',
    ['CON C39 BASE', 'CON BASE', 'C39 BASE', 'CON C39 BASE', 'CON BASE', 'REG CON BASE', 'CON C39 BASE'][i] +
      ' RIGHT',
    'checks[].code / month / expected / actual / ref / observed · proof.base',
    what +
      ' · ' +
      note +
      ' · จำนวนแถวที่มีผลต่างอย่างน้อยหนึ่งเดือน ตามด้วยแถวที่ยังไม่มีผลต่างแต่รอหลักฐาน และแถวที่ส่งทั้งหมด รหัสต่างกันอาจพบคนเดียวกัน',
    (_, rows) => {
      const rr = rows.filter((z) => z.r.checks.some((x) => x.code === id)),
        bad = (z) => z.errors.some((f) => f.code === id);
      return [
        rr.filter(bad).length,
        rr.filter((z) => !bad(z) && z.gap.some((f) => f.code === id)).length,
        rr.length,
      ]
        .map(qty)
        .join(' / ');
    },
    id
  );
});
uiAudit.forEach(([keys, ass, idea, ask], i) => {
  let [key, n] = crosswalk[i];
  m(
    key,
    4,
    key + ' · ' + n,
    'ตรง / ต่าง / ขาด',
    [
      'CON C39 BASE',
      'RE',
      'REG CON BASE',
      'BASE RE',
      'CLAIM RE BEN',
      'RE',
      'CON RE',
      'CLAIM RE',
      'BEN BANK',
      'CLAIM',
    ][i] +
      ' ' +
      channelPath,
    'right.* ↔ plus.* / web.* ' +
      (i === 8 ? ' / api.* ' : '') +
      ' · ' +
      (keys.join(', ') || 'ยังไม่มีฟิลด์เพียงพอ'),
    (keys.length
      ? 'เฉพาะรายการเข้าเกณฑ์ตามรหัสตัวอย่าง ตรวจค่าแยกแอปและเว็บ เรียงตรง ต่าง ขาด ห้ามรวมข้ามข้อ'
      : 'ต้องใช้หลักฐานทดสอบเพิ่ม') +
      ' · ' +
      ask,
    (_, rows) =>
      keys.length
        ? 'Plus ' + uiStat(rows, i, 'plus').text + ' · เว็บ ' + uiStat(rows, i, 'web').text
        : 'ต้องทดสอบแยก',
    'review'
  );
});
m(
  'pairs',
  5,
  'คู่ทดสอบที่ข้อมูลต่างกัน',
  'คู่',
  'SIM',
  'tests[] · makeCase()',
  'หนึ่งประวัติ × หนึ่งทางเลือก รวมตัวควบคุม ตรวจซ้ำหลังตัดเฉพาะชื่อสถานการณ์และกำหนดวัน ลำดับและคนเหมือนกัน ไม่รวม A1–A7 ที่เลือกเพิ่ม',
  () => qty(tests.length),
  'matrix'
);
m(
  'controls',
  5,
  'ตัวควบคุม',
  'คู่',
  'SIM',
  'choices(i) · ok',
  'หนึ่งผลอ้างอิงต่อประวัติ แม้ธนาคารรอหรือตีกลับ ระบบก็อาจแสดงสถานะถูกต้อง',
  () => qty(active.length),
  'matrix'
);
m(
  'inject',
  5,
  'คู่ทดลองข้อผิดพลาด',
  'คู่',
  'SIM',
  'choices(i) ยกเว้น ok',
  'จำนวนคู่ทดสอบที่เลือกปัจจัยผิดปกติหนึ่งตัว อาจส่งผลหลายช่องทาง',
  () => qty(tests.length - active.length),
  'matrix'
);
m(
  'cohort',
  5,
  'กลุ่มตัวอย่างต่อแบบ',
  'คน',
  'SIM',
  'population(group) · records[].delta',
  'จำลองหนึ่งงวดต่อคน ใช้จำนวนที่กำหนดไว้ในแต่ละแบบ นับผลขาด เกิน รอ และผลจอแยกกัน ยอดประมาณผลกระทบแบบกรอกเองคิด ขาด n × m เกิน o × p สุทธิ |nm − op| คลาดเคลื่อนรวม nm + op',
  () => qty(200),
  'pop'
);
