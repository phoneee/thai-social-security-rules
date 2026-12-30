from rules import monthly, MONTHS, OUT, SOURCES, REGIONS
import json

template = """<!doctype html><html lang="th"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ม.33 • สืบค้นงวดเงินสมทบ</title>
<style>
body{margin:auto;padding:4vw;max-width:1020px;background:#f5f4ee;color:#123b3d;font:16px/1.65 system-ui}
b,a{color:#126e61}h1{font-size:clamp(24px,4vw,40px);margin:.3em 0}
select,button{font:inherit;border:1px solid #abbdb6;padding:6px;border-radius:6px;background:white;color:inherit}
button{cursor:pointer}section{padding:2%;background:white;border-radius:12px;margin:18px 0}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:right;border-bottom:1px solid #ddd;padding:8px}td:first-child,th:first-child{text-align:left}
aside{color:#934612;background:#fff1d8;padding:12px}
small{color:#48605d}summary{cursor:pointer}article{overflow:auto}
</style>
<b>THAILAND SOCIAL SECURITY　/　RULES AS CODE</b>
<h1>เงินสมทบมาตรา 33 รายเดือน</h1>
พ.ศ. 2534–2569　·　432 เดือนปฏิทิน　·　ฉบับวิจัย อัตราทั่วไปก่อนตรวจข้อยกเว้นพื้นที่
<p><button id="prev">←</button> <select id="period" aria-label="งวด"></select> <button id="next">→</button>
<button id="gap">ข้ามไปงวดที่ต้องตรวจเพิ่ม</button></p>
<div id="view"></div>
<small>ตัวเลข ณ เพดานเป็นตัวอย่างเต็มเดือน นายจ้างรายเดียว ขีดหมายถึงยังไม่มีข้อสรุป ช่องสงเคราะห์บุตรและชราภาพเป็นอัตรารวมสองกรณี ใช้ตัดสินยอดรายบุคคลไม่ได้</small>
<script>
const regions=__REGIONS__,rows=__ROWS__,src=__SRC__,pick=document.getElementById('period')
rows.forEach(r=>pick.add(new Option(r.month.slice(5)+' / '+r.be+'　('+r.month+')',r.month)))
pick.value=rows.at(-1).month
function show(){
let r=rows[pick.selectedIndex], parties=['employee','employer','government']
let line=(title,key,end='_pct')=>'<tr><td>'+title+'</td>'+parties.map(p=>'<td>'+(r[key+p+end]||'—')+'</td>').join('')+'</tr>'
let links=r.source_ids.split(' ').map(id=>{let s=src[id];return '<p><a target="_blank" rel="noopener" href="'+s.url+'">'+id+' · '+s.title+'</a><br><small>'+s.kind+'　'+s.note+'</small></p>'}).join('')
let forms=r.form_refs?'<p>แบบที่มีผลในเดือนนี้ '+r.form_refs+' · ตรวจวันยื่นจริงและวันเปลี่ยนแบบ</p>':''
let filing=r.filing_refs?'<p>ประกาศขยายเวลาเฉพาะเงื่อนไข '+r.filing_refs+' · ตรวจพื้นที่และช่องทางก่อนใช้</p>':''
let relief=regions.filter(x=>r.regional_review.split(' ').includes(x.source)).map(x=>
  '<section><b>'+x.source+' · เฉพาะทะเบียนทั้งสองฝ่ายในพื้นที่</b><p>ลูกจ้าง '+x.employee_pct+'% และนายจ้าง '+x.employer_pct+'% ที่เพดานฝ่ายละ '+(r.cap_thb*x.employee_pct/100)+' บาท</p>'+(x.split?'<p>ฝ่ายละ สี่กรณีแรก '+x.split.employee.four+'% · สงเคราะห์บุตรและชราภาพ '+x.split.employee.child_old+'% · ว่างงาน '+x.split.employee.unemployment+'% ('+x.split_source+')</p>':'<p>ยังไม่พบอัตรารายกรณี</p>')+x.provinces.join(' · ')+'</section>').join('')
document.getElementById('view').innerHTML=(r.gap?'<aside>ตรวจเพิ่ม　'+r.gap+'</aside>':'')+
relief+'<section><b>อัตราทั่วไป · ฐานค่าจ้าง '+(r.daily_cap_thb?'สูงสุด 500 บาทต่อวัน · เงินเดือนหาร 30 · เต็มงวดสูงสุด 15,000 บาท':(r.min_thb||'—')+' ถึง '+(r.cap_thb||'—')+' บาท')+'</b><article><table><tr><th>อัตรา (%)</th><th>ลูกจ้าง</th><th>นายจ้าง</th><th>รัฐบาล</th></tr>'+
line('สี่กรณีแรก','four_')+line('สงเคราะห์บุตรและชราภาพ','child_old_')+line('ว่างงาน','unemployment_')+line('รวม','')+
line('บาท ณ เพดาน','','_at_cap_thb')+(r.candidate_employee_pct?line('เบาะแสจากงานวิจัย (%)','candidate_'):'')+
'</table></article><small>สี่กรณีแรก ได้แก่ เจ็บป่วยหรือประสบอันตราย ทุพพลภาพ ตาย และคลอดบุตร</small></section><section><b>หลักฐานประจำงวด　'+r.schedule+'</b>'+forms+filing+links+'</section>'
}
pick.onchange=show
function move(d){pick.selectedIndex=(pick.selectedIndex+rows.length+d)%rows.length;show()}
document.getElementById('prev').onclick=()=>move(-1)
document.getElementById('next').onclick=()=>move(1)
document.getElementById('gap').onclick=()=>{let i=pick.selectedIndex;do{i=(i+1)%rows.length}while(!rows[i].gap && i!==pick.selectedIndex);pick.selectedIndex=i;show()}
show()
</script></html>"""
(OUT/'section33.html').write_text(template.replace('__REGIONS__', json.dumps(REGIONS,ensure_ascii=False)).replace('__ROWS__',json.dumps(
    [monthly(m) for m in MONTHS],ensure_ascii=False,default=str)).replace(
    '__SRC__',json.dumps(SOURCES,ensure_ascii=False)),encoding='utf8')
