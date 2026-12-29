"""ตัวอย่างอิสระจากเจ้าของภาพ จำลองข้อมูลย้อนหลังหลังหยุดส่งเกินสองปี"""

from .ledger import months, calendar, audit, compare
from .checkpoints import money

BEFORE = "2026-11-30"
AFTER = "2026-12-29"
UPDATE = "2026-12-15"
RESTORED = ["2018-01", "2018-02", "2018-03"]
FIRST = "2008-11"
LAST = "2023-12"

# เปลี่ยนที่มาของสามงวดโดยตรึงเดือนสิ้นสุดงานไว้ในปี 2566
SCENARIOS = {
    "assessed": (
        "หนี้นายจ้าง 3 เดือน",
        "พบแบบรายงานค่าจ้างและหนี้ประเมิน ม.33 ย้อนหลัง แม้นายจ้างยังไม่ส่งเงิน ตรวจสามงวดตามหลักฐานที่พบ",
        "แบบค่าจ้างรายคน รหัสหนี้ประเมิน สถานะและวันครบกำหนดจ่ายค่าจ้าง",
        "SSA AUD67 TOR",
    ),
    "section39": (
        "พบประวัติ ม.39 เดิม",
        "ช่วงเปลี่ยนงานเคยเป็น ม.39 และจ่ายไว้แล้ว สามงวดเดิมเพิ่งเชื่อมกับบัญชี ม.33 เมื่อรวมถูกคนจึงเพิ่มได้",
        "คำสั่งรับสมัครและสิ้นสภาพ ม.39 ใบเสร็จรายเดือน และหลักฐานการเชื่อมบัญชี",
        "SSA G39 B39",
    ),
    "reversal": (
        "เพิ่ม 4 งวด ถอน 1 งวด",
        "กู้คืนสี่งวดที่เคยบันทึกฐานศูนย์ และแก้อีกงวดที่บันทึกค่าจ้างผิดเป็นศูนย์ รวมเพิ่มสามงวด ยอดจัดสรรอาจลดลงพร้อมกัน",
        "แบบแก้ไขต้นทางทั้งห้าเดือน หลักฐานไม่มีค่าจ้าง และสูตรที่หน้าจอใช้จริง",
        "SSA AUD66 PRD R56",
    ),
    "duplicate": (
        "นำส่งซ้ำ 3 รายการ",
        "สามแถวใหม่อ้างถึงรายการเดิมของนายจ้างเดิม ตรวจหลักฐานซ้ำแล้วจึงไม่นับเพิ่ม แม้จำนวนแถวเป็น 181",
        "รหัสใบรับต้นฉบับ รายการซ้ำ และเอกสารตัดยอดซ้ำ",
        "SSA AUD67",
    ),
    "overlap": (
        "นายจ้างอีกแห่งในเดือนเดิม",
        "เพิ่มค่าจ้างจากนายจ้างอีกแห่งสามเดือน รวมฐานแล้วจำกัดเพดาน จำนวนเดือนคงเดิม แม้มี 181 รายการ",
        "ประวัติการจ้างและฐานรายนายจ้าง เปรียบเทียบรหัสเดือนก่อนตัดเพดาน",
        "SSA TOR",
    ),
    "gap39": (
        "ขาดส่ง ม.39 สามเดือน",
        "มีเดือนตามทะเบียนแต่งวดขาดชำระที่ตรวจแล้วไม่สร้างเครดิต ต้องทวนวันสิ้นสภาพตั้งแต่เดือนแรกที่ขาด การไม่มีแถวเพียงอย่างเดียวยังบอกไม่ได้ว่าขาดส่ง",
        "ประวัติรับสมัคร การชำระ วันครบกำหนดหลังผ่อนผัน และคำวินิจฉัย ม.41",
        "SSA G39 B39",
    ),
    "exit": (
        "ลงงวดหลังแจ้งออก",
        "พบรายการอีกสามเดือนที่อยู่นอกทะเบียนนายจ้างเดิม ต้องแยกวันที่บันทึกช้าออกจากงวดค่าจ้างหลังสิ้นสภาพ",
        "วันออกจริง งวดค่าจ้าง วันจ่าย และทะเบียนเริ่มงานใหม่หากมี",
        "SSA AUD67",
    ),
    "peer": (
        "สองระบบแสดงคนละชุด",
        "ทะเบียนที่หนึ่งมีหลักฐาน 181 งวด แต่อีกระบบยังมี 178 ต้องหาสามเดือนที่ไม่ตรงกันก่อนสรุป",
        "ข้อมูลต้นทางทั้งสองระบบ ณ เวลาเดียวกันและประวัติการแก้ไข",
        "AUD68",
    ),
}


