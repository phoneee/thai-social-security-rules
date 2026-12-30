const uiAudit = [
  [
    ['kind', 'months', 'pending'],
    'ตัวอย่างรองรับ',
    'C01–02 เปลี่ยนยอดหลักเมื่อยืนยันครบ และยังแยกงวดรอ',
    'ขอผลก่อนและหลังยืนยันงวดบนเครื่องจริง รวมแอปเก่าที่ยังเปิดได้',
  ],
  [
    ['kind', 'amountSat', 'floorSat', 'state'],
    'ตัวอย่างรองรับ',
    'แยกขั้นต่ำแบบมีเงื่อนไข ประมาณการ และยอดอนุมัติ',
    'ยืนยันถ้อยคำและหน่วยรายเดือน ทดสอบยอดว่างและทดสอบว่าไม่มีปุ่มรับเงินก่อนอนุมัติ',
  ],
  [
    ['since', 'reason', 'state'],
    'บางส่วน',
    'มีตัวอย่างเดือนที่ครบและเหตุที่รอในกรณี 180 เดือน',
    'ยังต้องเทียบวันที่จริงจากทะเบียนและเดือน 180 ย้อนหลังของคนที่ส่งเกินแล้ว',
  ],
  [
    [],
    'ต้องมีหลักฐานเพิ่ม',
    'มีเพียงรหัส RE และกรณีผลต่าง ยังไม่มีรายการคะแนนครบทุกเดือน',
    'ขอภาพรายละเอียดรายงวดพร้อมฐานที่ใช้ รุ่นประกาศ เงื่อนไขเพดาน และการแบ่งหน้า',
  ],
  [
    [],
    'บางส่วน',
    'แสดงกรณีคงยอดเดิม ยังไม่มีตารางทุกสูตรสำหรับผู้เกิดสิทธิใหม่',
    'ขอตารางก่อน–หลังรอยต่อทุกปี พร้อมเหตุผลเลือกผลที่รับรอง',
  ],
  [
    [],
    'บางส่วน',
    'ตรวจกรณีเปลี่ยนสถานะได้ ยังไม่ได้ทดลองทุกทางเลือกอนาคต',
    'ขอหลักฐานแยกข้อมูลจำลองจากข้อมูลที่เขียนกลับจริง ตรวจหยุดส่งและย้ายมาตรา',
  ],
  [
    ['pending', 'amountSat', 'reason'],
    'บางส่วน',
    'จำลองการรอยืนยันและ RE ขาด แยกค่าว่างกับยอดศูนย์',
    'ขอรหัสเหตุ ช่องทางช่วยเหลือ และภาพจอหลังแก้ฐาน',
  ],
  [
    ['version', 'rule', 'source', 'period'],
    'บางส่วน',
    'ต้นแบบมีวันที่ รุ่นผล และตัวอย่างรุ่นกฎ',
    'ขอเวลา as-of ของข้อมูลจริงแยกจากเวลาเปิดจอและรุ่น RE รายงวด',
  ],
  [
    [
      'person',
      'period',
      'version',
      'kind',
      'amountSat',
      'state',
      'months',
      'pending',
      'source',
      'floorSat',
      'since',
      'rule',
      'reason',
    ],
    'บางส่วน',
    'เทียบผลรับรอง API สองจอ คำสั่ง และธนาคาร',
    'ยังต้องตรวจภาพรุ่นเก่า ทางรัฐเมื่อเปิดบริการ จอเจ้าหน้าที่ และรายงานกระทบยอดทั้งชุด',
  ],
  [
    [],
    'ต้องมีหลักฐานเพิ่ม',
    'มีเลขรับทบทวนตัวอย่าง แต่ยังไม่มีไฟล์ใบรับที่อนุญาตเป็นรายบุคคล',
    'ขอการทดสอบสิทธิดาวน์โหลด เลขรับ การติดตาม และช่องทางอุทธรณ์',
  ],
];
function uiStat(rows, no, ch) {
  let keys = uiAudit[no][0];
  if (!keys.length) return { text: 'ต้องทดสอบแยก', cls: 'info' };
  let applies = rows.filter((z) => ids[canonical(cnIdx(z.r.scenario))]?.includes(no + 1) || no === 8),
    good = 0,
    bad = 0,
    missing = 0;
  for (const { r } of applies) {
    let need = no === 8 ? [ch, 'api'] : [ch];
    if (!r.right || !r.proof.right || need.some((n) => !r.proof[n] || !r[n])) {
      missing++;
      continue;
    }
    let state = 'good';
    for (let n of need) {
      let fields = r.right.locked && n !== 'api' ? ['person', 'kind'] : keys;
      if (r[n].error) {
        state = 'bad';
        break;
      }
      if (fields.some((k) => !(k in r[n]))) {
        state = 'missing';
        continue;
      }
      if (
        fields.some((k) => r[n][k] !== (k === 'kind' && r.right.locked && n !== 'api' ? 'locked' : r.right[k])) ||
        (r.right.locked && n !== 'api' && Object.keys(r[n]).length > 2)
      ) {
        state = 'bad';
        break;
      }
      if (no === 2 && r.right.months >= 180 && !r.right.since) state = 'missing';
    }
    if (state === 'good') good++;
    else if (state === 'bad') bad++;
    else missing++;
  }
  return {
    text: applies.length ? good + ' / ' + bad + ' / ' + missing : 'ไม่มีกรณี',
    cls: bad ? 'err' : missing ? 'pending' : applies.length ? 'ok' : 'info',
  };
}
function reviewUI() {
  let rows = getRows();
  $('review').innerHTML =
    `<section class="panel box"><div class="between wrap"><h2>ความสอดคล้องกับกรอบ UI 10 ข้อ</h2>${daySelect()}</div>
 <p>ร่าง TOR CARE ข้อ 5.4 กำหนดให้เตรียมผลคาดหมาย เกณฑ์ผ่าน และหลักฐาน โดยสำนักงานเห็นชอบ ข้อ 6.1.2 กล่าวถึงการเชื่อม SSO Plus และ e-Self Service รวมถึงช่องทางภายนอก รูปแบบหัวบัตรและถ้อยคำในต้นแบบเป็นข้อเสนอที่ยังต้องรับรอง</p>
 <p class="tip"><b>ข้อประเมินสำหรับอนุไอที</b>　ข้อ 6.4 แยกสิทธิสะสมถึงปัจจุบันออกจากการคาดการณ์ ข้อ 6.2.6 กล่าวถึงการเทียบขั้นต่ำและการปรับเงื่อนไข จึงมีเหตุผลรองรับการแยกยอดบนจอ แต่ยังต้องให้ฝ่ายสิทธิฯ รับรองถ้อยคำ ลำดับที่แสดง และจังหวะเปลี่ยนหัวบัตรเมื่อครบ 180 เดือน ส่วนข้อ 6.2.5 และ 6.3 รองรับประวัติ RE และรายงานเปรียบเทียบ ยังสรุปไม่ได้ว่าต้องเปิดรายละเอียดทั้งหมดนี้แก่ประชาชนบนทุกช่องทาง</p>
 <div class="proof"><div><b>เกณฑ์อ้างอิง</b>เอกสารและผลสิทธิที่ผู้มีอำนาจรับรอง</div><div><b>สเปกที่เสนอ</b>10 ข้อจากตารางวิเคราะห์โครงการ ใช้ชี้ช่องว่างการทดสอบ</div><div><b>สิ่งที่เห็นบนเครื่องจริง</b>ต้องมีภาพหรือผล UI test เทียบรุ่นแอป เว็บ และข้อมูล ณ จุดตัดเดียวกัน</div></div>
 <p class="modeHint">แต่ละช่องอ่านเป็น ตรง / ต่าง / ขาดหลักฐาน · นับเฉพาะรายการที่เข้าเกณฑ์</p><p class="sub">${external ? 'ผลจากฟิลด์ที่นำเข้า ไม่ได้ยืนยันเนื้อหาของไฟล์หลักฐาน' : 'ผลจากข้อมูลจำลองรายวัน ไม่ใช่การทดสอบระบบ สปส.'} • UI-09 เทียบจอและ API กับชุดรับรอง ส่วนการเงินดูแยกในภาพรวมรายวัน</p>
 <div class="tablebox"><table class="eTable specTable"><thead><tr><th>ข้อกำหนดที่เสนอ</th><th>ต้นแบบ</th><th>SSO Plus</th><th>e-Self</th><th>ช่องว่างและหลักฐานที่ต้องขอ</th></tr></thead><tbody>
 ${crosswalk
   .map(([id, t, care, core, plus, web, _, sign, criteria], i) => {
     let [keys, assessment, comment, gap] = uiAudit[i];
     return `<tr><td><b>${id}</b><br>${t}</td><td>${assessment}<br><small>${comment}</small></td>${['plus', 'web']
       .map((n) => {
         let x = uiStat(rows, i, n);
         return '<td>' + pill(x.text, x.cls) + '</td>';
       })
       .join(
         ''
       )}<td>${gap}<details><summary>ดูเกณฑ์และที่มา</summary><button class="traceBtn" data-trace-metric="${id}">ดูที่มาของ ${id} ↗</button><p>${criteria}</p><p><b>เทียบข้อมูล</b>　${keys.map((s) => fieldName[s]).join(' · ') || 'ต้องใช้ชุดทดสอบเฉพาะ'}</p><p><b>ผู้รับรองที่เสนอ</b>　${sign}</p><p>การตีความขอบเขตงานเดิมเพื่อหารือ</p><p>CARE　${care}<br>Core　${core}<br>SSO Plus　${plus}<br>e-Self　${web}</p>${external ? '' : '<button data-spec="' + id + '">ดูกรณีจำลองที่เกี่ยวข้อง</button>'}</details></td></tr>`;
   })
   .join('')}</tbody></table></div>
 <p class="footnote">การเทียบค่าที่ตรงยังไม่ยืนยันข้อความ สี ลำดับสายตา หน่วยต่อเดือน การเข้าถึง และพฤติกรรมเมื่อไม่มีเครือข่าย ควรเก็บภาพที่ปกปิดข้อมูลแล้ว พร้อมรุ่นและรหัสอ้างอิงร่วมกับผล API ในแต่ละรอบ UAT</p></section>
 <section class="panel box"><h2>หลักฐานสำหรับออกแบบการตรวจ</h2>
 <p>ขอบเขตการเชื่อมและตรวจรับ　<a target="_blank" rel="noopener" href="https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/40eb325c852460e101f6244ce041de73.pdf#page=8">ร่าง CARE หน้า 8–11 ↗</a>　<a target="_blank" rel="noopener" href="https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/fce06593a1c16ded44546786fc4a4c98.pdf#page=78">MA Core หน้า 78 ↗</a>　<a target="_blank" rel="noopener" href="https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/d87165e68c5370049b6afed923f2ef42.pdf#page=8">งานแจ้งเหตุชราภาพ หน้า 8 ↗</a></p>
 <p>แบบเดิม　<a href="https://play.google.com/store/apps/details?id=com.sso.ssoplus&amp;hl=th" target="_blank" rel="noopener">ภาพใน Google Play ↗</a>　<a href="https://eself.sso.go.th/assets/File/SSOeSelfUserManual.pdf#page=144" target="_blank" rel="noopener">คู่มือภาพที่ 37 หน้า 144 ↗</a>　<a href="https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/97eba7219a49cc98216719f09dc70d87.pdf" target="_blank" rel="noopener">MA Plus ปี 2568 ↗</a>　<a href="https://www.sso.go.th/wpr/assets/upload/files_storage/sso_th/9c9a178e6fd04e7ab1a9e37fb1234af9.pdf" target="_blank" rel="noopener">MA e-Self ↗</a></p><p class="sub">ภาพเผยแพร่และ MA เดิมไม่ยืนยันรุ่นที่ใช้อยู่หรือภาระสัญญาปัจจุบัน ให้ขอ SRS ที่อนุมัติ พจนานุกรมข้อมูล และผล UAT ที่เซ็นรับรองก่อนตัดสินผ่าน</p>
 <h3>ข้อสังเกตจากรายงานตรวจสอบภายใน</h3>${auditList.map((a, n) => auditBook({ code: auditRef(n) })).join('')}<p class="footnote">กรณีจอค้าง ธนาคารตอบกลับซ้ำ การปัดเศษ และเหตุสมมติอื่นนอก A1–A7 เป็นข้อทดสอบความเสี่ยงจากการเทียบข้อมูล ไม่มีข้อมูลพอระบุว่าเคยเกิดในระบบปัจจุบัน</p></section>`;
}
$('review').onclick = (e) => {
  if (e.target.dataset.spec) {
    $('filter').value = e.target.dataset.spec;
    show('matrix');
    window.scrollTo(0, 0);
  }
};
$('review').onchange = (e) => {
  if (e.target.id === 'whichDay') {
    dayNo = +e.target.value;
    resetFilters();
    reviewUI();
  }
};
