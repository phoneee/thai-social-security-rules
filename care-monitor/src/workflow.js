const playbook = {
  base: [
    'ตรวจงวดและแหล่งที่มา',
    'ขอผลทวนจากเงินสมทบและทะเบียน',
    'ออกผลรับรองรุ่นใหม่ถ้าต้องแก้',
    'ตรวจทุกคนที่อ้างฐานชุดนี้',
  ],
  right: [
    'ตรวจรุ่นสิทธิและงวด',
    'ขอคำวินิจฉัยและเวลามีผล',
    'ส่งผลรับรองฉบับที่ตรวจแล้ว',
    'ประเมินคำขอคร่อมวันและยอดจ่ายเดิม',
  ],
  api: [
    'เทียบ API กับผลรับรอง',
    'ขอสัญญาข้อมูลและบันทึกการแปลงค่า',
    'แก้การเลือกรุ่นแล้วส่งข้อมูลซ้ำอย่างปลอดภัย',
    'ตรวจผู้ใช้ทุกช่องทางและรุ่นเดียวกัน',
  ],
  plus: [
    'เทียบภาพแอปกับ API',
    'ขอรุ่นแอป เวลาอ่าน และรหัสเซสชันที่ปกปิดแล้ว',
    'แก้การแสดงผลและล้างข้อมูลเก่าตามรุ่น',
    'ทดสอบซ้ำทั้งแอปเก่า ใหม่ และสลับบัญชี',
  ],
  web: [
    'เทียบหน้าเว็บกับ API',
    'ขอรุ่นหน้าเว็บและหลักฐานฝั่งเบราว์เซอร์',
    'แก้การแปลค่าและการเก็บสถานะ',
    'ทวนเซสชันเดิมและการเข้าซ้ำหลังเปลี่ยนรุ่น',
  ],
  orders: [
    'จับคู่สิทธิกับคำสั่ง',
    'ขอไฟล์ที่ส่งจริง เลขอนุมัติ และยอดสุทธิ',
    'ระงับเฉพาะรายการที่ทำได้ ส่งการเงินอนุมัติส่วนปรับ',
    'ตรวจทั้งชุดจ่ายและผลโอนซ้ำ',
  ],
  bank: [
    'จับคู่เลขคำสั่งกับผลธนาคาร',
    'ถามธนาคารด้วยเลขเดิม ห้ามส่งซ้ำขณะผลยังไม่ชัด',
    'ยืนยันผลก่อนแก้สถานะหรืออนุมัติจ่ายใหม่',
    'เทียบ statement บัญชี และการแจ้งผู้รับ',
  ],
  ledger: [
    'เทียบรายการบัญชีกับธุรกรรม',
    'ขอข้อมูลลงบัญชีและรหัสผลตอบกลับ',
    'กลับรายการทางบัญชีเมื่อได้รับอนุมัติ',
    'ทวนยอดปิดงวดและหลักฐานการโอนจริง',
  ],
  work: [
    'ตรวจงานค้าง',
    'ขอหลักฐานแก้ไขและทดสอบซ้ำ',
    'ให้ผู้รับผิดชอบยืนยันผลอีกครั้ง',
    'ตรวจการแจ้งผู้ได้รับผลกระทบ',
  ],
};
const priority = {
  destination: [
    'กั้นรายการผิดคน',
    'ยืนยันบัญชีปลายทางและผู้มีสิทธิทั้งสองราย',
    'แจ้งการเงินและผู้ดูแลข้อมูลส่วนบุคคล',
    'ตรวจผู้รับผิดรายและผู้ยังไม่ได้รับเงินแยกกัน',
  ],
  person: [
    'จำกัดการเข้าถึงทันที',
    'ตรวจเจ้าของเซสชันและการสลับบัญชี',
    'ประสานผู้ดูแลข้อมูลส่วนบุคคลและเจ้าของช่องทาง',
    'ทวนทุกเซสชันที่อาจเปิดเผยผิดคน',
  ],
  duplicate: [
    'หยุดการส่งซ้ำ',
    'ค้นทุกรหัสของกุญแจจ่ายเดียวกัน',
    'ยืนยันยอดเงินจริงก่อนสร้างรายการปรับ',
    'ทวนทุกครั้งที่มีการส่งซ้ำในชุดเดียวกัน',
  ],
  lost: [
    'หารายการไม่มีคู่',
    'ตรวจคิวตกค้างและเลขโอนเดิม',
    'ให้ผู้อนุมัติตรวจรายการที่ต้องสร้างใหม่',
    'ตรวจซ้ำจากทะเบียนถึงกำหนดทั้งชุด',
  ],
  returned: [
    'แยกผลตีกลับ',
    'ยืนยันเหตุและเงินคืนด้วยเลขเดิม',
    'ตรวจช่องทางรับเงินก่อนอนุมัติส่งใหม่',
    'จับคู่การคืนและผลโอนครั้งใหม่',
  ],
};
function steps(z) {
  let f = z.primary,
    i = cnIdx(z.r.scenario),
    walk = [...(priority[f?.code] || playbook[z.lead])];
  if (!f)
    return [
      'ยืนยันคนและงวด',
      'เทียบผลอ้างอิงกับ API และสองจอ',
      z.r.expected?.length ? 'เทียบคำสั่ง ผลโอน และบัญชี' : 'ตรวจว่าไม่มีคำสั่งเกิน',
      'เก็บหลักฐานและติดตามการเปลี่ยนรุ่น',
    ];
  if (z.lead === 'bank' && f.code === 'pending' && z.r.right?.state === 'ordered')
    walk[0] = 'ยังอยู่ระหว่างรอผลตามขั้นตอน ตรวจวันนัดก่อนยกระดับ';
  if (f.code === 'identity') walk = priority.person;
  if (z.lead === 'base') walk[0] = auditList[+f.code[1] - 1][5];
  if ([3, 20].includes(i) && ['api', 'right'].includes(z.lead))
    walk = [
      'เทียบเลขรับและรุ่นที่ตรึงไว้',
      'ขอประวัติรับเรื่องและวันเริ่มสิทธิ',
      'บันทึกรุ่นแก้แยกจากสำเนาเดิม',
      'ทวนทุกคำขอคร่อมวันตามรุ่นที่รับรอง',
    ];
  if (i === 15 && z.lead === 'api')
    walk = [
      'ตรวจรุ่น RE ที่ใช้จริง',
      'ขอทะเบียน RE และรายชื่อผู้พึ่งพา',
      'เปรียบเทียบผลก่อนและหลัง ยืนยันรุ่นเผยแพร่',
      'ตรวจผู้ใช้ RE ทั้งในคะแนนและช่วงเฉลี่ย',
    ];
  if (z.money !== null && z.money !== 0 && ['orders', 'bank'].includes(z.lead) && f.code !== 'duplicate')
    walk[2] = z.money < 0 ? 'เสนออนุมัติจ่ายเฉพาะส่วนขาด' : 'เปิดรายการเกินให้ผู้มีอำนาจพิจารณา ห้ามหักอัตโนมัติ';
  if (z.lead === 'plus' && z.r.right?.state === 'paid' && z.r.plus?.state === 'ordered' && z.known)
    walk = [
      'เทียบเวลาผลธนาคารกับเวลาจอ',
      'ขอบันทึกรับผล คิวอัปเดต และเวลาอ่านแอป',
      'ส่งสถานะใหม่ด้วยเลขเดิม ห้ามโอนใหม่',
      'ทวนทุกเครื่องที่ยังอ่านสถานะเก่า',
    ];
  return walk;
}
function basis(z) {
  return uniq(z.r.checks.map((q) => q.code)).join(' ') || 'สมมติฐานตรวจข้ามระบบ / ' + z.r.scenario;
}
function rowLabel(z) {
  return phaseText[z.phase];
}
function badge(z) {
  return pill(rowLabel(z), { pass: 'ok', closed: 'info', fix: 'err', wait: 'pending' }[z.phase]);
}
function amtText(z) {
  return z.money != null
    ? z.money
      ? 'จ่าย' + (z.money > 0 ? 'เกิน ' : 'ขาด ') + sat(z.money) + ' บาท'
      : 'ยอดโอนตรง'
    : z.cashPending
      ? 'ยังสรุปยอดโอนไม่ได้'
      : 'ยังไม่มีการโอน';
}
function auditBook(q) {
  let a = auditList[+q.code[1] - 1],
    tests = coreChecks.filter((t) => t[0].startsWith(q.code + '-'));
  return `<details class="audit"><summary>${q.code} · ${a[0]} — เอกสารและสมมติฐาน 3 ทาง</summary><p>รายงานตรวจสอบภายใน ${sourceLinks(a[4])}</p><p>${a[5]} • ลักษณะปัญหาเคยมีรายงาน สาเหตุของรายการนี้ยังต้องพิสูจน์</p>${tests.map((t) => `<p><b>${t[1]}</b>　${t[2]}<br>ขอตรวจ ${t[3]}</p>`).join('')}<p>ผู้ประสานที่เสนอ ${tests[0]?.[4]} · ขอบเขต MA Core หน้า ${tests[0]?.[5]}</p></details>`;
}
const tdLog = (items) =>
  `<div class="tablebox"><table class="eTable"><thead><tr><th>จุดตรวจ</th><th>คาดหวัง</th><th>พบจริงในชุด</th><th>หลักฐาน</th></tr></thead><tbody>${items.map((l) => `<tr class="tr${l.status}"><td>${esc(l.what)}</td><td>${esc(l.expect)}</td><td>${esc(l.actual)}</td><td>${esc(l.ref || 'ดูรหัสจุดตรวจ')}</td></tr>`).join('')}</tbody></table></div>`;
