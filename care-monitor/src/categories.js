const stateAxis = {
  less: '01 · งวดยังไม่ครบ',
  age: '02 · ครบงวด รออายุ',
  insured: '03 · รอสิ้นสภาพ',
  review: '04 · อยู่ระหว่างพิจารณา',
  approved: '05 · อนุมัติ รอคำสั่ง',
  ordered: '06 · ส่งคำสั่ง รอธนาคาร',
  paid: '07 · อ้างอิงว่าจ่ายแล้ว',
  returned: '08 · โอนตีกลับ',
  paused: '09 · งดจ่าย',
  other: '00 · อ้างอิงไม่พอ',
};
const moved = [17, 18, 21],
  active = refs.map((r, i) => i).filter((i) => !moved.includes(i)),
  canonical = (i) => (moved.includes(i) ? 6 : i);
function scenarioIndex(z) {
  let st = z.r.right?.state;
  return z.r.proof.right && Object.hasOwn(stateAxis, st) ? st : 'other';
}

function drillPreview(m, rows) {
  if (m.b === 5) return '';
  let pred = (z) => m.drill && inScope(z, m.drill);
  if (m.drill === 'grid') pred = (z) => m.id !== 'types' || z.trigger;
  if (m.b === 4) {
    let n = +m.id.slice(3);
    if (!uiAudit[n - 1][0].length) return '';
    pred = (z) => n === 9 || ids[canonical(cnIdx(z.r.scenario))]?.includes(n);
  }
  if (!m.drill) {
    pred = {
      api: (z) => z.errors.some((f) => f.node === 'api'),
      plus: (z) => z.errors.some((f) => f.node === 'plus'),
      web: (z) => z.errors.some((f) => f.node === 'web'),
      orders: (z) => z.errors.some((f) => f.node === 'orders'),
      bank: (z) => z.errors.some((f) => f.node === 'bank'),
      ledger: (z) => z.errors.some((f) => f.node === 'ledger'),
      matched: (z) => z.money !== null,
      dupEvents: (z) => z.dup > 0,
      lost: (z) => z.flags.some((f) => f.code === 'lost'),
      dupeOrder: (z) => z.flags.some((f) => f.code === 'duplicate'),
      people: (z) => z.r.proof.right && z.r.right?.person,
      months: (z) => z.r.proof.right && z.r.right?.months >= 180 && z.r.right.since,
      monthMissing: (z) => z.r.proof.right && z.r.right?.months >= 180 && !z.r.right.since,
    }[m.id];
  }
  if (!pred) return '';
  let group = rows.filter(pred);
  if (['affected', 'seen', 'people'].includes(m.id))
    group = group.filter((z) => z.r.proof.right && z.r.right?.person);
  if (m.id.startsWith('ticket_')) group = group.filter((z) => z.r.work?.ticket);
  let samples = group.slice(0, 4);
  const path = Object.entries(sourceFlags).filter(([node, src]) => m.src.includes(src));
  const node = (z, n) => {
    let proof = z.r.proof[n],
      v = z.r[n];
    if (n === 'base') v = z.r.checks.length || null;
    return (
      '<span class="trailNode ' +
      (!proof || v == null ? 'nil' : byNode(z, n).length ? 'warned' : '') +
      '">' +
      nodeNames[n] +
      ' <b>' +
      (!proof || v == null ? 'ยังไม่มี' : esc(proof.id)) +
      '</b></span>'
    );
  };
  return `<section class="panel box" id="miniExamples"><div class="between wrap"><h3>ตามกลับถึงรายการ</h3><small>${external ? 'หลักฐานตามชุดนำเข้า' : 'เลขหลักฐานจำลอง'} · แสดง ${samples.length} จาก ${group.length} รายการก่อนรวมหน่วย</small></div>
 ${samples.map((z) => '<div class="exampleRow"><div><button data-examine="' + esc(z.r.id) + '">' + esc(z.r.id) + ' ↗</button><small>' + esc(z.r.right?.period) + '</small></div><div class="sampleTrail">' + path.map(([k]) => node(z, k)).join('') + '</div><div class="obsAmt">' + (m.b === 1 ? (z.money == null ? amtText(z) : sat(z.expected) + ' → ' + sat(z.paid) + '<br><b>' + amtText(z) + '</b>') : m.b === 2 ? esc(z.r.work?.ticket || 'ไม่มีใบงาน') + ' · ' + rowLabel(z) : esc(z.primary?.detail || rowLabel(z))) + '</div></div>').join('') || '<p class="sub">ไม่พบรายการที่เข้าเงื่อนไขในชุดนี้</p>'}
 <small>เลือกเลขรายการเพื่อดูค่าและเวลาจากแต่ละจุด เทียบสิทธิอ้างอิงกับผลที่ส่งมา เก็บรหัสเอกสารไว้แยกจากข้อมูลในจอ</small></section>`;
}

