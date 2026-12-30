const contract = `CARE Monitor • ข้อเสนอชุดข้อมูล care-monitor/1
ใช้สำหรับอ่านอย่างเดียว หนึ่งแถวต่อผู้ประกันตนหนึ่งงวดบำนาญ ณ เวลาตัด แปลงจากแหล่งที่ได้รับอนุญาตด้วยระบบภายในสำนักงาน ห้ามส่งเลขประจำตัว ชื่อ บัญชีจริง access token หรือภาพหน้าจอเข้าเครื่องมือนี้ ใช้รหัสแทนต่อเนื่องข้ามระบบ เฉพาะผู้ได้รับอนุญาตจึงตามรหัสหลักฐานที่ต้นทางได้ ตรวจชุดข้อมูลก่อนนำเข้าเสมอ

GET /api/care/monitor?date=YYYY-MM-DD
ต้นทางเดียวกับหน้า HTML บน HTTPS ที่มีการเข้าสู่ระบบและตรวจสิทธิอ่านด้วย session แล้ว หรือ localhost สำหรับทดสอบ ตอบ application/json เฉพาะหนึ่งวัน ห้าม redirect ส่ง Cache-Control: no-store ควรกำหนดสิทธิ์รายบทบาท บันทึกการอ่าน และจำกัดขอบเขตที่ชั้นบริการ ไม่ต่อฐานข้อมูลด้วยรหัสผ่านใน HTML
ไฟล์ JSON นำเข้าได้ 1–31 วัน วันละชุด รวมไม่เกิน 10,000 แถวและ 25 MiB หากเกินให้แยกขอบเขตโดยมีทะเบียนจำนวนครบถ้วน หรือคำนวณมุมมองรวมที่ฝั่งเซิร์ฟเวอร์ ห้ามใช้ผลตัวอย่างแทนยอดทั้งระบบ

โครงสร้างและความหมาย
schema = care-monitor/1, nature = demo | uat | operational ตามที่ผู้จัดชุดระบุ ไม่ใช่การรับรองแหล่งข้อมูล
days[] = {date, asOf, batch, total, records[]} วัน ค.ศ. YYYY-MM-DD, เวลา ISO 8601 +07:00, รหัสชุด, จำนวนคน-งวดที่ต้องมีทั้งหมดในขอบเขต และรายการที่ส่งจริง ห้ามรวม snapshot หลายวันเข้าด้วยกัน
ทุก id ใช้รหัสแทน A-Z a-z นำหน้า ตามด้วยอักษร ตัวเลข จุด ขีดล่าง ขีดกลาง หรือ : รวมไม่เกิน 64 ตัว ไม่มีเลข 13 หลักติดกัน รหัสคนต้องเหมือนกันทุกจุดในขอบเขต
records[] = {id,scenario,right,api,plus,web,expected,orders,bank,ledger,checks,proof,work}
scenario อ้าง 24 ตัวอย่างตามตารางด้านล่าง รุ่นเก่าที่ใช้ C18, C19, C22 อ่านเป็น C07 ใช้ C00 สำหรับรายการนอกแบบ จัดตามบริบทประวัติผู้ประกันตน อย่าใช้เป็นคำตัดสินความผิด
right คือผลคาดหมายของบริการที่ผู้รับผิดชอบยืนยัน ณ เวลาตัด รวมผลสิทธิและสถานะรับรองจากแหล่งอิสระ แยกจากข้อมูลที่ตรวจ ห้ามคัดลอกจากผล API หรือจอที่กำลังทดสอบ ถ้าไม่มีใช้ null
right, api, plus, web ใช้ {person,period,version,source,months,pending,state,kind,amountSat,floorSat,since,rule,reason} โดย right บังคับทุกช่องและอาจมี locked:true เมื่อห้ามเปิดข้อมูล จอถูกปิดส่ง {kind:"locked",person} จอที่มีความผิดพลาดจริงส่ง {error:"UNAVAILABLE"|"TIMEOUT"|"DENIED"} ขาดการสังเกตใช้ null
period และ since เป็น YYYY-MM ของงวดสิทธิและเดือนที่ครบ 180 งวด since อาจ null, source เป็นรหัสรุ่นฐานหรือหลักฐานเฉพาะกรณีหรือ null, version ผลสิทธิ, rule รุ่นกฎ, reason รหัสความหมายที่แสดง, months และ pending เป็นจำนวนเดือนที่ยืนยันและรอยืนยัน ตัวเงินทั้งหมดเป็นจำนวนเต็มสตางค์เท่านั้น amountSat และ floorSat ใช้ null เมื่อไม่มีหรือไม่เกี่ยวข้อง ศูนย์เป็นค่าที่วัดได้จริง
kind = ${Object.entries(typeMap)
  .map((x) => x.join(' '))
  .join(' / ')}
state = ${Object.entries(states)
  .map((x) => x.join(' '))
  .join(' / ')}
plus และ web ใช้เหตุการณ์แสดงผลที่ตรวจสอบได้หรือผลทดสอบ UI ผูกคน งวด เวอร์ชัน เวลาเดียวกัน เก็บเลขอ้างอิงภาพที่ปิดข้อมูลแล้วและรุ่นซอฟต์แวร์ ถ้าไม่มีหลักฐานห้ามสร้างจาก API หากทดสอบหลายรุ่นให้เลือกหนึ่งรุ่นต่อช่องทางต่อชุด

สำหรับสถานะ ordered, paid, returned ส่ง right.amountSat เป็นยอดรับรองสุทธิที่ใช้เทียบในงวดเดียวกับแผน หากแยกยอดก่อนและหลังหักไม่ได้ให้ชะลอการสรุปเงิน ส่ง expected เป็น null
expected = [ยอดสตางค์ที่อนุมัติสุทธิรายคำสั่งซึ่งถึงรอบนี้] รวมงวดเดิมและรายการปรับที่ยังมีผลโดยไม่ซ้ำ เช่น [300000,20000] รวม 3,200 บาท ไม่มีคำสั่งที่ควรเกิดให้ใช้ [] ขาดหลักฐานใช้ null ห้ามใช้ยอดประมาณการแทนยอดสุทธิ
orders[] = {id,key,person,period,amountSat} รหัสคำสั่งไม่ซ้ำ key เป็นกุญแจธุรกิจที่ใช้แยกการจ่ายเพิ่มจากการส่งซ้ำ ผูกผู้รับที่ตรวจสอบบัญชีแล้วกับรหัสคน
bank[] = {tx,order,person,amountSat,state} รหัสธุรกรรมจริง เลขคำสั่ง ผู้รับที่ยืนยันแยกจากแผนจ่าย ยอด และ success | returned | pending ส่งผลล่าสุดต่อธุรกรรม ณ เวลาตัด เก็บข้อความซ้ำได้เมื่อ tx เดียวกัน ห้ามทับประวัติเดิมในระบบต้นทาง
ledger = {count,amountSat} ยอดที่ลงบัญชีเงินจริงสุทธิและจำนวนการบันทึกสำหรับรายการนี้ หากมีรายการย้อนกลับที่ยังสรุปไม่ได้หรือข้อมูลหายให้ส่ง null รอการตรวจ ห้ามตีความเป็น 0
ตรวจความครบสองทิศทางจากรายชื่อสิทธิและจากรายการโอน ทำ full outer join ที่บริการกลางก่อนส่ง รายการไม่มีผลสิทธิคู่กันให้ส่ง right:null และ expected:null ในแถวที่มี id แยก เมื่อเงินคืนหรือโอนซ้ำยังไม่ยุติ ส่งสถานะ returned หรือ pending และตามรอยแยก ห้ามนำไปหักกลบยอดปิด
checks[] = {code,month,expected,actual,ref,observed} ตัวชี้วัดรายงวด A1–A7 รวมหลักฐานย่อยก่อนให้เหลือหนึ่งแถวต่อรหัสและเดือน จากการเทียบแหล่งอิสระ ref และ observed เป็นรหัสเอกสารสองฝั่ง ค่าไม่มีหลักฐานส่ง null, [] คือไม่ได้ส่งจุดตรวจ ห้ามแปลว่าผ่าน
${auditList.map((a, n) => auditRef(n) + ' ' + a[1]).join('\n')}
proof = แผนที่จากชื่อจุดตรวจไป {id,at,build} เลขอ้างอิง เวลาอ่าน ชื่อรุ่นของหลักฐาน ขาดหลักฐานให้เว้น key นั้น
${Object.entries(nodeNames)
  .map((x) => x.join(' '))
  .join(' / ')}
work = null หรือ {ticket,owner,openedAt,dueAt,fixed?,verified?,closedAt?} เจ้าภาพใช้รหัสจุดตรวจใน proof ระบุเลขเอกสารแก้กับผลทดสอบแยกกันและเวลาปิดเทียบกับหลักฐาน work ที่ส่งมา ใบงานที่มีเพียงคำแจ้งปิดและไม่มีผลตรวจอิสระยังไม่ถือว่าปิดในแบบจำลอง

${active.map((i) => cn(i) + ' ' + refs[i][0]).join('\n')}
ตัวอย่างกรณีเดียวจากข้อมูลจำลอง
${JSON.stringify(makeCase(6, 'order', 1, exampleDate), null, 2)}`;
function downloadText(name, body, mime) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([body], { type: mime }));
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}
function stopAuto() {
  if (refreshJob) clearInterval(refreshJob);
  refreshJob = null;
  seq++;
  if (inFlight) inFlight.abort();
  inFlight = null;
}
function integrate(data, via, ts, auto = false) {
  let old = imported;
  const checked = validatePack(data);
  if (via === 'API' && (checked.days.length !== 1 || checked.days[0].date !== apiDay))
    throw new Error('วันที่ตอบกลับไม่ตรงวันร้องขอ');
  if (auto && (!old || old.nature !== checked.nature || checked.days[0].asOf < old.days[0].asOf))
    throw new Error('ชนิดชุดเปลี่ยนหรือเวลาย้อนกลับ');
  imported = checked;
  external = true;
  origin = via;
  lastRead = 'อ่านเมื่อ ' + timefmt(ts) + ' น.';
  stale = '';
  dayNo = checked.days.length - 1;
  if (!auto) {
    resetFilters();
    show('daily');
  } else {
    if (tab === 'daily') {
      let openNodes = Array.from(document.querySelectorAll('#selItem .point')).map((n) => n.open);
      daily();
      if (chosen && old)
        document.querySelectorAll('#selItem .point').forEach((el, i) => (el.open = !!openNodes[i]));
    } else if (tab === 'review') reviewUI();
    else if (tab === 'lineage') tracePage();
    else if (tab === 'connect') connectUI();
    setNav(tab);
  }
}
function warn(msg) {
  stale = msg;
  if ($('loadNote')) $('loadNote').textContent = msg;
  setNav(tab);
  if (tab === 'daily') daily();
}
async function readRemote(auto = false) {
  if (inFlight) return;
  if (!auto) {
    stopAuto();
    apiDay = $('reqDate').value;
  }
  if (!dateGood(apiDay)) {
    warn('เลือกวันที่ก่อน');
    return;
  }
  if (
    location.protocol !== 'https:' &&
    !(location.protocol === 'http:' && ['localhost', '127.0.0.1', '[::1]'].includes(location.hostname))
  ) {
    warn(
      'การเรียก API ต้องเปิดหน้านี้ผ่านระบบ HTTPS ของสำนักงาน หรือ localhost สำหรับทดสอบ ในไฟล์ออฟไลน์ให้นำเข้า JSON'
    );
    return;
  }
  const turn = ++seq,
    controller = (inFlight = new AbortController()),
    timeout = setTimeout(() => controller.abort(), 15000);
  if ($('loadNote')) $('loadNote').textContent = 'กำลังอ่านข้อมูล…';
  try {
    const resp = await fetch('/api/care/monitor?date=' + apiDay, {
      credentials: 'same-origin',
      cache: 'no-store',
      redirect: 'error',
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    });
    if (turn !== seq) return;
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    if (!/^application\/json\b/i.test(resp.headers.get('content-type') || ''))
      throw new Error('ชนิดข้อมูลต้องเป็น JSON');
    if (Number(resp.headers.get('content-length')) > limitBytes) throw new Error('เกิน 25 MiB');
    const data = await resp.blob();
    if (data.size > limitBytes) throw new Error('เกิน 25 MiB');
    const json = JSON.parse(await data.text());
    if (turn !== seq) return;
    integrate(json, 'API', new Date(), auto);
  } catch (e) {
    if (turn === seq)
      warn(
        'อ่านไม่สำเร็จ · ' +
          (e instanceof SyntaxError
            ? 'รูปแบบ JSON ไม่ถูกต้อง'
            : e.name === 'AbortError'
              ? 'หมดเวลา'
              : e instanceof TypeError
                ? 'ติดต่อบริการไม่ได้'
                : e.message)
      );
  } finally {
    clearTimeout(timeout);
    if (turn === seq) inFlight = null;
  }
}
function connectUI() {
  let today = new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 10);
  $('connect').innerHTML = `<section class="panel box">
 <h2>นำเข้าชุดตรวจที่ปิดข้อมูลระบุตัวบุคคลแล้ว</h2><p>หน้าเดียวกันใช้กติกาเทียบข้อมูลชุดเดียวกันทั้งในโหมดจำลองและโหมดติดตาม ไม่มีการส่งข้อมูลนำเข้าไปยังภายนอก ไม่มีการเขียนกลับ และไม่บันทึกไฟล์นำเข้าลงสำเนาที่แชร์</p>
 <p class="notice">ยังไม่มีการยืนยันจุดเชื่อมต่อจริงของ สปส. ชุดนำเข้าต้องผ่านการตรวจแหล่งที่มาและสิทธิการเข้าถึงจากสำนักงาน ห้ามใส่ชื่อ เลขบัตร เลขบัญชี หรือรหัสผ่าน</p>
 <div class="duo"><div class="scene"><h3>1　อ่านไฟล์ในเครื่อง</h3><p>ใช้ไฟล์ JSON ที่สร้างตามข้อตกลงด้านล่าง ดาวน์โหลดตัวอย่างเพื่อทดลองขั้นตอนนำเข้าได้</p>
 <input id="jsonFile" type="file" accept=".json,application/json"><p>สูงสุด 25 MiB · 10,000 แถว · 31 วัน</p>
 <button data-io="sample">ดาวน์โหลดตัวอย่าง JSON</button></div>
 <div class="scene"><h3>2　อ่านจากระบบภายใน</h3><p>เมื่อวางหน้านี้บนระบบเดียวกับบริการที่ได้รับอนุญาตแล้ว ให้เลือกวันที่เพื่ออ่านผล</p><code>GET /api/care/monitor?date=YYYY-MM-DD</code>
 <p><input id="reqDate" type="date" aria-label="วันที่ขอ" value="${apiDay || today}"> <button class="primary" data-io="read">อ่านจาก API</button></p>
 ${external && origin === 'API' ? '<button data-io="auto">' + (refreshJob ? 'หยุดติดตามอัตโนมัติ' : 'ติดตามวันเดิมทุก 60 วินาที') + '</button>' : ''}<p>การเปิดจากไฟล์โดยตรงรองรับการนำเข้า JSON</p></div></div>
 <p id="loadNote" role="status" class="modeHint">${stale ? esc(stale) : imported ? 'มีชุดนำเข้าแล้ว · ' + origin + ' · ' + imported.nature + ' · ' + lastRead : 'ยังไม่มีชุดนำเข้า'}</p>
 <div class="miniLine">${imported ? '<button data-io="use">ดูผลจากชุดนำเข้า</button><button data-io="drop">ล้างชุดนำเข้า</button>' : ''}<button data-io="contract">ดาวน์โหลดข้อตกลงข้อมูล</button></div>
 <details class="audit"><summary>ดูโครงสร้างข้อมูล กติกา และตัวอย่างสำหรับทีมพัฒนา</summary><pre>${esc(contract)}</pre></details></section>
 <section class="panel box"><h2>สิ่งที่สำนักงานต้องจัดเตรียมก่อนใช้งานจริง</h2><div class="proof"><div><b>สิทธิประโยชน์และเงินสมทบ</b>ผลรับรองแยกรุ่น ค่าอ้างอิงรายงวด ฐานก่อนและหลังแก้ หลักฐานที่มาของผลคาดหมาย</div><div><b>ระบบกลางและเจ้าของช่องทาง</b>รหัสร่วมข้ามระบบ รุ่นและเวลาตัด รวมผลแสดงจริงจากแต่ละช่องทาง เก็บเอกสารต้นฉบับในระบบจำกัดสิทธิ</div><div><b>การเงินและผู้รับผิดชอบเหตุ</b>คำสั่ง ผลธนาคาร บัญชี ข้อมูลใบงานและวันนัดแก้ ทวนจำนวนต้นทางก่อนปิดงวด</div></div><p class="footnote">กรณีมีผู้ใช้จำนวนมาก ให้ระบบต้นทางทำการจับคู่ ตรวจรายประชากรเต็มชุด และให้บริการข้อมูลตามสิทธิ การนำเข้าเฉพาะชุดย่อยยังไม่ใช่การตรวจทั้งฐานของสำนักงาน</p></section>`;
}
$('connect').onclick = (e) => {
  let cmd = e.target.dataset.io;
  if (cmd === 'sample') downloadText('CARE-demo.json', JSON.stringify(sample, null, 2), 'application/json');
  if (cmd === 'contract') downloadText('CARE-monitor-contract.txt', contract, 'text/plain;charset=utf-8');
  if (cmd === 'drop') {
    stopAuto();
    imported = cacheDay = rowsMemo = null;
    stale = origin = lastRead = apiDay = '';
    $('review').replaceChildren();
    $('daily').replaceChildren();
    switchData(false);
    connectUI();
  }
  if (cmd === 'use') {
    if (external) show('daily');
    else switchData(true);
  }
  if (cmd === 'read') readRemote();
  if (cmd === 'auto') {
    if (refreshJob) stopAuto();
    else refreshJob = setInterval(() => readRemote(true), 60000);
    connectUI();
  }
};
$('connect').onchange = async (e) => {
  if (e.target.id !== 'jsonFile') return;
  let f = e.target.files[0];
  if (!f) return;
  stopAuto();
  let turn = seq;
  try {
    if (f.size > limitBytes) throw new Error('เกิน 25 MiB');
    let str = await f.text();
    if (turn !== seq) return;
    integrate(JSON.parse(str.replace(/^\ufeff/, '')), 'JSON', new Date());
  } catch (err) {
    if (turn === seq)
      warn('นำเข้าไม่ได้ · ' + (err instanceof SyntaxError ? 'รูปแบบ JSON ไม่ถูกต้อง' : err.message));
  } finally {
    e.target.value = '';
  }
};
