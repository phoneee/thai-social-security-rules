let seedSession = null,
  draftRecipe = recipeDefaults(),
  selectedService = 0,
  selectedTest = services[0].example;
function seedBanner() {
  return seedSession
    ? `<div class="seedBar"><span><b>Seed ${seedSession.recipe.seed}</b>　ใส่ปัจจัยผิด ${seedSession.injected} จาก ${seedSession.recipe.size} รายการ · ผลที่ตรวจพบอยู่ด้านล่าง</span><button data-sim="edit">ปรับสัดส่วน</button><button data-sim="reset">คืนตัวอย่าง 3 วัน</button></div>`
    : '<div class="seedBar"><span>ทดลองกำหนดจำนวนคนและจุดผิดตามบริการ</span><button data-sim="edit">ตั้งค่า Seed และดูแผนภาพ ↗</button></div>';
}
function caseServiceLink(r) {
  if (external) return '';
  const s = serviceOf(cnIdx(r.scenario));
  if (!s) return '';
  return (
    '<button class="traceBtn" data-service="' + services.indexOf(s) + '">ขั้นตอนบริการ · ' + s.name + ' ↗</button>'
  );
}
function openService(index) {
  selectedService = index;
  selectedTest = services[index].example;
  show('simulate');
  $('simulate').scrollIntoView?.({ block: 'start' });
}
function viewPlan() {
  const s = services[selectedService];
  const optionsByCase = s.cases
    .map((id) => {
      const i = id - 1;
      return (
        '<optgroup label="' +
        cn(i) +
        ' · ' +
        refs[i][0] +
        '">' +
        choices(i)
          .map((k) => {
            let id = testID(i, k);
            return (
              '<option value="' +
              id +
              '" ' +
              (selectedTest === id ? 'selected' : '') +
              '>' +
              id +
              ' · ' +
              faultNames[k] +
              '</option>'
            );
          })
          .join('') +
        '</optgroup>'
      );
    })
    .join('');
  const [c, k] = selectedTest.split('-'),
    i = cnIdx(c),
    lane = factorPoint(i, k);
  const z = evaluate(
    makeCase(i, k, 1, i === 25 ? '2028-09-03' : exampleDate),
    cutTime(i === 25 ? '2028-09-03' : exampleDate)
  );
  const points = { plus: 'PLUS', web: 'WEB', api: 'API', orders: 'FIP', bank: 'BANK', ledger: 'GL' };
  const mark = points[lane];
  const box = ([id, t]) =>
    `<button data-lane-source="${id}" class="${id === mark ? 'badNode' : ''}"><small>${id}</small>${t}</button>`;
  const extra =
    !s.steps.some(([id]) => id === mark) && mark && !['PLUS', 'WEB'].includes(mark)
      ? [mark, regSources[mark].label]
      : null;
  const line = extra ? s.steps.concat([extra]) : s.steps;
  const flags = uniq(z.flags.map((f) => nodeNames[f.node]));
  return `<div class="between wrap"><h2>1 · เลือกบริการและจุดที่ต้องทดสอบ</h2><span class="caseBadge">แบบเสนอสำหรับตรวจรับ</span></div>
 <div class="pickService">${services.map((v, n) => '<button data-service="' + n + '" aria-pressed="' + (n === selectedService) + '">' + (n + 1) + '　' + v.name + '</button>').join('')}</div>
 <select id="planTest" aria-label="เงื่อนไขของบริการ">${optionsByCase}</select>
 <div class="routeStrip">${line.map(box).join('<span>⇢</span>')}</div>
 <div class="monitorFork"><div><strong>↓　ตรวจหน้าจอแยกจากผล API</strong><div class="routeStrip">${
   i === 24
     ? 'งดเปิดข้อมูลส่วนบุคคล · ตรวจผ่านเจ้าหน้าที่'
     : [
         ['PLUS', 'SSO Plus'],
         ['WEB', 'e-Self Service'],
       ]
         .map(box)
         .join('')
 }</div></div><div><strong>↓　เทียบกับผลรับรอง ณ เวลาตัด</strong><p>${s.guard}</p></div></div>
 <div class="resultFork"><div class="okPath"><b>ตรงตามขั้นตอน</b>${s.success}</div><div class="waitPath"><b>ข้อมูลยังไม่ครบ</b>${s.hold}</div><div class="badPath"><b>${k === 'ok' ? 'ตัวควบคุม' : 'ทดลองผิดที่ ' + factorLanes[lane]}</b>${k === 'ok' ? 'ไม่มีการใส่ความผิดพลาดเพิ่ม' : faultNames[k] + ' → ' + steps(z)[0]}</div></div>
 <div class="seedBar"><span>${badge(z)}　${flags.length ? 'จุดที่ต้องตาม · ' + flags.join(' / ') : 'ตรงตามจุดตรวจ'}　·　${amtText(z)}</span><button data-sim="case">ดูสองจอและขั้นตอนแก้ ↗</button></div>
 <p class="sub">กดที่กล่องเพื่อดูเอกสารและหลักฐานที่ต้องขอ ลูกศรแสดงลำดับตรวจทางธุรกิจ เส้นเชื่อมจริงรอการยืนยันจากเจ้าของระบบ การเลือกตัวอย่างตรงนี้ไม่เปลี่ยนสัดส่วนด้านล่าง</p>`;
}
function seedResult() {
  if (!seedSession) return '';
  let { recipe, stats, laneCounts, summary: a, injected } = seedSession;
  let total = (k) => sum(stats.map((s) => s[k]));
  return `<section class="panel box" id="seedOutput"><div class="between wrap"><h2>3 · ผลรอบล่าสุด · Seed ${recipe.seed}</h2><button class="primary" data-sim="daily">เปิด Dashboard รอบนี้ ↗</button></div>
 <p>จาก ${qty(recipe.size)} คน ใส่ปัจจัยผิด ${injected} รายการ (${((100 * injected) / recipe.size).toFixed(2)}%) ตรวจพบตรงจุด ${total('hit')} พลาดหรือส่งผิดทีม ${total('miss')} แจ้งเกิน ${total('extra')} · รอตามขั้นตอนปกติ ${total('hold')}</p>
 <div class="tablebox"><table class="eTable"><thead><tr><th>บริการ</th><th>ทั้งหมด</th><th>ควบคุม</th><th>ใส่ข้อผิด</th><th>พบตรงจุด</th><th>พลาด / ผิดจุด</th><th>แจ้งเกิน</th><th>รอปกติ</th></tr></thead><tbody>${stats.map((g, i) => '<tr><td>' + services[i].name + '</td>' + [g.n, g.n - g.bad, g.bad, g.hit, g.miss, g.extra, g.hold].map((v) => '<td>' + v + '</td>').join('') + '</tr>').join('')}</tbody></table></div>
 <div class="axisTotals">${laneCounts.map((v, i) => '<span>' + laneLabels[laneKeys[i]] + ' <b>' + v + '</b></span>').join('')}</div>
 <p>จ่ายขาด ${a.under} คน ${sat(a.netShort)} บาท　จ่ายเกิน ${a.over} คน ${sat(a.netOver)} บาท　รอสรุปเงิน ${a.unknown} รายการ</p>
 <button data-sim="recipe">ดาวน์โหลดค่ารอบนี้ JSON</button> <button data-sim="fixture">ดาวน์โหลดข้อมูลจำลอง</button> <button data-sim="truth">เฉลยและผลตรวจ CSV</button>
 <p class="sub">ใช้ไฟล์ค่ารอบนี้กับโค้ดรุ่นเดียวกันเพื่อทำซ้ำ ไฟล์ข้อมูลจำลองไม่มีป้ายเฉลย ผลทดสอบวัดตัวตรวจของต้นแบบเท่านั้น</p></section>`;
}
function simulationUI() {
  const r = draftRecipe;
  const field = (k, n, v, max) =>
    `<input type="number" value="${v}" min="0" max="${max}" step="1" data-group="${k}" data-slot="${n}" aria-label="${k === 'weights' ? laneLabels[laneKeys[n]] : services[n].name + ' ' + (k === 'rates' ? 'อัตราผิด' : 'น้ำหนัก')}">`;
  $('simulate').innerHTML = `<section class="panel box" id="routeView">${viewPlan()}</section>
 <section class="panel box seedSet"><div class="between wrap"><h2>2 · ตั้งสัดส่วนการสุ่ม</h2><button data-sim="defaults">ใช้ค่าเริ่มต้น</button></div>
 <div class="seedControls"><label>Seed<input id="seedNumber" min="0" max="4294967295" type="number" value="${r.seed}"></label><button data-sim="spin">สุ่ม Seed ใหม่</button><label>จำนวนคน · 1–3,000<input type="number" id="seedSize" min="1" max="3000" value="${r.size}"></label>
 <label class="seedLoad">เปิดไฟล์ค่าที่เพื่อนส่งมา<input type="file" id="recipeFile" accept=".json,application/json"></label></div>
 <p class="sub">จำลอง 3 ก.ย. 2570 คนละหนึ่งงวด ปรับน้ำหนักบริการและอัตราที่ต้องการให้ผิดได้แยกกัน น้ำหนักไม่จำเป็นต้องรวมเป็น 100 ค่าเริ่มต้นใช้สาธิต ไม่มีข้อมูลอัตราเกิดจริง</p>
 <div class="tablebox"><table class="eTable knobs"><thead><tr><th>บริการ</th><th>น้ำหนัก</th><th>ผิด %</th><th>คน</th><th>ใส่ข้อผิด</th><th>สัดส่วนผิดในบริการ</th></tr></thead><tbody>${services.map((s, i) => '<tr><td>' + s.name + '</td><td>' + field('shares', i, r.shares[i], 100) + '</td><td>' + field('rates', i, r.rates[i], 100) + '</td><td id="sn' + i + '"></td><td id="se' + i + '"></td><td><progress id="sb' + i + '" max="100"></progress></td></tr>').join('')}</tbody></table></div>
 <div class="miniLine"><button data-rate="0">ควบคุมทั้งหมด</button><button data-rate="10">ผิดทุกบริการ 10%</button><button data-rate="100">ทดสอบผิดทุกคน</button></div>
 <h3>น้ำหนักจุดที่ใส่ความผิดพลาด</h3>
 <div class="seedWeights">${laneKeys.map((k, i) => '<label>' + laneLabels[k] + field('weights', i, r.weights[i], 100) + '</label>').join('')}</div>
 <p class="sub">จัดสรรจำนวนเต็มตามเศษมากก่อน แล้วสุ่มคนและตัวอย่างที่ใช้ได้ตามบริการ หนึ่งคนมีจุดผิดหลักได้หนึ่งจุด เช่น สั่งจ่ายซ้ำเกิดได้ในบริการจ่ายเท่านั้น น้ำหนักจุดที่ใช้ไม่ได้จะกระจายให้จุดที่เหลือในบริการนั้น หากไม่มีจุดที่ใช้ได้จะเตือนก่อนรัน</p>
 <details class="audit"><summary>ตารางบริการกับจุดที่จำลองได้</summary><div class="tablebox"><table><thead><tr><th>บริการ</th>${Object.values(
   laneLabels
 )
   .map((t) => '<th>' + t + '</th>')
   .join('')}</tr></thead><tbody>${services
   .map(
     (s) =>
       '<tr><td>' +
       s.name +
       '</td>' +
       Object.values(plansFor(s))
         .map((a) => '<td>' + (a.length || '–') + '</td>')
         .join('') +
       '</tr>'
   )
   .join(
     ''
   )}</tbody></table></div><p>ตัวเลขคือทางเลือกที่สุ่มได้ รวมปัจจัยรายงวดเฉพาะบริการที่เกี่ยวข้อง C26 เป็นปีถัดไปจึงอยู่ในแบบรายกรณีเท่านั้น ตั้งแต่ละน้ำหนักในช่วง 0–100 ใช้ seed เดิมพร้อมค่าทุกตัวและรุ่นเดิมเพื่อทำซ้ำ การเปลี่ยนน้ำหนักอาจเปลี่ยนประวัติที่สุ่มได้</p></details>
 <div class="seedBar"><span id="quotaText" aria-live="polite"></span><button data-sim="run" class="primary">สร้างรอบจำลอง</button></div><p id="seedWarning" role="alert"></p></section>${seedResult()}`;
  readDraft();
}
function readDraft() {
  const r = recipeDefaults();
  r.seed = $('seedNumber').valueAsNumber;
  r.size = $('seedSize').valueAsNumber;
  for (const e of $('simulate').querySelectorAll('[data-group]'))
    r[e.dataset.group][+e.dataset.slot] = e.valueAsNumber;
  $('seedWarning').textContent = '';
  try {
    draftRecipe = validateRecipe(r);
    const targets = serviceQuotas(r);
    targets.forEach(({ n, bad }, i) => {
      $('sn' + i).textContent = n;
      $('se' + i).textContent = bad;
      $('sb' + i).value = n ? (100 * bad) / n : 0;
    });
    const b = sum(targets.map((q) => q.bad));
    $('quotaText').textContent = 'แผนรอบใหม่ · ควบคุม ' + (r.size - b) + ' คน · ใส่ปัจจัยผิด ' + b + ' คน';
    return draftRecipe;
  } catch (err) {
    $('quotaText').textContent = 'ตรวจสอบค่าก่อนสร้างรอบ';
    $('seedWarning').textContent = err.message;
    return null;
  }
}
function applyRecipe(r) {
  const run = generateSession(r);
  seedSession = run;
  sample = run.pack;
  dayNo = 0;
  resetFilters();
  setNav('simulate');
  simulationUI();
  $('seedOutput').scrollIntoView?.({ block: 'start' });
}
$('simulate').oninput = (e) => {
  if (e.target.type === 'number') readDraft();
};
$('simulate').onchange = async (e) => {
  if (e.target.id === 'planTest') {
    selectedTest = e.target.value;
    $('routeView').innerHTML = viewPlan();
    return;
  }
  if (e.target.id !== 'recipeFile') return;
  let f = e.target.files[0];
  if (!f || external) return;
  try {
    if (f.size > 4096) throw Error();
    let r = validateRecipe(JSON.parse(await f.text()));
    if (external || tab !== 'simulate') return;
    draftRecipe = r;
    simulationUI();
    applyRecipe(r);
  } catch {
    if ($('seedWarning'))
      $('seedWarning').textContent = 'อ่านค่ารอบไม่ได้ กรุณาเลือกไฟล์ care-seed/1 ที่สร้างจากหน้านี้';
  }
};
document.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b || external) return;
  const t = b.dataset;
  if (t.service != null) return openService(+t.service);
  if (t.laneSource) {
    const src = t.laneSource;
    const m = metrics.find((m) => m.src.includes(src));
    if (m) goMetric(m.id, src);
    return;
  }
  if (t.rate != null) {
    $('simulate')
      .querySelectorAll('[data-group="rates"]')
      .forEach((v) => (v.value = t.rate));
    readDraft();
    return;
  }
  switch (t.sim) {
    case 'edit':
      show('simulate');
      break;
    case 'case': {
      const [c, k] = selectedTest.split('-');
      idx = cnIdx(c);
      fault = k;
      auditPick.clear();
      pickIssue();
      show('one');
      break;
    }
    case 'reset':
      seedSession = null;
      sample = validatePack(examplePack());
      dayNo = 2;
      resetFilters();
      show('daily');
      break;
    case 'spin':
      $('seedNumber').value = crypto.getRandomValues(new Uint32Array(1))[0];
      readDraft();
      return;
    case 'defaults':
      draftRecipe = recipeDefaults();
      simulationUI();
      return;
    case 'run':
      try {
        const r = readDraft();
        if (r) applyRecipe(r);
      } catch (err) {
        $('seedWarning').textContent = err.message;
      }
      return;
    case 'daily':
      resetFilters();
      show('daily');
      break;
    case 'recipe':
    case 'fixture': {
      const p = seedSession,
        config = t.sim === 'recipe';
      downloadText(
        'CARE-' + t.sim + '-' + p.recipe.seed + '.json',
        JSON.stringify(config ? p.recipe : p.pack, null, config ? 2 : 0),
        'application/json'
      );
      return;
    }
    case 'truth': {
      const p = seedSession,
        obs = getRows();
      saveCSV('CARE-truth-' + p.recipe.seed + '.csv', [
        ['seed', 'id', 'service', 'fixture', 'input', 'injected', 'detected', 'reported', 'status'],
        ...p.rows.map((t, i) => [
          p.recipe.seed,
          obs[i].r.id,
          services[t.service].id,
          cn(t.i),
          t.audit == null ? t.k : auditRef(t.audit),
          t.lane,
          obs[i].trigger,
          primaryKey(obs[i]),
          obs[i].phase,
        ]),
      ]);
      return;
    }
    default:
      return;
  }
  window.scrollTo(0, 0);
});
