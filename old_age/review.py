"""สร้างรายงาน HTML ออฟไลน์จากข้อมูลสาธิตเท่านั้น ไม่เปิดแฟ้มรายบุคคล"""

from html import escape
from pathlib import Path
import json

from .ledger import ROOT
from .scenarios import SCENARIOS, BEFORE, AFTER, sample, run, illustration

LABELS = {
    "paid": "ชำระแล้ว",
    "assessed": "มีหนี้ประเมิน",
    "gap39": "ตรวจแล้วว่าขาดส่ง",
    "duplicate": "รายการซ้ำ",
    "zero": "ยืนยันฐานศูนย์",
}
ISSUES = {
    "missing_record": "ยังขาดรายการตามทะเบียน",
    "s39_three_unpaid": "ทวนสิ้นสภาพ ม.39 ตั้งแต่เดือนแรก",
    "outside_membership": "นอกช่วงการจ้าง",
    "source_mismatch": "ฐานไม่ตรงกับอีกระบบ",
}
REFS = {
    x["id"]: x for x in json.loads(Path(__file__).with_name("sources.json").read_text())
}
REFS.update(
    {
        row["id"]: row
        for row in json.loads((ROOT / "data/sources.json").read_text())
        if row["id"] in ("R56", "B39")
    }
)
MONTHS = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()


def month(m):
    return f"{MONTHS[int(m[-2:]) - 1]} {int(m[:4]) + 543}"


def number(v):
    if v is None:
        return "—"
    return f"{int(v):,}" if v == int(v) else f"{float(v):,.2f}"


def explain(snap, m):
    t = snap["trace"].get(m)
    if t is None:
        return "ไม่มีรายการ"
    parts = []
    if t["base"] is not None:
        parts.append(f"<strong>{number(t['base'])}</strong>")
    for e in t["rows"]:
        info = f"ม.{e['section']} · {LABELS[e['state']]}"
        if len(t["rows"]) > 1:
            info += f" {number(e['base'])}"
        parts.append(f"<small>{info}</small>")
    if t["base"] and t["subtotal"] > t["base"]:
        parts.append(f"<small>รวม {number(t['subtotal'])} ก่อนจำกัดเพดาน</small>")
    for issue in snap["issues"]:
        if issue["month"] == m:
            parts.append(f'<small class="warn">{ISSUES[issue["code"]]}</small>')
    return "".join(parts) or "ไม่มีรายการ"


