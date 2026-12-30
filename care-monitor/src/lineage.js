let metricPick = 'netShort',
  sourcePick = 'BANK',
  sourceFilter = 'all',
  lookupText = '';
const metricBy = (k) => metrics.find((x) => x.id === k);
function traceCSV() {
  const headers = [
    'กลุ่ม',
    'รหัส',
    'ตัวชี้วัด',
    'หน่วย',
    'นิยามและวิธีนับ',
    'ฟิลด์ในข้อเสนอชุดข้อมูล',
    'จุดต้นทาง',
    'ชื่อ',
    'ระดับหลักฐาน',
    'ตาราง คอลัมน์ API หรือ log',
    'SQL_ID และช่วงเก็บตัวอย่าง (ถ้ามี)',
    'กติกาเชื่อมหรือเงื่อนไขที่ต้องทวน',
    'ข้อเสนอฟิลด์จากจุดนี้',
    'สิ่งที่ต้องขอ',
    'ผู้ประสานที่เสนอ',
    'เอกสารและหน้า',
    'ลิงก์',
    'สถานะ',
  ];
  let rows = metrics.flatMap((m) =>
    m.src.map((key) => {
      const r = regSources[key],
        audit = /^A\d$/.test(m.id) ? auditList[Number(m.id[1]) - 1][4].map((n) => sourceDocs[n]) : [];
      return [
        metricBooks[m.b],
        m.id,
        m.title,
        m.unit,
        m.calc,
        m.fields,
        key,
        r.label,
        grades[r.tier],
        r.raw,
        r.sql,
        r.join,
        r.fields,
        r.gap,
        r.team,
        [...r.ref.map(citation), ...audit.map((d) => 'ตรวจสอบภายใน ' + d[0])].join(' | '),
        [...r.ref.map(bookUrl), ...audit.map((d) => d[1])].join(' | '),
        m.b === 5 ? 'จำลอง' : 'ยังไม่ได้ยืนยันจากต้นทางถึงปลายทาง',
      ];
    })
  );
  return [headers, ...rows];
}
function sourceBrief(r) {
  return `<div class="srcLead between wrap"><h3>${r.key}　${r.label}</h3><span class="grade g${r.tier}">${grades[r.tier]}</span></div>
 <div class="srcGrid"><div><b>สิ่งที่พบ</b><div class="srcRaw">${esc(r.raw)}</div>${r.sql ? '<small>Oracle AWR · SQL_ID และวันในเดือน ก.พ. 2569</small><div class="srcSql">' + esc(r.sql) + '</div>' : ''}
 <p>${r.ref.map(externalRef).join('　')}</p>${r.key === 'PLUS' ? '<small>* เลขข้อจากตารางเทียบปี 2568 รอตรวจเอกสารต้นฉบับและสัญญาที่ใช้อยู่</small>' : ''}</div><div><b>วิธีต่อข้อมูลและสิ่งที่ต้องพิสูจน์</b><p>${esc(r.join)}</p><div class="codeLine">${esc(r.fields)}</div><div class="askBox"><b>ขอจาก ${r.team}</b><p>${esc(r.gap)}</p></div></div></div>`;
}
const originRows = [
  [
    'ผู้ประกันตนและฐานเงินสมทบ',
    ['REG', 'CON', 'C39'],
    'รวมรายเดือนหลังแยกใบแทนที่ การคืน การเปลี่ยนมาตรา และการทำงานหลายแห่ง',
  ],
  [
    'ประวัติที่ใช้และคำขอ',
    ['BASE', 'RE', 'CLAIM'],
    'รหัสคน × งวด × รุ่น ณ วันมีผล · ต้องขอภาพข้อมูลและ trace การเลือกค่าที่ใช้จริง',
  ],
  ['การวินิจฉัยและผลอิสระ', ['BEN', 'RIGHT'], 'แยกผลทดลองออกจากผลวินิจฉัยและแผนสุทธิที่รับรอง'],
];
function sourceMap(m) {
  function token(key) {
    const r = regSources[key],
      current = sourcePick === key;
    return `<button data-source="${key}" class="treeNode ${current ? 'isPicked' : ''} ${m.src.includes(key) ? 'onPath' : ''}" aria-pressed="${current}"><span>${key}</span>${r.label}<small>${grades[r.tier]}</small></button>`;
  }
  const line = (t) => '<div class="guideArrow"><i>↓</i><small>' + t + '</small></div>';
  const group = (tags) => '<div class="nodeGroup">' + tags.map(token).join('') + '</div>';
  return `<div class="traceMap">
 ${originRows.map(([caption, items, b]) => '<div class="nodeCaption">' + caption + '</div>' + group(items) + line(b)).join('')}
 <div class="dualBranch"><div><div class="nodeCaption">บริการผู้ประกันตน</div>${group(['API'])}${line('ผูกผลตอบกับหลักฐานหลังจอแสดงผล')}${group(['PLUS', 'WEB'])}</div>
 <div><div class="nodeCaption">เฉพาะรายการที่มีผลอนุมัติจ่าย</div>${group(['FIP'])}${line('กระทบยอดผู้รับและรหัสธุรกรรมกับบัญชี')}${group(['BANK', 'GL'])}</div></div>
 ${line('ตรวจแต่ละสายกับผลรับรอง · ส่งข้อยกเว้นให้ผู้รับผิดชอบ')}
 ${group(['SCOPE', 'WORK'])}${line('ส่งชุดข้อมูลอ่านอย่างเดียว · ปิดข้อมูลส่วนบุคคล')}
 <div class="finalNode">care-monitor/1　→　ตรวจข้อมูล　→　${m.b === 5 ? 'ติดตามผลรายวัน' : esc(m.title)}</div>
 </div>`;
}
function goMetric(id, source) {
  const m = metricBy(id);
  if (!m) return;
  metricPick = id;
  sourcePick = source || m.src[0];
  show('lineage');
  $('lineage').scrollIntoView?.({ block: 'start' });
}
function tracePage() {
  let rows = getRows(),
    s = summarize(rows),
    m = metricBy(metricPick),
    r = regSources[sourcePick],
    d = currentDay(),
    demo = m.b === 5;
  let items = metrics.map((x) => [x, external && x.b === 5 ? 'เฉพาะโหมดจำลอง' : x.value(s, rows)]);
  let value = items.find((t) => t[0].id === metricPick)[1];
  let sources = m.src.map((k) => regSources[k]),
    focus = sources.includes(r);
  const catalog = items
    .map(
      ([x, v]) =>
        `<tr data-entry="${x.id}" class="${m === x ? 'selectedMetric' : ''}"><td><button data-metric="${x.id}">${esc(x.title)} ↗</button><small>${x.id} · ${metricBooks[x.b]}</small></td><td>${esc(v)}<small>${x.unit}</small></td><td>${esc(x.calc)}</td><td>${x.src.map((k) => '<button data-pick="' + k + '" data-m="' + x.id + '">' + k + '</button>').join(' ')}</td></tr>`
    )
    .join('');
  const slot =
    m.drill && !(external && ['matrix', 'pop'].includes(m.drill))
      ? '<button id="openMetric">ดูรายการที่เกี่ยวข้อง ↗</button>'
      : '';
  $('lineage').innerHTML =
    `<div class="between wrap dayHead"><div><b>${esc(d.batch)}　</b>${qty(rows.length)} / ${qty(d.total)} รายการ · ${external ? 'ชุดที่นำเข้า' : 'ข้อมูลจำลอง'} · ${metrics.length} ตัวชี้วัด</div><div class="miniLine">${daySelect()}<button id="lineCSV" class="primary">ดาวน์โหลดที่มา CSV</button></div></div>
 <section class="panel box traceTop"><div class="between wrap"><label class="metricLabel">เลือกตัวชี้วัดที่ต้องการตามรอย<select id="chooseMetric">${metricBooks
   .map(
     (group, i) =>
       '<optgroup label="' +
       group +
       '">' +
       options(
         metrics.filter((x) => x.b === i).map((t) => [t.id, t.title]),
         metricPick
       ) +
       '</optgroup>'
   )
   .join('')}</select></label><button id="toCatalog">ดูตารางทั้งหมด ↓</button></div>
 <div class="valueRow"><div><span>${demo ? 'สถานการณ์สมมติ' : datestr(d.date) + ' · ' + timefmt(d.asOf) + ' น.'}</span><strong>${esc(value)}</strong><small>${m.unit} · ${m.id}</small></div><div><h3>${m.title}</h3><p>${esc(m.calc)}</p><div class="codeLine">${esc(m.fields)}</div>${slot}</div></div>
 ${d.total > rows.length && !demo ? '<p class="notice">ยังขาด ' + qty(d.total - rows.length) + ' รายการ ค่านี้ใช้เฉพาะข้อมูลที่เข้ามาแล้ว</p>' : ''}
 <div class="traceSteps">${sources.map((x) => '<button data-source="' + x.key + '" class="' + (r === x ? 'isPicked' : '') + '"><b>' + x.key + '</b> ' + x.label + '<small class="grade g' + x.tier + '">' + grades[x.tier] + '</small></button>').join('')}<div class="endTrace">↓　ตรวจและรวมตามนิยาม　→　Dashboard</div></div>
 <div class="sub">${demo ? 'ผลของชุดตัวอย่างเท่านั้น' : 'เลือกต้นทางเพื่อตรวจหลักฐาน · ต้องพิสูจน์การเชื่อมข้ามระบบทุกช่วงก่อนรายงานผลจริง'}${/^A\d$/.test(m.id) ? ' · ที่มาของประเด็น ' + sourceLinks(auditList[Number(m.id[1]) - 1][4]) : ''}</div>
 </section>
 ${drillPreview(m, rows)}<section class="panel box" id="sourceDetail">${!focus ? '<small>กำลังสำรวจต้นทางอื่นนอกกลุ่มที่เลือก</small>' : ''}${sourceBrief(r)}<div class="between wrap"><button data-connections="${r.key}">ดูตัวชี้วัดที่ใช้ ${r.key} ↓</button><button data-map="yes">ดูแผนภาพรวม ↓</button></div></section>
 <section class="panel box" id="mapSection"><div class="between wrap"><h2>เส้นทางข้อมูลจากต้นทางถึง Dashboard</h2><span class="caseBadge">แบบที่ต้องพิสูจน์</span></div><p class="sub">กรอบเขียวเป็นจุดที่ใช้เทียบตัวชี้วัด เส้นประคือการเชื่อมที่ต้องขอหลักฐาน เลือกแต่ละกล่องเพื่อดูรายละเอียด</p>
 ${sourceMap(m)}
 <div class="splitNote"><b>แยกบริการทดลองคำนวณ</b><p>ข้อมูลจำลองและผลเปรียบเทียบ → แสดงในช่องทดลองของ SSO+ เท่านั้นในเส้นทางนี้ ห้ามใช้เป็นคำสั่งให้ FIP จ่าย การติดตามคำขอและผลจ่ายใช้เลขรับและผลอนุมัติอีกสายหนึ่ง · ${externalRef([3, '120 ข้อ 14.2'])}</p></div>
 <details class="audit"><summary>ขอบเขตหลักฐานและวิธีตรวจรับ</summary>
 <p>สืบค้นจากเอกสารที่มีถึง 30 ธ.ค. 2569 เอกสาร TOR และ MA บอกขอบเขตงาน ร่าง CARE และสัญญาปีก่อนไม่ยืนยันการพัฒนาหรือการตรวจรับปัจจุบัน *ข้อ MA Plus ปี 2568 มาจากตารางเทียบเดิม ยังเปิดตรวจต้นฉบับซ้ำไม่ได้ ขอฉบับลงนามและเอกสารแก้ไขก่อนใช้ชี้ความรับผิด</p>
 <p>${esc(sourceBook.note)}</p>
 <p>ก่อนอนุมัติใช้งาน ให้ผู้ดูแลระบบและเจ้าของข้อมูลยืนยัน DDL, key, สถานะ และตัวอย่างรายเดียวที่ปิดข้อมูลส่วนบุคคล พร้อมกรณีจ่ายเพิ่มและตีกลับ เทียบยอดควบคุมทั้งชุด ย้อนจากเลขหลักฐานกลับถึงต้นทาง และให้ผู้ทวนอิสระลงชื่อรับรอง การมี proof.id ในไฟล์ยังไม่ยืนยันเนื้อหาหลักฐาน</p>
 <p>กรอบนี้ไม่มีการเข้าถึงฐาน สปส. เส้นทาง GET /api/care/monitor เป็นข้อเสนอสำหรับบริการอ่านในหน่วยงาน ดูรูปแบบและลองนำเข้าที่แหล่งข้อมูล</p></details></section>
 <section class="panel box" id="metricCatalog"><div class="between wrap"><h2>ทะเบียนตัวชี้วัด</h2><div class="miniLine"><input type="search" id="findMetric" placeholder="ค้นชื่อ ฟิลด์ หรือแหล่งที่มา" aria-label="ค้นตัวชี้วัด" value="${esc(lookupText)}"><select id="findSource" aria-label="กรองตามระบบ">${options([['all', 'ทุกแหล่งข้อมูล'], ...Object.keys(regSources).map((k) => [k, k + ' · ' + regSources[k].label])], sourceFilter)}</select></div></div>
 <p class="sub" id="metricCount"></p><div class="tablebox"><table class="eTable metTbl"><thead><tr><th>ตัวชี้วัด</th><th>ค่าในชุด</th><th>วิธีตรวจ</th><th>ที่มาและผู้ประสาน</th></tr></thead><tbody>${catalog}</tbody></table></div></section>
 <p class="footnote">${esc(sourceBook.edition)} · ไฟล์ CSV แยกหนึ่งแถวต่อตัวชี้วัดและต้นทาง มีข้อมูลโครงสร้างและคำขอหลักฐาน ไม่มีข้อมูลรายบุคคล เก็บหลักฐานปฏิบัติงานไว้ในช่องทางที่กำหนด</p>`;
  filterCatalog();
}
function filterCatalog() {
  let count = 0,
    term = lookupText.toLowerCase().trim();
  for (let tr of document.querySelectorAll('[data-entry]')) {
    const m = metricBy(tr.dataset.entry);
    let parts = m.src.filter((key) => sourceFilter === 'all' || key === sourceFilter);
    const yes =
      parts.length &&
      [m.id, m.title, m.fields, m.calc, ...parts.flatMap((k) => Object.values(regSources[k]))]
        .join(' ')
        .toLowerCase()
        .includes(term);
    tr.hidden = !yes;
    if (yes) count++;
  }
  $('metricCount').textContent =
    qty(count) +
    ' / ' +
    metrics.length +
    ' ตัวชี้วัด · เลือกชื่อหรือรหัสต้นทางเพื่อดูเอกสาร คีย์ และสิ่งที่ต้องขอ';
}
$('lineage').oninput = (e) => {
  if (e.target.id === 'findMetric') {
    lookupText = e.target.value;
    filterCatalog();
  }
};
$('lineage').onchange = (e) => {
  const k = e.target.id,
    v = e.target.value;
  if (k === 'whichDay') {
    dayNo = +v;
    resetFilters();
    tracePage();
  }
  if (k === 'chooseMetric') {
    metricPick = v;
    sourcePick = metricBy(v).src[0];
    tracePage();
  }
  if (k === 'findSource') {
    sourceFilter = v;
    filterCatalog();
  }
};
$('lineage').onclick = (e) => {
  let b = e.target.closest('button');
  if (!b) return;
  let t = b.dataset,
    move = (id) => $(id).scrollIntoView?.({ block: 'start' });
  if (t.examine) {
    resetFilters();
    chosen = t.examine;
    show('daily');
    $('selItem')?.scrollIntoView?.({ block: 'start' });
    return;
  }
  if (t.metric) return goMetric(t.metric);
  if (t.pick) return goMetric(t.m, t.pick);
  if (t.source) {
    sourcePick = t.source;
    tracePage();
    move('sourceDetail');
    return;
  }
  if (t.connections) {
    sourceFilter = t.connections;
    lookupText = '';
    $('findMetric').value = '';
    $('findSource').value = sourceFilter;
    filterCatalog();
    move('metricCatalog');
    return;
  }
  if (t.map) return move('mapSection');
  if (b.id === 'toCatalog') return move('metricCatalog');
  if (b.id === 'lineCSV') return saveCSV('CARE-metric-lineage.csv', traceCSV());
  if (b.id === 'openMetric') {
    let action = metricBy(metricPick).drill;
    resetFilters();
    if (['matrix', 'review', 'pop'].includes(action)) {
      show(action);
      return;
    }
    if (action === 'grid') grouping = 'grid';
    else scope = action;
    show('daily');
    document.querySelector('.board')?.scrollIntoView?.({ block: 'start' });
  }
};
document.addEventListener('click', (e) => {
  let b = e.target.closest('[data-trace-metric]');
  if (b) goMetric(b.dataset.traceMetric, b.dataset.traceSource);
});