function workflow(z, lab = false) {
  const r = z.r,
    w = r.work,
    [a, b, c, d] = steps(z),
    wait = z.gap.length > 0,
    good = !z.flags.length;
  const safety = uniq(z.flags.map((x) => x.node)).filter((n) => n !== z.lead);
  const routeActions = safety.map(
    (n) => nodeNames[n] + ' · ' + playbook[n][byNode(z, n).some((f) => f.wait) ? 1 : 2]
  );
  let facts = z.flags
    .map((f) => `<li>${pill(nodeNames[f.node], f.wait ? 'pending' : 'err')} ${esc(f.detail)}</li>`)
    .join('');
  const raw = (node) => {
    let val = { right: { right: r.right, expected: r.expected }, base: r.checks }[node] ?? r[node];
    return val == null
      ? ''
      : `<details><summary>ค่าที่นำมาเทียบ</summary><pre>${esc(JSON.stringify(val, null, 2))}</pre></details>`;
  };
  let evidence = Object.keys(nodeNames)
    .map((k) => {
      let p = r.proof[k],
        q = byNode(z, k),
        logs = z.logs.filter((l) => l.node === k);
      let na = (k === 'base' && !r.checks.length) || (k === 'work' && !w);
      return `<details class="point" ${k === z.lead && !na ? 'open' : ''}><summary>${pill(na ? (k === 'base' ? 'ไม่ได้ส่ง' : 'ไม่มีใบงาน') : q.some((f) => !f.wait) ? 'มีข้อสังเกต' : q.length ? 'รอยืนยัน' : logs.some((x) => x.status === 'unknown') ? 'รอเทียบ' : logs.length ? 'ตรง' : 'ยังไม่สรุป', na ? 'info' : q.some((f) => !f.wait) ? 'err' : q.length || !logs.length || logs.some((x) => x.status === 'unknown') ? 'pending' : 'ok')}　<b>${nodeNames[k]}</b> <small>${p && !na ? esc(p.id) + ' · ' + datestr(p.at) + ' ' + timefmt(p.at) + ' · ' + esc(p.build) : '—'}</small></summary>
  ${q.map((f) => '<p>' + esc(f.detail) + '</p>').join('')}${logs.length ? tdLog(logs) : ''}${raw(k)}<p><b>หลักฐานที่ควรตาม</b>　${playbook[k][1]}</p><small>ประสาน ${assigned[k]} · ${playbook[k][3]}</small><br><button class="traceBtn" data-trace-metric="${{ base: 'audit', right: 'stateCount', work: 'open' }[k] || k}" data-trace-source="${sourceFlags[k]}">ตรวจที่มาและหลักฐาน ${sourceFlags[k]} ↗</button></details>`;
    })
    .join('');
  return `<div class="workflow">${caseServiceLink(r)}
 <div class="between wrap"><div><span class="eyebrow">${r.scenario}　${esc(r.id)}　${esc(r.right?.person)}　${esc(r.right?.period)}</span><h2>${scenarioTitle(r)}</h2></div>${badge(z)}</div>
 <div class="flowmeta"><span>${w ? 'เจ้าภาพตามใบงาน' : 'เสนอประสาน'} <b>${assigned[z.owner]}</b></span><span>${w ? esc(w.ticket) + ' · นัด ' + datestr(w.dueAt) + ' ' + timefmt(w.dueAt) : good ? 'ไม่มีงานค้าง' : 'ยังไม่มีเลขงานและวันนัด'}</span>${z.late ? pill('เกินนัด', 'err') : ''}</div>
 <div class="figures"><div>ควรสั่งสุทธิ<b>${sat(z.expected)}</b></div><div>คำสั่งรวม<b>${sat(z.command)}</b></div><div>พบผลสำเร็จ¹<b>${sat(z.paid)}</b></div><div>ผลเทียบเป็นบาท<b>${amtText(z)}</b></div></div><small>¹ ยอดธุรกรรมที่พบหลังตัดข้อความซ้ำ อาจยังไม่ครบหรือผิดผู้รับ</small>
 ${lab ? '' : historyView(z)}${facts ? '<ul class="facts">' + facts + '</ul>' : '<p class="calm">ตรงในขอบเขตที่ส่งตรวจ' + (z.phase === 'closed' ? ' · มีเลขแก้ไขและหลักฐานทดสอบซ้ำ' : '') + '</p>'}
 <h3>เส้นทางจัดการที่เสนอ</h3>
 <div class="branch ${good ? 'good' : wait ? 'await' : 'repair'}">
 <div class="step start"><strong>${a}</strong><br>${good ? b : 'ตรวจคน งวด รุ่น และหลักฐานประกอบ'}</div>
 <div class="forkline"></div><div class="fork">
 <div class="lane okLane"><b>ผลตรง</b>${good ? c : 'ยืนยันยอดและสถานะทุกจุด'}</div>
 <div class="lane waitLane"><b>หลักฐานยังไม่ครบ</b>${good ? 'ระบุข้อมูลที่หายและนัดติดตาม' : b} <small>รับหลักฐานแล้วตรวจซ้ำ ↺</small></div>
 <div class="lane fixLane"><b>ยืนยันว่าต่าง</b>${good ? 'เปิดใบงาน ส่งเจ้าภาพแก้ไข' : c}</div>
 </div><div class="forkline bottom"></div>
 <div class="step end"><strong>${d}</strong><br>${good ? 'ติดตามตามรอบ' : 'ทดสอบซ้ำ → กระทบยอด → แจ้งผล → ยืนยันปิด'}</div></div>
 ${wait ? '<p class="tip">ระหว่างรอ ให้กันความเสียหายเพิ่มเฉพาะรายการที่เกี่ยวข้อง ห้ามปิดเหตุหรือสั่งซ้ำจากการไม่มีผลตอบกลับ</p>' : ''}
 ${routeActions.length ? '<p class="tip"><b>ตรวจคู่ขนาน</b>　' + routeActions.join(' / ') + '</p>' : ''}
 <h3>ตามรอยข้อมูลและหลักฐาน</h3><p class="sub">เปิดแต่ละจุดเพื่อดูค่าที่เทียบและรหัสหลักฐาน เวลาไทย · ${!external ? 'รหัสและข้อมูลสมมติ' : 'รหัสจากชุดนำเข้า ต้องตรวจเอกสารต้นฉบับในระบบที่ได้รับสิทธิ'}</p>
 ${evidence}${r.checks.map(auditBook).join('')}
 <p class="footnote">${r.checks.length ? 'ตรวจเฉพาะตัวชี้วัดรายงวดที่ส่งมา' : 'ไม่มีผลตรวจ A1–A7 ในรายการนี้ จึงยังสรุปฐานรายงวดไม่ได้'} · ผลต่างบอกตำแหน่งตรวจ ไม่ยืนยันผู้ก่อเหตุ</p>
 </div>`;
}
let auditPick = new Set(init.audit || []),
  labState = String(idx);
