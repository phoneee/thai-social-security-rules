const { docURL, bookTitles, regSources } = sourceBook;
const grades = ['พบชื่อใน SQL', 'พบในเอกสาร', 'ต้องขอแหล่งจริง', 'สร้างใน Monitor'];
function bookUrl([id, page]) {
  return (
    docURL[id] +
    (page && [0, 1, 2, 3, 4, 8].includes(id) && /^\d/.test(page) ? '#page=' + page.match(/^\d+/)[0] : '')
  );
}
function citation([id, page]) {
  return bookTitles[id] + (page ? (/^\d/.test(page) ? ' น. ' : ' ') + page : '');
}
function externalRef(pair) {
  return `<a href="${esc(bookUrl(pair))}" target="_blank" rel="noreferrer noopener">${citation(pair)} ↗</a>`;
}
function saveCSV(file, rows) {
  const str = rows
    .map((a) =>
      a
        .map((v) => {
          let t = String(v ?? '');
          return '"' + (/^[=@+\-]/.test(t) ? "'" : '') + t.replaceAll('"', '""') + '"';
        })
        .join(',')
    )
    .join('\r\n');
  downloadText(file, '\ufeff' + str, 'text/csv;charset=utf-8');
}
function historyMock(i) {
  const hist =
    i === 11
      ? [
          ['ถึง 2560', 44100, 44100, 0],
          ['2561–70', 0, 0, 0],
        ]
      : i === 9
        ? [
            ['ถึง 2568', 46800, 45000, 0],
            ['2569', 3900, 3000, 0],
            ['2570', 3000, 1800, 0],
          ]
        : [
            ['ถึง 2568', 46500, 46500, 0],
            ['2569', 3600, 3600, 0],
            ['2570', 2700, 2700, 0],
          ];
  return [...hist, ['รวม', ...[1, 2, 3].map((k) => sum(hist.map((row) => row[k])))]].map((a) => [
    ...a,
    sum(a.slice(1)),
  ]);
}
function memberTrack(d, v) {
  if (d.state === 'saved') return '<p class="labelNote">เมนูทดลองคำนวณเงินบำนาญ</p>';
  if (['age', 'insured', 'less'].includes(d.state))
    return `<div class="memberFlow"><b>ทดลองคำนวณเงินบำนาญ</b><small>ข้อมูลประกอบการวางแผน ยังไม่มีการยื่นคำขอหรือสั่งจ่าย</small></div>`;
  if (d.state === 'paused')
    return '<div class="memberFlow"><b>ติดตามสิทธิชราภาพ</b><small>งดจ่ายงวดนี้ · ตรวจสอบเหตุผลกับสำนักงาน</small></div>';
  let stages = ['รับเรื่อง', 'พิจารณา', 'อนุมัติ', 'สั่งจ่าย', d.state === 'returned' ? 'ตีกลับ' : 'โอนสำเร็จ'],
    n = { review: 1, approved: 2, ordered: 3, paid: 4, returned: 4 }[d.state];
  const ref = idx === 19 ? d.source : [3, 20].includes(idx) ? d.source : 'RQ-' + d.id;
  return `<div class="memberFlow"><b>ติดตามคำขอชราภาพ</b><small>${ref ? 'เลขรับ ' + ref : 'ยังไม่พบเลขรับ'} · ตัวอย่าง</small><ol>${stages.map((t, j) => '<li class="' + (j > n ? 'future' : j === n && d.state === 'returned' ? 'bounce' : 'reached') + '">' + t + '</li>').join('')}</ol><small>${d.state === 'ordered' ? 'รอผลจากธนาคาร' : d.state === 'returned' ? 'ติดต่อสำนักงานเพื่อตรวจสอบข้อมูลการรับเงิน' : 'สถานะ ณ วันที่แสดง'}</small></div>`;
}