const primaryKey = (z) =>
  z.follow ? 'follow' : !z.primary ? z.phase : /^A[1-7]$/.test(z.primary.code) ? z.primary.code : z.primary.node;
function primaryFactor(z) {
  let f = z.primary;
  if (!f) return z.phase;
  if (f.node === 'base') return f.code;
  if (['person', 'destination', 'identity'].includes(f.code)) return f.node + ' · ผู้รับ';
  if (f.code === 'gap') return f.node + ' · หลักฐาน';
  if (f.node === 'orders' && z.flags.some((a) => a.code === 'duplicate'))
    return z.money !== null && z.money > 0 ? 'orders · ซ้ำและมีเงินเกิน' : 'orders · ตรวจซ้ำ';
  if (f.node === 'bank' && f.code === 'cash' && z.money !== null)
    return z.money < 0 ? 'bank · ขาด' : 'bank · เกิน';
  return f.node + ' · ' + f.code;
}
function factorPoint(i, k) {
  if (k === 'ok') return 'control';
  if (['cutoff', 'dupmonth', 're', 'protect', 'year', 'freeze', 'api', 'employer'].includes(k)) return 'api';
  if (['off', 'version', 'web', 'eligible', 'retry', 'wage', 'receipt', 'zero', 'missingRE'].includes(k))
    return 'web';
  if (['order', 'duplicate', 'twice', 'fullagain', 'resume', 'dest', 'round', 'lost', 'lower'].includes(k))
    return 'orders';
  if (['bank', 'bankplus', 'unknown'].includes(k)) return 'bank';
  if (k === 'callback') return 'ledger';
  return 'plus';
}
const factorLanes = {
  control: 'กรณีควบคุม',
  api: 'ข้อมูลกลาง / API',
  plus: 'SSO Plus',
  web: 'e-Self Service',
  orders: 'คำสั่งและชุดจ่าย',
  bank: 'ผลธนาคาร',
  ledger: 'การลงบัญชี',
};
function chooseFault(i, current) {
  return Object.entries(factorLanes)
    .map(([node, label]) => {
      let ks = choices(i).filter((k) => factorPoint(i, k) === node);
      return ks.length
        ? '<optgroup label="' +
            label +
            '">' +
            options(
              ks.map((k) => [k, faultNames[k]]),
              current
            ) +
            '</optgroup>'
        : '';
    })
    .join('');
}
function profileList(state, i) {
  return options(
    active
      .filter((j) => refs[j][3] === state)
      .map((j) => [j, 'C' + String(j + 1).padStart(2, '0') + ' · ' + refs[j][0]]),
    i
  );
}
function selectState() {
  let k = refs[idx][3];
  $('refStage').innerHTML = options(
    Object.entries(stateAxis).filter(([k]) => k !== 'other'),
    k
  );
  $('case').innerHTML = profileList(k, idx);
  $('axisCue').innerHTML =
    '<b>' +
    stateAxis[k] +
    '</b>　›　' +
    refs[idx][0] +
    '　×　<b>' +
    factorLanes[factorPoint(idx, fault)] +
    '</b>　· ' +
    choices(idx).length +
    ' ทางเลือกที่ใช้กับเงื่อนไขนี้';
}
function groupHeat(rows) {
  let list = Object.keys(stateAxis).filter((k) => rows.some((z) => scenarioIndex(z) === k));
  let cols = Object.keys(stageTags).filter((k) => k !== 'base' && rows.some((z) => primaryKey(z) === k));
  let count = (a, k) => a.filter((z) => primaryKey(z) === k).length;
  let cells = list
    .map((sc) => {
      let group = rows.filter((z) => scenarioIndex(z) === sc);
      return (
        '<tr><th>' +
        stateAxis[sc] +
        '</th>' +
        cols
          .map((k) => {
            let n = count(group, k);
            return (
              '<td>' +
              (n
                ? `<button data-cell="${sc}" data-col="${k}" class="${['pass', 'closed'].includes(k) ? 'cool' : 'hot'}">${n}</button>`
                : '–') +
              '</td>'
            );
          })
          .join('') +
        '<td><b>' +
        group.length +
        '</b></td></tr>'
      );
    })
    .join('');
  let total = sum(cols.map((k) => count(rows, k)));
  return `<p class="sub">แถวใช้สถานะอ้างอิงที่มีหลักฐาน คอลัมน์ใช้จุดหลักที่ควรตามหนึ่งจุดต่อรายการ เลือกตัวเลขเพื่อเปิดหลักฐานและข้อสังเกตร่วม</p>
 <div class="tablebox heat"><table><thead><tr><th>สถานะที่รับรอง</th>${cols.map((k) => '<th>' + stageTags[k] + '</th>').join('')}<th>รวม</th></tr></thead><tbody>${cells}<tr><th>รวม</th>${cols.map((k) => '<td><b>' + count(rows, k) + '</b></td>').join('')}<td><b>${total}</b></td></tr></tbody></table></div>
 <p class="modeHint">${total === rows.length ? 'ตรวจยอดตรง' : 'ต้องทวน'} · รวมทุกช่อง ${total} / ${rows.length} รายการ · จำนวนคนไม่ซ้ำ ${summarize(rows).people} คนที่ระบุได้</p>
 <details class="audit"><summary>วิธีเลือกจุดหลักและป้องกันการนับซ้ำ</summary><p>ต่อวันใช้หนึ่งแถวต่อคน × งวดบำนาญ รวมคำสั่งส่วนเพิ่มไว้ในแถวเดิม หากขาดสิทธิอ้างอิงให้จัดกลุ่ม 00 ตามเลขรายการและไม่นับเป็นคนจนระบุตัวได้</p><p>เรียงความเร่งด่วนจากผิดผู้รับ → คำสั่งซ้ำหรือหาย → สิทธิอ้างอิงขาด → ขาดผลธนาคารที่ต้องมี → ผลตรวจรายงวด A1–A7 → ข้อมูลกลาง → แอป → เว็บ → คำสั่ง → ธนาคาร → บัญชี → งานแก้ไข ถ้ายังไม่มีข้อแตกต่างแต่หลักฐานไม่พอ ให้ติดตามจุดที่ขาด หลักฐานที่เหลือยังคงอยู่ในรายละเอียดและตัวกรองรหัสร่วม</p><p>ถ้ารอผลหรือตีกลับตรงตามสถานะอ้างอิง ให้แยกเป็น “ตรง · ตามผล” ถ้าจอผิดในขณะนั้นให้จัดจุดหลักที่จอและติดตามผลโอนร่วมด้วย จุดหลักใช้จัดคิวงาน ยังต้องสืบสาเหตุจริง ผู้ประกันตนคนเดียวมีหลายงวดได้ ผลรวมช่องจึงเป็นจำนวนรายการ</p><p>${auditList.map((a, n) => auditRef(n) + ' ' + a[0]).join(' · ')}</p></details>`;
}
function legacyKey(i, k) {
  return canonical(i) + '/' + (i === 10 && k === 'employer' ? 'api' : k);
}
function compareCatalog() {
  let fixed = 0;
  let objects = tests.map(([i, k]) => {
    let data = makeCase(i, k, 1, exampleDate);
    let basis = makeCase(i, 'ok', 1, exampleDate);
    if (JSON.stringify([data.right, data.expected]) === JSON.stringify([basis.right, basis.expected])) fixed++;
    delete data.scenario;
    return JSON.stringify(data);
  });
  let unique = new Set(objects).size;
  return `<details class="audit"><summary>ตรวจรายการซ้ำ · ${tests.length} คู่เงื่อนไข · ${unique} ชุดข้อมูลที่ต่างกัน</summary>
 <p>เปรียบเทียบสิทธิอ้างอิงและแผนที่ควรจ่ายก่อนและหลังใส่ปัจจัยทดสอบ คงเดิม ${fixed} / ${tests.length} คู่</p>
 <div class="axisTotals">${Object.entries(factorLanes)
   .map(
     ([node, label]) =>
       '<span>' + label + ' <b>' + tests.filter(([i, k]) => factorPoint(i, k) === node).length + '</b></span>'
   )
   .join('')}</div>
 <p>รุ่นเดิม 235 แถว เมื่อกำหนดบุคคล ลำดับ และวันที่ให้เหมือนกัน แล้วตัดเฉพาะรหัส scenario ออก พบ 17 กลุ่มซ้ำ รวมส่วนเกิน 49 แถว การตรวจนี้วัดความต่างของข้อมูลทดสอบ ไม่ได้พิสูจน์ว่าทุกเหตุรากต่างกัน</p>
 <div class="tablebox"><table class="eTable"><tr><th>กรณีเดิม</th><th>การจัดกลุ่มใหม่</th></tr><tr><td>C07 / C18 / C19 / C22</td><td>สถานะจ่ายเดียวกัน ซ้ำ 16 ชุด ชุดละ 4 แถว จึงรวมแถวทั่วไปไว้ที่ C07 และคงปัจจัยผิดบัญชี รับข้อความซ้ำ กับคำสั่งหายแยกกัน</td></tr>
 <tr><td>C11-employer / C11-api</td><td>ทั้งคู่ได้ยอดจาก API ต่ำกว่าเป้าหมาย 200 บาทเหมือนกัน เก็บ C11-api หากสงสัยข้อมูลนายจ้างตกหล่นให้เทียบ A7 รายงวดตามหลักฐาน</td></tr>
 <tr><td>หนึ่งเหตุปรากฏหลายจอ</td><td>ใช้สถานะอ้างอิง × จุดตามหลักหนึ่งคู่ เก็บผลกระทบอีกทุกช่องไว้ให้ตรวจ โดยไม่บวกจำนวนช่องเป็นคน</td></tr></table></div>
 <p>กรณีควบคุมหมายถึงระบบทำตามสถานะ เช่น รายการตีกลับอาจแสดงถูกต้องและยังต้องรอจัดการ การเลือก A1–A7 เพิ่มเป็นการตรวจร่วม แยกจากจำนวนคู่หลัก</p>
 <button id="aliases">ดาวน์โหลดตารางเทียบ 235 แถวเดิม</button></details>`;
}
function migrateList() {
  let rows = [['รหัสเดิม', 'รหัสปัจจุบัน', 'สถานะต้นทาง', 'กรณีปัจจุบัน', 'จุดทดสอบ', 'เงื่อนไข', 'การเปลี่ยน']];
  for (let i = 0; i < refs.length; i++)
    for (let k of legacyChoices(i)) {
      let [a, b] = legacyKey(i, k).split('/');
      a = +a;
      rows.push([
        testID(i, k),
        testID(a, b),
        stateAxis[refs[a][3]],
        refs[a][0],
        factorLanes[factorPoint(a, b)],
        faultNames[b],
        i !== a ? 'รวมแกนเหตุการณ์ C07' : k !== b ? 'รวมผลที่สังเกตเหมือนกัน' : 'คงรหัส',
      ]);
    }
  return rows;
}

const defaultFault = (i) => (i === 10 ? 'api' : refs[i][5]);
function choices(i) {
  if (moved.includes(i)) return [];
  return [
    ...new Set([
      ...legacyChoices(i).filter((k) => k !== 'employer'),
      ...(i === 6 ? ['identity', 'callback', 'lost'] : []),
    ]),
  ];
}