function renderLab() {
  let v = makeCase(idx, fault, 1, idx === 25 ? '2028-09-03' : exampleDate);
  if (labState !== String(idx)) {
    auditPick.clear();
    labState = String(idx);
  }
  for (let n of auditPick) addAudit(v, n, true);
  const z = evaluate(v, cutTime(idx === 25 ? '2028-09-03' : exampleDate));
  $('joint').innerHTML = auditPick.size
    ? '<p class="notice"><b>ต้องตรวจฐานรายงวดเพิ่ม ' +
      auditPick.size +
      ' จุด</b>　' +
      [...auditPick].map((n) => auditRef(n) + ' ' + auditList[n][0]).join(' · ') +
      '　ผลตรวจหน้าจอและการจ่ายที่แสดงด้านล่างเทียบกับสิทธิรุ่นปัจจุบันเท่านั้น</p>'
    : '';
  $('normal').textContent = auditPick.size
    ? 'ดูผลปกติทุกจุด'
    : fault === 'ok'
      ? 'จำลองข้อผิดพลาด'
      : 'ดูผลที่ถูกต้อง';
  $('labflow').innerHTML =
    `<div class="between wrap"><h2>สถานการณ์ × ปัจจัยเสี่ยง</h2><button id="clearChecks">ล้างปัจจัยร่วม</button></div><p class="sub">เลือกได้หลายข้อเพื่อจำลองผลตรวจรายงวดที่ต่างจากหลักฐานต้นทาง แผนภาพจะเปลี่ยนตามสิ่งที่ตรวจพบ ยอดรับรองและสองจอด้านบนคงเดิมจนกว่าจะวินิจฉัยใหม่</p>
 <div class="auditPick">${auditList.map((a, n) => `<button data-aud="${n}" aria-pressed="${auditPick.has(n)}" class="${auditPick.has(n) ? 'on' : ''}">${auditRef(n)}　${a[0]}</button>`).join('')}</div>${auditPick.size ? '<p class="tip">สมมติให้มีประวัติตามที่เลือกในงวดก่อนหน้า เช่น A3 ต้องมีการส่ง ม.39 ในงวดนั้น หากไม่มีหลักฐานว่าปัจจัยนี้ใช้กับผู้รับรายนี้ ให้แยกเป็นเรื่องตรวจเพิ่ม</p>' : ''}${workflow(z, true)}`;
}
$('labflow').onclick = (e) => {
  if (e.target.id === 'clearChecks') {
    auditPick.clear();
    renderLab();
  } else if (e.target.dataset.aud != null) {
    let n = +e.target.dataset.aud;
    if (auditPick.has(n)) auditPick.delete(n);
    else auditPick.add(n);
    renderLab();
  }
};
function extraLabels(d) {
  const msg = {
    3: 'รับเรื่อง ก.ย. 70 · ตรวจสิทธิแยกตามงวด',
    8: 'ยอดคงไว้ 3,500 บาท · ผลใหม่ 3,200 บาท',
    9: 'ม.33 / 39 เดือนเดียว · นับครั้งเดียว',
    10: 'ยืนยันฐานจากสองนายจ้าง',
    11: 'ใช้ประวัติถึงงวดสุดท้ายที่ยืนยัน',
    12: 'จ่ายเดิม 3,000 + ปรับ 200 บาท',
    15: 'แก้ค่าจ้างอ้างอิง มิ.ย. 69',
    16: 'ปรับฐานค่าจ้าง ม.ค. 69',
    19: 'คำขอทบทวน · ติดตามด้วยเลขรับ',
    20: 'รับเรื่อง 31 ส.ค. 70 เวลา 23.58 น.',
    23: 'ยังไม่มีข้อมูลอ้างอิงครบ',
    25: 'สิทธิปีที่ 2 ของการเปลี่ยนผ่าน',
  };
  return `<p class="labelNote">${d.state === 'saved' ? 'แอปรุ่นเดิม' : (msg[idx] ? msg[idx] + '<br>' : '') + 'ข้อมูล ณ ' + (idx === 25 ? '3 ก.ย. 71' : '3 ก.ย. 70') + ' · ' + ([3, 20].includes(idx) ? 'กฎเดิม' : idx === 25 ? (d.source === 'Y1' ? 'CARE ปี 1' : 'CARE ปี 2') : 'CARE ปี 1')}</p>`;
}