def render_case(key, idx):
    name, summary, evidence, refs = SCENARIOS[key]
    result = run(sample(key), BEFORE, AFTER)
    a, b, d = result["before"], result["after"], result["diff"]
    delta = b["observed_count"] - a["observed_count"]
    checked = b["count"] is not None
    status = (
        "รอตรวจหลักฐาน"
        if not checked
        else "ถึงเกณฑ์จำนวนงวด"
        if b["meets_180"]
        else "ยังไม่ถึง 180 งวด"
    )
    status_class = "warn" if not checked else "yes" if b["meets_180"] else ""
    parts = illustration(result) if key == "reversal" else {}

    def row(m):
        flags = []
        if m in d["added"]:
            flags.append('<b class="yes">+1</b>')
        elif m in d["removed"]:
            flags.append('<b class="minus">−1</b>')
        elif m in d["changed"]:
            flags.append("ฐานเปลี่ยน")
        else:
            flags.append("คงเดิม")
        if m in parts:
            value = parts[m]["delta"]
            flags.append(
                f"<small>{'+' if value > 0 else ''}{number(value)} บาท</small>"
            )
        return f'<tr><th scope="row">{month(m)}</th><td>{explain(a, m)}</td><td>{explain(b, m)}</td><td>{"".join(flags)}</td></tr>'

    def table(ms):
        return (
            "<table><thead><tr><th>งวด</th><th>ฐานเดิม</th><th>ฐานใหม่</th><th>งวดที่พบ</th></tr></thead><tbody>"
            + "".join(row(m) for m in ms)
            + "</tbody></table>"
        )

    def bar():
        cells = []
        for n in range(176, 184):
            css = (
                "new"
                if 178 < n <= b["observed_count"]
                else "old"
                if n <= 178
                else "empty"
            )
            if not checked and css == "new":
                css = "pending"
            cells.append(f'<span class="{css}{" mark" if n == 180 else ""}">{n}</span>')
        return (
            '<div class="scale" aria-label="ตำแหน่งงวดสะสมที่พบใกล้เกณฑ์ 180">'
            + "".join(cells)
            + "</div>"
        )

    note = ""
    if a["count"] is None:
        note += "ชุดเดิมพบ 178 งวด แต่ยังขาดข้อมูลตามทะเบียน จึงยืนยันจำนวนเดิมไม่ได้ "
    if checked and b["meets_180"]:
        note += f"เมื่อเรียงงวดที่นับใหม่ งวดที่ 180 คือ {month(b['month_180'])} ต้องตรวจอายุและการสิ้นสภาพเพิ่ม"
    elif not checked:
        note += "ระบบพักผลการนับและการตรวจเกณฑ์ 180 ไว้จนกว่าจะตรวจข้อขัดแย้งครบ"
    else:
        note += "พบรายการเพิ่ม แต่จำนวนเดือนที่พบยังเท่าเดิม"
    if d["window_added"] == [] and d["window_removed"] == []:
        note += " · รายชื่อ 60 งวดท้ายคงเดิม"
    if parts:
        note += '</p><p class="calc"><b>วิธีสร้างผลต่าง −457.50 บาท</b><br>4 × 1,800 × 6% = +432.00 บาท<br>1 × 14,825 × 6% = −889.50 บาท<br>คิดเฉพาะส่วนจัดสรรสองฝ่ายก่อนปัดในปี 2561 เลือกฐานเพื่อให้ผลต่างตรงกับภาพ ไม่ได้คำนวณยอดสะสมทั้งบัญชี'
    links = "".join(
        f'<a href="{escape(REFS[k]["url"])}" target="_blank" rel="noopener noreferrer">{escape(REFS[k]["title"].split(" หน้า")[0])} ↗</a>'
        for k in refs.split()
    )
    full = sorted(a["trace"].keys() | b["trace"].keys())
    return f"""<article id="c{idx}">
    <div class="kicker">แบบจำลอง {idx:02} / 08</div>
    <h2>{name}</h2><p>{summary}</p>
    <div class="meter"><div class="readout"><strong>178 → {b["observed_count"]}</strong>
    <span>งวดที่พบ ({delta:+d})</span><b class="{status_class}">{status}</b></div>
    {bar()}<p>{note}</p></div>
    <h3>รายการต่างกัน {len(d["touched"])} เดือน</h3>
    {table(d["touched"])}
    <div class="evidence"><strong>หลักฐานที่ใช้แยกกรณีนี้</strong><br>{evidence}</div>
    <details><summary>เปิดประวัติจำลองทั้ง {len(full)} เดือน</summary><div class="scroll">{table(full)}</div></details>
    <details><summary>ที่มาของเกณฑ์ที่ใช้</summary><nav>{links}</nav></details>
    </article>"""


def build():
    keys = ["reversal"] + [k for k in SCENARIOS if k != "reversal"]
    tabs, panels, css = [], [], []
    for n, key in enumerate(keys, 1):
        tabs.append(
            f'<label><input type="radio" name="case" aria-controls="c{n}" {"checked" if n == 1 else ""} id="s{n}"><span><i>{n:02}</i>{SCENARIOS[key][0]}</span></label>'
        )
        panels.append(render_case(key, n))
        css.append(f".grid:has(#s{n}:checked) #c{n}{{display:block}}")
    template = Path(__file__).with_name("review.html").read_text()
    return (
        template.replace("@@TABS@@", "".join(tabs))
        .replace("@@PANELS@@", "".join(panels))
        .replace("@@CSS@@", "".join(css))
    )


if __name__ == "__main__":
    (ROOT / "outputs/month-audit.html").write_text(build(), encoding="utf-8")