def period(start, end, section=33, payer="A"):
    return dict(
        start=start,
        end=end,
        section=section,
        payer=payer,
        proof=f"membership-{payer}-{start}",
    )


def record(
    m, base=12000, *, section=33, payer="A", state="paid", rid=None, recorded=None, **kw
):
    key = rid or f"{payer}-{m}"
    return dict(
        id=key,
        month=m,
        section=section,
        payer=payer,
        state=state,
        base=base,
        proof="source-" + key,
        recorded=recorded or (m + "-28"),
        **kw,
    )


def sample(name):
    if name not in SCENARIOS:
        raise ValueError("unknown scenario")
    # ปฏิทิน 182 เดือน มีช่องว่าง 4 เดือน จึงเริ่มที่ 178
    gaps = set(RESTORED + ["2018-04"])
    periods = [period(FIRST, LAST)]
    if name in ("section39", "gap39"):
        periods = [
            period(FIRST, "2017-12"),
            period("2018-01", "2018-03", 39, "SELF"),
            period("2018-04", LAST),
        ]
    if name == "overlap":
        periods.append(period("2019-01", "2019-03", 33, "B"))
    events = []
    for m in months(FIRST, LAST):
        if m in RESTORED and name in ("section39", "gap39"):
            if name == "section39":
                events.append(
                    record(m, 4800, section=39, payer="SELF", recorded=UPDATE)
                )
            else:
                due = f"2018-{int(m[-2:]) + 1:02}-15"
                events.append(
                    record(
                        m,
                        None,
                        section=39,
                        payer="SELF",
                        state="gap39",
                        due=due,
                        recorded=UPDATE,
                    )
                )
        elif m in gaps:
            events.append(record(m, 0, state="zero"))
        elif name == "reversal" and m == "2018-05":
            events.append(record(m, 14825))
        else:
            events.append(record(m))
    bundle = dict(
        subject="demo-" + name, full_history=True, periods=periods, events=events
    )
    if name in ("assessed", "peer", "reversal"):
        for m in sorted(gaps if name == "reversal" else RESTORED):
            detail = {}
            if name == "assessed":
                detail = dict(
                    state="assessed", wage_report="W-" + m, assessment_id="D-" + m
                )
            events.append(
                record(
                    m,
                    1800 if name == "reversal" else 12000,
                    recorded=UPDATE,
                    rid="new-" + m,
                    supersedes="A-" + m,
                    **detail,
                )
            )
        if name == "reversal":
            events.append(
                record(
                    "2018-05",
                    0,
                    state="zero",
                    rid="revised-May",
                    recorded=UPDATE,
                    supersedes="A-2018-05",
                )
            )
        if name == "peer":
            bundle["peers"] = {
                AFTER: {
                    e["month"]: e["base"]
                    for e in events
                    if e["recorded"] <= BEFORE and e["state"] == "paid"
                }
            }
    if name in ("duplicate", "overlap"):
        for m in months("2019-01", "2019-03"):
            params = (
                dict(state="duplicate", duplicate_of="A-" + m)
                if name == "duplicate"
                else dict(payer="B", base=6500)
            )
            events.append(record(m, rid="extra-" + m, recorded=UPDATE, **params))
    if name == "exit":
        for m in months("2024-01", "2024-03"):
            events.append(record(m, recorded=UPDATE))
    return bundle


def replay(case, day):
    return audit(case, day, peer=case.get("peers", {}).get(day))


def run(case, first, last):
    a, b = replay(case, first), replay(case, last)
    return dict(before=a, after=b, diff=compare(a, b))


def illustration(result):
    """สมมุติเฉพาะ ม.33 งวดปี 2561 คิดส่วนจัดสรรสองฝ่ายก่อนปัด ไม่ประมาณยอดทั้งบัญชี"""
    out = {}
    for m in result["diff"]["touched"]:
        rule = calendar()[m]
        if not m.startswith("2018-") or rule["regional_review"]:
            raise ValueError("outside illustration")
        rate = sum(
            money(rule["child_old_" + party + "_pct"])
            for party in ("employee", "employer")
        )
        a, b = [result[k]["trace"][m]["base"] or 0 for k in ("before", "after")]
        out[m] = dict(
            before=a,
            after=b,
            rate_pct=rate,
            delta=(b - a) * rate / 100,
            ref=rule["rate_refs"],
        )
    return out
