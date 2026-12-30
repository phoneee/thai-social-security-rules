"""แผนภาพตรวจบำนาญครั้งแรกตาม P50 ข้อมูลสังเคราะห์ ไม่มีการสั่งจ่ายจริง"""
import csv
import json
from datetime import date, timedelta
from decimal import Decimal as D, InvalidOperation
from pathlib import Path

import coverage_rules as coverage
from old_age import first_pension, lump_sum_extra, pension_credits
from rules import BASES, SOURCES, explain

ROOT = Path(__file__).resolve().parent
# เอกสารฝ่าย สปส. และยอดรวมธนาคารไม่ยืนยันการเข้าบัญชีรายคนโดยลำพัง
with (ROOT/'data/bank-reports.csv').open(encoding='utf8') as _file:
    SUPPORTING_REPORTS = frozenset(row['report'].upper() for row in csv.DictReader(_file))

COUNTS = (178, 179, 180, 181, 191, 192, 193, 203, 204, 240)
# แต่ละกรณีแยกผลตรวจของ สปส. ออกจากกลไกสมมติสามทางและข้อเสนอ
CASES = [
    dict(id='A1', related='PBS6912', stage='การเลือกงวด',
         discriminate='ถ้าแบบถึงก่อนตัดและอยู่ในชุดนำเข้าแล้ว ให้ตรวจตัวกรองและชุดงวดที่ผู้อนุมัติเห็น ถ้ามาทีหลังให้ตามการคำนวณใหม่',
         name='ข้ามงวดสุดท้าย', month='2025-12', fault=None,
         audit=['AUD66:39', 'AUD67:33', 'AUD68:36'], core=[19, 20, 28],
         finding='ไม่ได้ใช้ค่าจ้างเดือนสุดท้ายในการคำนวณบำนาญ',
         event='ธ.ค. 2568 มีค่าจ้างก่อนสิ้นสภาพ แบบถึงหลังรอบตัด',
         paths=['งวดสุดท้ายยังไม่เข้าชุดข้อมูลที่ส่งให้เว็บ', 'คัดด้วยวันรับเงิน หรือไม่คำนวณใหม่เมื่อแบบมาช้า', 'ปิดเรื่องจากรายงานรอบเก่าก่อนตรวจงวดสุดท้าย'],
         proof='เทียบเดือนทำงาน วันรับแบบ เวลานำเข้า รุ่นข้อมูลบนเว็บ และเวลาที่อนุมัติ',
         guard='ฝ่ายเงินสมทบยืนยันงวดปลายทาง เมื่อมีข้อมูลย้อนหลังให้ถอนผลเดิมจากคิวและคำนวณใหม่',
         edge='ถ้าไม่ได้ทำงานจริงในเดือนสุดท้าย อย่าสร้างงวดจากวันออกเพียงอย่างเดียว'),
    dict(id='A2', related='AC6907:2', stage='การนับงวด',
         discriminate='ถ้าต้นฉบับว่างแต่ข้อมูลนำเข้าเป็นศูนย์ ให้ตรวจการแปลงค่า ถ้าศูนย์ตั้งแต่ต้น ให้ตรวจว่าคัดออกก่อนนับหรือไม่',
         name='นับค่าจ้างศูนย์', month='2025-10', fault=0,
         audit=['AUD66:39'], core=[19, 20, 28],
         finding='นำงวดที่ยอดค่าจ้างเป็นศูนย์เข้าคำนวณ',
         event='ต.ค. 2568 มีแถวข้อมูล แต่ยืนยันค่าจ้างเป็นศูนย์',
         paths=['ต้นทางใช้เลขศูนย์แทนช่องว่างหรือค่าที่รอตรวจ', 'เลือก 60 แถวก่อนตัดศูนย์ หรือนับทุกแถวเป็นเดือน', 'เห็นรายการในประวัติแล้วรับรองโดยไม่ตรวจสถานะค่าจ้าง'],
         proof='เทียบค่าเดิมในแบบ สถานะไม่ทราบหรือศูนย์ที่ยืนยันแล้ว และชุดงวดก่อนเลือก 60 เดือน',
         guard='ฝ่ายสิทธิแยกศูนย์ที่ยืนยันแล้วออกก่อนนับและเลือกงวด ถ้าไม่ทราบให้ติดตามหลักฐาน',
         edge='ค่าจ้างบวกต่ำกว่าขั้นต่ำต้องพิจารณาฐานขั้นต่ำของเดือนนั้น ไม่ใช่ศูนย์'),
    dict(id='A3', related='AC6908:17', stage='การรวมฐาน',
         discriminate='หนึ่งใบรับแต่สองแถว ให้ตามรอบนำเข้า สองใบรับจริง ให้ตามการจัดสรรและการตัดยอดซ้ำก่อนคำนวณ',
         name='ม.39 จ่ายซ้ำ', month='2022-09', fault=9600,
         audit=['AUD66:39', 'AUD67:33'], core=[21, 22, 23],
         finding='ไม่ตัดเงินสมทบ ม.39 ที่จ่ายซ้ำงวดเดียวกันออกจากฐาน',
         event='ก.ย. 2565 ม.39 มีสองใบรับอ้างถึงงวดเดียว',
         paths=['หักบัญชีและชำระเองในงวดเดียวกัน', 'ผูกหนึ่งใบรับกับหนึ่งฐาน จึงได้ฐาน 4,800 สองครั้ง', 'ยังไม่ได้ตรวจยอดเกินและรายการคืนก่อนรับรองฐาน'],
         proof='ตรวจเลขใบรับ ช่องทาง งวดที่จัดสรร สถานะยกเลิกหรือคืน และสิทธิ ม.39',
         guard='ฝ่ายเงินสมทบเก็บใบรับทั้งสอง ใช้ฐาน ม.39 หนึ่งครั้งต่อคนต่องวด แยกส่วนเกินไปกระบวนการคืน',
         edge='จ่ายสองงวดคนละเดือนในวันเดียวกันต้องคงทั้งสองงวด และต้องแยกจาก ม.33 ที่ถูกต้องในเดือนเดียวกัน'),
    dict(id='A4', related='AC6907:2', stage='การเลือกงวด',
         discriminate='ถ้ายืนยันค่าจ้างรายคนแล้วแต่หายตอนจับคู่ใบรับ ให้ทดสอบตัวกรองสถานะชำระ ถ้ามีเพียงยอดประมาณให้ตามแบบรายคน',
         name='ตัดงวดหนี้ประเมิน', month='2025-08', fault=None,
         audit=['AUD67:33'], core=[19, 30, 31],
         finding='ไม่นำงวดค่าจ้างกรณีนายจ้างค้างชำระไปประกอบการวินิจฉัย',
         event='ส.ค. 2568 นายจ้างรายงาน 12,000 บาท ยืนยันหนี้แล้วแต่ยังไม่รับเงิน',
         paths=['มีค่าจ้างในแบบแต่สถานะหนี้ยังไม่เชื่อมถึงลูกจ้าง', 'เลือกเฉพาะงวดที่จับคู่ใบรับเงินสำเร็จ', 'รอนายจ้างชำระก่อนนับงวดแม้มีแบบและยืนยันหนี้แล้ว'],
         proof='เทียบแบบส่วนที่ 2 หลักฐานจ้างและหักสมทบ หนี้รายนายจ้างกับรายละเอียดรายบุคคล',
         guard='เจ้าหน้าที่สิทธิตรวจค่าจ้างที่ยืนยันได้แยกจากงานเร่งรัดหนี้ ชำระภายหลังให้ปรับสถานะงวดเดิม',
         edge='หนี้ประมาณจากงวดก่อนอย่างเดียวไม่ยืนยันค่าจ้างจริงของบุคคล ต้องขอหลักฐานเพิ่ม'),
    dict(id='A5', related='AC6907:2', stage='การรวมฐาน',
         discriminate='เทียบฉบับที่มีผลกับชุดนำเข้า แยกการส่งซ้ำจากฉบับแก้ไขและแบบเพิ่มที่ชอบด้วยหลักฐาน',
         name='นายจ้างส่งซ้ำ', month='2025-07', fault=12000,
         audit=['AUD67:33', 'AUD68:36'], core=[19, 20, 21, 23],
         finding='ไม่หักรายการนำส่งซ้ำของนายจ้างออกก่อนคำนวณ',
         event='ก.ค. 2568 แบบเดิม 6,000 บาทถูกนำเข้าซ้ำ',
         paths=['นายจ้างส่งไฟล์เดิมอีกครั้งหลังไม่ได้ใบตอบรับ', 'นำเข้าแบบเดิมซ้ำ หรือรวมฉบับที่ถูกแทนที่กับฉบับแก้ไข', 'รับรองทั้งสองฉบับโดยไม่ตรวจประวัติการแก้แบบ'],
         proof='ตรวจเลขแบบ นายจ้าง สาขา แถวต้นทาง รุ่น และความสัมพันธ์กับแบบแก้ไขหรือแบบเพิ่มเติม',
         guard='ระบบรับแบบต้องให้ผลเดิมเมื่อส่งซ้ำ เก็บประวัติฉบับเก่า ให้เจ้าหน้าที่แยกการแก้แทนกับการเพิ่มจริง',
         edge='คน เดือน และยอดเท่ากันจากคนละนายจ้างเป็นคนละสิทธิในฐานค่าจ้าง ดู A7'),
    dict(id='A6', related='PRD69', stage='การตรวจข้อขัดแย้ง',
         discriminate='ตรวจลำดับเวลาแจ้งออก รับแบบ และวินิจฉัย การกลับเข้า ม.33 ภายหลังรับบำนาญต้องแยกไปตรวจ SPDR01038',
         name='งวดขัดวันแจ้งออก', month='2026-01', fault=12000,
         audit=['AUD67:33'], core=[10, 11, 16, 19],
         finding='ข้อมูลสมทบขัดกับวันแจ้งออก และไม่มีการหาข้อเท็จจริงก่อนสั่งจ่าย',
         event='แจ้งออก ธ.ค. 2568 แต่มีงวด ม.ค. 2569 สมมติว่าตรวจแล้วเป็นรายการผิดคน',
         paths=['ลงงวดผิดคนหรือวันสิ้นสุดการจ้างยังไม่แก้', 'ตรวจเฉพาะวันยื่นแบบโดยไม่เทียบเดือนทำงานกับช่วงจ้าง', 'ยืนยันยอดทั้งที่ข้อขัดแย้งยังไม่ยุติ'],
         proof='เทียบช่วงจ้างทุกราย แบบแจ้งออก ฉบับแก้ไข เดือนที่ทำงานจริง และวันรับเงิน',
         guard='ฝ่ายทะเบียนพักเฉพาะข้อขัดแย้ง ถ้าผิดคนให้แก้ที่มา ถ้าทำงานจริงให้แก้วันสิ้นสภาพและตรวจวันเริ่มสิทธิใหม่',
         edge='แบบยื่นหลังออกอาจเป็นค่าจ้างของงวดก่อนออก ต้องแยกวันส่งออกจากเดือนทำงาน'),
    dict(id='A7', related='ACC59:230', stage='การกระทบยอด',
         discriminate='ถ้าสองระบบรับข้อมูลครบพร้อมกัน ให้เทียบฐานก่อนรวมและก่อนตัดเพดาน ถ้าอ่านคนละรอบให้เทียบใหม่ ณ จุดตัดเดียวกัน',
         name='ฐานค่าจ้างไม่ครบ', month='2025-06', fault=6000,
         audit=['AUD68:36'], core=[10, 19, 21, 28],
         finding='ไม่ได้ตรวจให้ฐาน Sapiens กับเว็บบำนาญตรงกัน พบการใช้ฐานไม่ครบ',
         event='มิ.ย. 2568 มีนายจ้างจริงสองราย รายละ 6,000 บาท เว็บเห็นเพียงรายเดียว',
         paths=['แบบอีกสาขาหรืออีกรายเข้าช้ากว่ารอบเชื่อมข้อมูล', 'ใช้คนและเดือนเป็นกุญแจเขียนทับนายจ้างเดิม หรือคัดซ้ำด้วยยอด', 'ตรวจเพียงจำนวนเดือนซึ่งเท่ากันทั้งสองระบบ'],
         proof='เทียบฐานสองระบบกับรุ่นที่อนุมัติ ตามรายงานคำสั่งและผลอนุมัติหรือส่งกลับ เช่น SPDR01003 และ SPDR02001 ในระบบเดิม',
         guard='ระบบเชื่อมข้อมูลรวมทุกรายที่ยืนยันก่อนเทียบเพดาน ให้ผู้วินิจฉัยเห็นรายการที่ขาดและรับรองหลังแก้',
         edge='แม้ยอดชนเพดานจนบำนาญเท่ากัน ต้องตรวจความครบถ้วนของหลักฐานสองฝั่ง'),
]


def ledger(n, falling):
    # จบ ธ.ค. 2568 มีหนึ่งงวดศูนย์ รายการซ้ำเก็บเฉพาะในแบบจำลองด้านผิด
    months = [f'{y:04}-{m+1:02}' for y, m in
              (divmod(2025 * 12 + 11 - i, 12) for i in range(n+1))]
    months.remove('2025-10')
    wages = dict.fromkeys(months, 12000)
    wages[months[0]], wages[months[60]] = (6000, 15000) if falling else (15000, 6000)
    wages['2025-07'] = 6000
    rows = [(m, 33, w) for m, w in wages.items() if m not in ('2025-06', '2022-09')]
    return pension_credits(rows + [('2025-06', 33, 6000), ('2025-06', 33, 6000),
                                    ('2022-09', 39, None), ('2025-10', 33, 0)])


def preview(credits):
    """จำลองสิ่งที่เกิดเมื่อข้ามการตรวจ ห้ามใช้ผลฝั่งผิดอนุมัติสิทธิ"""
    count = len(credits)
    last = sorted(credits)[-60:]
    total = sum(credits[m] for m in last)
    pct = D('20') + D('1.5') * ((count-180)//12) if count >= 180 else None
    raw = max(D(720), total*pct/6000) if pct else None
    return dict(count=count, total=int(total), rate=str(pct) if pct else None,
                raw=format(raw, 'f') if raw is not None else None)


def ledger_differences(confirmed, used):
    """เทียบฐานรายงวดก่อนเลือก 60 เดือน แยกเดือนขาด ศูนย์ และค่าที่ไม่ทราบ"""
    changes = {}
    for month in sorted(confirmed.keys() | used.keys()):
        if any(month in ledger and ledger[month] is None for ledger in (confirmed, used)):
            changes[month] = 'unknown'
        elif month not in used:
            changes[month] = 'missing'
        elif month not in confirmed:
            changes[month] = 'extra'
        elif confirmed[month] != used[month]:
            changes[month] = 'changed'
    return changes


def simulate(case, count, falling):
    clean = ledger(count, falling)
    verified, = first_pension(clean, insurance_end_month='2025-12',
                              age55_month='2026-02', december_1998=False)
    baseline = preview(clean)
    assert baseline['raw'] == (format(verified['monthly_raw'], 'f')
                               if verified['monthly_raw'] is not None else None)
    altered = clean.copy()
    m = case['month']
    if case['fault'] is None:
        del altered[m]
    else:
        altered[m] = D(case['fault'])
    def window(x):
        return set(sorted(x)[-60:])
    return dict(before=baseline, after=preview(altered), changes=ledger_differences(clean, altered),
                correct=int(clean[m]) if m in clean else None,
                entered=sorted(window(altered)-window(clean)), left=sorted(window(clean)-window(altered)))


def maintenance_followup(*, first, through, estimated_days):
    """หาเดือนที่ต้องตามเอกสาร ไม่อนุมานระยะเวลาตามข้อ 10.4 จากวันเปิดและปิด"""
    if estimated_days is not None and (type(estimated_days) is not int or estimated_days < 0):
        raise ValueError('ระบุจำนวนวันที่ประเมินหรือ None')
    start, end = date.fromisoformat(first), date.fromisoformat(through)
    if end < start:
        raise ValueError('ช่วงติดตามย้อนกลับ')
    def index(d):
        return 12 * d.year + d.month - 1
    months = [f'{i//12:04}-{i%12+1:02}' for i in range(index(start), index(end)+1)]
    return dict(work_months=months,
                plan_104=None if estimated_days is None else estimated_days > 30,
                check_contract=start.year != 2025 or end.year != 2025)


def _satang(value):
    if isinstance(value, (bool, float)):
        raise ValueError('ระบุยอดตามหลักฐานแบบทศนิยม')
    try:
        amount = D(str(value))
        if amount.is_finite() and amount == amount.quantize(D('.01')):
            return amount
    except InvalidOperation:
        pass
    raise ValueError('ยอดต้องเป็นจำนวนเต็มสตางค์')


def source_ledger(rows):
    """หนึ่งคน ณ จุดตัดเดียวกัน หนึ่งรายการต่อแหล่งที่ตรวจแล้วก่อนรวมและตัดเพดาน"""
    entries = {}
    for month, section, source, wage in rows:
        if not isinstance(source, str) or not source.strip():
            raise ValueError('ขาดรหัสแหล่งข้อมูล')
        key = month, section, source.strip()
        if key in entries:
            raise ValueError('ต้องตรวจรายการซ้ำหรือฉบับแก้ก่อนรวม')
        if section == 39 and wage is not None:
            raise ValueError('ไม่กรอกค่าจ้าง ม.39')
        entries[key] = None if section == 39 else _satang(wage)
    credits = pension_credits((m, section, amount) for (m, section, _), amount in entries.items())
    return entries, credits


def review_month(month, employers, *, m39):
    """งวดสิทธิเดียว รับ (รหัสนายจ้างที่กระทบยอดแล้ว, ค่าจ้าง, ขอบเขตอัตรา) และผลตรวจ ม.39

    จำลองยอดหักลูกจ้าง ม.33 แยกรายตาม ม.46/48 ไม่ใช่ยอดหักจริงหรือยอดคืน
    after_end ใช้เมื่อยืนยันว่าเงินไม่ใช่ของงวดที่มีสิทธิ ไม่อนุมานจากวันรับชำระ
    """
    if m39 not in ('none', 'confirmed', 'pending', 'after_end', 'confirmed_with_duplicate'):
        raise ValueError('ต้องระบุผลตรวจสิทธิงวด ม.39')
    employers = list(employers)
    rows = [(month, 33, ref, wage) for ref, wage, _ in employers]
    if m39 in ('confirmed', 'confirmed_with_duplicate'):
        rows.append((month, 39, 'voluntary', None))
    if not employers and m39 == 'none':
        raise ValueError('ไม่มีข้อมูลให้ตรวจ')
    # ตรวจงวดแม้เหลือเพียงใบเสร็จที่ยังไม่ยืนยันหรือถูกตัดออก
    if month not in BASES or month <= '1998-12':
        raise ValueError('ตรวจเฉพาะงวดในทะเบียนตั้งแต่ ม.ค. 2542')
    entries, credits = source_ledger(rows)
    withheld = {}
    bases = D(0)
    for ref, _, scope in employers:
        ref = ref.strip()
        wage = entries[month, 33, ref]
        if not wage:
            continue
        record = explain(month, wage, scope)
        withheld[ref] = record['employee']['payable']
        bases += record['base']
    checks = []
    if len(withheld) > 1 and bases > D(BASES[month]['max']):
        checks.append('1-23/2')
    if m39 in ('after_end', 'confirmed_with_duplicate'):
        checks.append('1-23/3')
    return dict(employee33=withheld, credits=None if m39 == 'pending' else credits,
                review_forms=checks)


def month_examples():
    for month, wages, status in [
        ('2025-12', [6010, 6010], 'none'),
        ('2025-12', [12000, 8000], 'none'),
        ('2026-01', [12000, 8000], 'none'),
        ('2025-12', [6000], 'pending'),
        ('2025-12', [6000], 'confirmed'),
        ('2025-12', [6000], 'after_end'),
        ('2025-12', [], 'confirmed_with_duplicate'),
    ]:
        employers = [(str(i), wage, 'general') for i, wage in enumerate(wages)]
        r = review_month(month, employers, m39=status)
        credits = r['credits']
        yield dict(month=month, wages33=' + '.join(map(str, wages)), status39=status,
                   employee33=' + '.join(map(str, r['employee33'].values())),
                   pension_base=None if credits is None else str(credits.get(month, 0)),
                   count=None if credits is None else len(credits),
                   review_forms=' | '.join(r['review_forms']))


def check_sources(confirmed_rows, used_rows, *, award, proposed, transfers):
    """ตรวจแหล่งก่อนรวมงวด แม้ฐานชนเพดานทั้งสองชุด"""
    expected, confirmed = source_ledger(confirmed_rows)
    actual, used = source_ledger(used_rows)
    result = order_alerts(confirmed, used, award=award, proposed=proposed, transfers=transfers)
    result['missing_sources'] = sorted(expected.keys() - actual.keys())
    result['extra_sources'] = sorted(actual.keys() - expected.keys())
    result['changed_sources'] = sorted(k for k in expected.keys() & actual.keys()
                                       if expected[k] != actual[k])
    if expected != actual:
        result['flags'].add('source_review')
    return result


def display_example(month):
    """ตัวอย่าง ม.33 ฐาน 15,000 บาทตาม PRD69 แยกยอดหน้าจอจากส่วนเพิ่มตามกฎหมาย"""
    if month not in ('2022-05', '2022-06', '2022-07'):
        raise ValueError('ตัวอย่างเฉพาะช่วงลดอัตรา พ.ค.–ก.ค. 2565')
    result = explain(month, 15000, 'general')
    employee, employer = (result[k]['allocation_raw']['child_old'] for k in ('employee', 'employer'))
    base = result['base']
    old = base * D('.06')
    return dict(month=month, old_display=str(old), employee=str(employee), employer=str(employer),
                reduced_display=str(employee+employer), delta=str(employee+employer-old),
                conditional_extra=str(lump_sum_extra(month, base)['extra_raw']),
                pension_base=str(pension_credits([(month, 33, base)])[month]))


def order_alerts(confirmed, used, *, award, proposed, transfers):
    """หนึ่งสิทธิต่องวดเดียวหรือเงินก้อนเดียว รายการโอนต้องเป็นของสิทธินี้เท่านั้น"""
    changes = ledger_differences(confirmed, used)
    flags = set()
    if changes or not confirmed:
        flags.add('basis_review')
    award, proposed = _satang(award), _satang(proposed)
    if min(award, proposed) < 0:
        raise ValueError('ไม่ใช้ยอดติดลบแทนรายการคืน')
    seen = {}
    settled = D(0)
    for ref, status, value in transfers:
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError('ต้องมีเลขอ้างอิงธนาคาร')
        amount = _satang(value)
        if amount <= 0:
            raise ValueError('ยอดธุรกรรมต้องเป็นบวก')
        if ref in seen:
            if seen[ref] != (status, amount):
                flags.add('reconcile_bank')
            continue  # รับผลเดิมซ้ำไม่เพิ่มยอด
        seen[ref] = (status, amount)
        if status == 'settled':
            settled += amount
        else:
            flags.add('reconcile_bank')
    if 'reconcile_bank' in flags:
        return dict(changes=changes, flags=flags, settled=None, remaining=None)
    if settled + proposed > award:
        flags.add('excess')
    if settled >= award > 0 and proposed > 0:
        flags.add('duplicate_risk')
    return dict(changes=changes, flags=flags, settled=settled, remaining=award-settled)


def payment_gate(*, reconciled, current, approved, status):
    """ข้อเสนอควบคุมคำสั่งเดิม ผลลัพธ์เป็นงานที่ต้องทำ ห้ามใช้เป็นคำสั่งโอน"""
    if any(type(v) is not bool for v in (reconciled, current, approved)):
        raise ValueError('ต้องยืนยันสถานะด้วยค่า boolean')
    if status == 'settled':
        return 'closed' if reconciled and current and approved else 'review_difference'
    if status in ('sent', 'unknown'):
        return 'reconcile_bank'
    if status == 'returned':
        return 'review_return'
    if status != 'draft':
        raise ValueError(status)
    if not reconciled or not current:
        return 'hold'
    return 'review_order' if approved else 'await_approval'


def refund_10188():
    """ทวนเฉพาะข้อเท็จจริงฎีกา 10188/2558 ไม่ประมาณเงินคืนจากยอดในแอป"""
    monthly = D(750)  # ยอดหักต่อรายและยอดที่ต้องจ่ายต่อเดือนตามข้อเท็จจริงในคดี
    for m in range(1, 13):
        withheld = monthly * 2
        excess = withheld - monthly
        yield dict(source_id='RJ58', month=f'2005-{m:02}', withheld=withheld, due=monthly,
                   requested=excess, initial_order=excess if m > 4 else D(0),
                   additional_judgment=excess if m <= 4 else D(0), bank_settled=None)


def _ref(record, field):
    value = record.get(field)
    return value.strip() if isinstance(value, str) else ''


def pension_offset_2557(award, recovery):
    """ทวนบำนาญตาม ว37/2557 ก่อนค่าธรรมเนียม เฉพาะยอด W ที่ตรวจแล้ว"""
    award, recovery = _satang(award), _satang(recovery)
    if award <= 0 or recovery < 0:
        raise ValueError('ต้องมียอดสิทธิบวกและหนี้ที่ยืนยันแล้วไม่ติดลบ')
    offset = min(award, recovery)
    return dict(route='office' if recovery else 'central', offset=offset,
                net_benefit=award-offset, remaining_debt=recovery-offset)


def gsb_batch_2558(sent, credited, failed, *, returned_to_fund=None):
    """กระทบหนึ่งชุดส่งออมสิน ต.ค. 2558 ข้อ 9–12 ใช้รหัสแทนผู้รับและบัญชี

    แต่ละแถวคือ (เลขรายการ, ผู้รับ, บัญชี, ยอดตามรายการส่ง) หลังจับคู่หลักฐาน
    failed ระบุจำนวนที่โอนไม่ได้ ไม่ใช่จำนวนเงินเข้าบัญชีผู้รับ
    """
    def index(rows):
        result = {}
        for payment, payee, account, amount in rows:
            if not all(isinstance(v, str) and v.strip() for v in (payment, payee, account)):
                raise ValueError('ขาดรหัสรายการ ผู้รับ หรือบัญชี')
            payment, value = payment.strip(), _satang(amount)
            if payment in result or value <= 0:
                raise ValueError('ตรวจรายการซ้ำและยอดส่งก่อนรวมชุด')
            result[payment] = (payee.strip(), account.strip(), value)
        return result

    orders, ok, bad = map(index, (sent, credited, failed))
    if not orders:
        raise ValueError('ไม่มีรายการส่งให้ตรวจ')
    if ok.keys() & bad.keys():
        raise ValueError('เลขเดียวกันปรากฏทั้งผลสำเร็จและไม่สำเร็จ')
    results = ok | bad
    mismatch = {k for k in orders.keys() & results.keys() if orders[k] != results[k]}
    missing, extra = orders.keys() - results.keys(), results.keys() - orders.keys()
    returned = None if returned_to_fund is None else _satang(returned_to_fund)
    if returned is not None and returned < 0:
        raise ValueError('ยอดคืนกองทุนต้องไม่ติดลบ')
    summary = dict(missing=sorted(missing), extra=sorted(extra), mismatch=sorted(mismatch),
                   credited=None, failed=None, admin_fee=None, return_gap=None)
    if missing or extra or mismatch:
        return summary
    failed_amount = sum((v for _, _, v in bad.values()), D(0))
    summary.update(credited=sum((v for _, _, v in ok.values()), D(0)), failed=failed_amount,
                   admin_fee=D(4) * len(ok),
                   return_gap=None if returned is None else failed_amount-returned)
    return summary


def _hold_pending(record):
    # ข้อ 2.10–2.11 ใน ACC59 มีรายงานอายัดแยกจากผลโอน
    return 'hold_status' in record and record['hold_status'] != 'clear'


def _item_evidence(record):
    return (record.get('report_level', 'transaction') == 'transaction' and
            _ref(record, 'report_code').upper() not in SUPPORTING_REPORTS)


def reconcile_order(order, bank_reports):
    """ตรวจคำสั่งจ่ายครั้งเดียวเต็มจำนวน ณ จุดตัดเดียวกัน ใช้รหัสแทนตัวบุคคล"""
    if order.get('approved') is not True:
        return 'check_decision'
    if order.get('finance_approved') is not True:
        return 'check_finance'
    if _hold_pending(order):
        return 'review_hold'
    keys = ('order_ref', 'payment_ref', 'payee_ref')
    if not all(_ref(order, k) for k in keys) or not _ref(order, 'benefit'):
        return 'check_reference'
    if order.get('ordered') in (None, '') or _satang(order['ordered']) <= 0:
        return 'check_amount'
    # ต้องดูทั้งเลขคำสั่งและเลขโอน จึงพบการใช้เลขซ้ำหรือจ่ายครั้งที่สอง
    reports = [b for b in bank_reports if any(_ref(b, k) == _ref(order, k) for k in keys[:2])]
    if not reports:
        return 'await_bank'
    for b in reports:
        if any(_ref(b, k) != _ref(order, k) for k in keys):
            return 'check_reference'
        if _hold_pending(b):
            return 'review_hold'
        if not _item_evidence(b):
            return 'check_reference'
        if 'account_ref' in b or 'account_ref' in order:
            if not _ref(b, 'account_ref') or _ref(b, 'account_ref') != _ref(order, 'account_ref'):
                return 'check_reference'
        if 'section' in b and 'section' in order and b['section'] != order['section']:
            return 'check_reference'
        if b.get('benefit', order['benefit']) != order['benefit']:
            return 'check_reference'
        if b.get('transfer') in (None, '') or _satang(b['transfer']) != _satang(order['ordered']):
            return 'check_amount'
    if any(b.get('settlement') != 'settled' for b in reports):
        return 'reconcile_bank'
    # การแจ้งผลเดิมซ้ำยังเป็นธุรกรรมเดียว ต่างจากเลขรายการธนาคารคนละเลข
    if len({_ref(b, 'transaction_ref') for b in reports}) > 1:
        return 'review_history'
    return 'matched'


def reconcile_lump_report(order, sso_reports, bank_reports):
    """ตรวจแถวที่จับคู่ไว้แล้ว รวมผลตรวจอายัด ณ วันตัดยอด ตามแบบข้อมูลของงานวิจัย"""
    keys = ('order_ref', 'payment_ref', 'payee_ref', 'account_ref')
    if order.get('benefit') != 'lump_sum' or order.get('section') not in (33, 39):
        return 'check_benefit'
    if not all(_ref(order, k) for k in keys):
        return 'check_reference'
    rows = [r for r in sso_reports if any(_ref(r, k) == _ref(order, k) for k in keys[:2])]
    if not rows:
        return 'await_report'
    for row in rows:
        if any(_ref(row, k) != _ref(order, k) for k in keys):
            return 'check_reference'
        if any(row.get(k, order[k]) != order[k] for k in ('section', 'benefit')):
            return 'check_benefit'
        if row.get('report_level') != 'transaction':
            return 'check_report'
    if len(rows) != 1:
        return 'review_history'
    report = rows[0]
    code = _ref(report, 'report_code').upper()
    if code not in ('SPDLR02006', 'SPDLR02008'):
        return 'check_report'
    if report.get('amount') in (None, '') or order.get('ordered') in (None, ''):
        return 'check_amount'
    if _satang(report['amount']) != _satang(order['ordered']):
        return 'check_amount'
    if code == 'SPDLR02008':
        return 'review_failed'
    if report.get('settlement') not in (None, '', 'settled'):
        return 'review_history'
    if report.get('hold_status') != 'clear':
        return 'review_hold'
    return reconcile_order(order, bank_reports)


def trace_outstanding(snapshot, order, sso_reports, bank_reports):
    """B03 ตรวจเฉพาะการจ่ายเต็มครั้งเดียวหลัง SPDLR01024 ที่สอบทานประวัติแล้ว"""
    if _ref(snapshot, 'report_code').upper() != 'SPDLR01024':
        return 'check_report'
    for key in ('order_ref', 'payee_ref', 'insured_ref'):
        if not _ref(snapshot, key) or _ref(snapshot, key) != _ref(order, key):
            return 'check_reference'
    if snapshot.get('section', order.get('section')) != order.get('section'):
        return 'check_benefit'
    if any(snapshot.get(k) in (None, '') for k in ('principal', 'total_return', 'total')):
        return 'check_amount'
    principal, interest, total = (_satang(snapshot[k]) for k in ('principal', 'total_return', 'total'))
    if principal <= 0 or interest < 0 or principal + interest != total:
        return 'check_amount'
    # ผู้ตรวจยืนยันลำดับเวลา รุ่นคำสั่ง และไม่มีหักหนี้/โอนกลับ/จ่ายซ้ำ
    if snapshot.get('history_verified') is not True or snapshot.get('disposition') != 'full_payment':
        return 'review_history'
    if order.get('ordered') in (None, '') or _satang(order['ordered']) != total:
        return 'check_amount'
    bank_reports = list(bank_reports)
    if sum(_ref(row, 'order_ref') == _ref(order, 'order_ref') for row in bank_reports) > 1:
        return 'review_history'
    return reconcile_lump_report(order, sso_reports, bank_reports)


def claim_rule(section, filed):
    """ระเบียบ/แบบที่ตรวจได้ ณ วันส่งลงทะเบียน ใช้กับคำขอชราภาพเท่านั้น"""
    if section in (33, 39):
        rules = [(date(2026, 5, 1), 'RC69'), (date(2025, 12, 19), 'RC68'),
                 (date(2022, 10, 3), 'RC65B'), (date(2022, 6, 13), 'RC65')]
    elif section == 40:
        # REQ40B เปลี่ยนเฉพาะแบบ ข้อ 5 ของ REQ40J ยังใช้ต่อ
        rules = [(date(2026, 5, 8), 'REQ40B'), (date(2023, 3, 15), 'REQ40J')]
    else:
        return None
    return next((code for start, code in rules if start <= filed), None)


def registered_claim(*, section, postmark, received_on, rule=None, entitled_on=None):
    """ตรวจวันยื่นก่อนเทียบกำหนดเวลา ไม่ใช้วันรับของสำนักงานเลือกแบบ"""
    if section not in (33, 39, 40):
        return dict(status='review_rule')
    if not postmark:
        return dict(status='verify_postmark')
    filed = date.fromisoformat(postmark)
    if filed > date.fromisoformat(received_on):
        return dict(status='review_dates')
    actual = claim_rule(section, filed)
    if actual is None:
        return dict(status='review_rule')
    if rule is not None and rule != actual:
        current = 'REQ40B' if section == 40 else 'RC69'
        return dict(status='review_previous_filing' if rule == current else 'review_rule')
    result = dict(status='filed', filed_on=filed.isoformat())
    if entitled_on is not None:
        from after_award import nominal_two_years, section56
        start = date.fromisoformat(entitled_on)
        if start > filed:
            return dict(status='review_dates')
        if section != 40:
            result['window'] = section56(stage='claim', start=entitled_on, checked_on=postmark)
        elif start < date(2023, 3, 15):
            result['window'] = dict(status='review_transition')
        else:
            due = nominal_two_years(start)
            result['window'] = dict(status='review_late' if filed > due else 'within_window',
                                    nominal_due=due.isoformat())
    return result


def review_notice3(*, received, checked_on, response):
    """OFF67 เอกสาร 3 นับวันตอบหนังสือเตือนเท่านั้น ไม่ถือความเงียบเป็นคำยินยอม"""
    if response not in ('consent', 'object', 'silent', 'unknown'):
        raise ValueError('ตรวจผลตอบหนังสือ')
    if received is None:
        return dict(status='verify_delivery')
    start, checked = date.fromisoformat(received), date.fromisoformat(checked_on)
    if checked < start:
        raise ValueError('ตรวจวันรับและวันตัดข้อมูล')
    due = start + timedelta(days=30)
    status = {'consent': 'verify_consent', 'object': 'review_objection', 'unknown': 'verify_response',
              'silent': 'review_silence' if checked > due else 'await_reply'}
    return dict(status=status[response], nominal_due=due.isoformat())


def _voucher_status(order, voucher):
    if any(not _ref(order, k) or _ref(order, k) != _ref(voucher, k)
           for k in ('order_ref', 'payment_ref', 'payee_ref', 'account_ref', 'voucher_ref')):
        return 'check_reference'
    if (voucher.get('section', order.get('section')) != order.get('section')
            or voucher.get('benefit', order.get('benefit')) != order.get('benefit')):
        return 'check_benefit'
    if voucher.get('status') != 'issued' or voucher.get('history_verified') is not True:
        return 'review_history'
    if not _ref(voucher, 'paid_on') or not _ref(voucher, 'posted_on'):
        return 'review_history'
    paid = date.fromisoformat(voucher['paid_on'])
    posted = date.fromisoformat(voucher['posted_on'])
    if posted < paid or (posted > paid and voucher.get('manual_verified') is not True):
        return 'review_history'
    if (voucher.get('amount') is None or order.get('ordered') is None
            or _satang(voucher['amount']) != _satang(order['ordered'])):
        return 'check_amount'
    return 'matched'


def _bank_children(orders, vouchers, bank, reports, sheets):
    transactions = {_ref(b, 'transaction_ref') for b in bank}
    if ('' in transactions or len(transactions) != len(bank) or len(bank) != len(orders)
            or any(_ref(b, 'transaction_ref') == _ref(b, 'parent_ref') for b in bank)):
        return False
    by_payment = {_ref(b, 'payment_ref'): _ref(b, 'transaction_ref') for b in bank}
    by_child = {_ref(b, 'transaction_ref'): b for b in bank}
    children = {_ref(b, 'order_ref'): _ref(b, 'transaction_ref') for b in bank}
    for row in orders + vouchers + reports + sheets:
        child = children.get(_ref(row, 'order_ref'))
        if not child or ('transaction_ref' in row and _ref(row, 'transaction_ref') != child):
            return False
        if 'parent_ref' in row and _ref(row, 'parent_ref') != _ref(by_child[child], 'parent_ref'):
            return False
    for row in orders + vouchers + reports:
        if ('transaction_ref' in row and _ref(row, 'transaction_ref') != by_payment.get(_ref(row, 'payment_ref'))):
            return False
    return True


def _full_vouchers(orders, vouchers, bank, reports, sheets):
    """ชุดจ่ายเต็มครั้งเดียว รหัสทุกตัวต้องแยกธนาคาร/สำนักงานไว้แล้ว"""
    by_ref = {_ref(v, 'voucher_ref'): v for v in vouchers}
    refs = {_ref(o, 'voucher_ref') for o in orders}
    if (not refs or '' in refs or refs != set(by_ref)
            or len(refs) != len(orders) or len(refs) != len(vouchers)):
        return False
    by_order = {_ref(o, 'order_ref'): _ref(o, 'voucher_ref') for o in orders}
    for row in bank + reports + sheets:
        if ('voucher_ref' in row and _ref(row, 'voucher_ref') != by_order.get(_ref(row, 'order_ref'))):
            return False
    return all(_voucher_status(o, by_ref[_ref(o, 'voucher_ref')]) == 'matched' for o in orders)


def trace_offset_transfer(balance, order, voucher, bank_reports, *, fee, fee_verified):
    """ตรวจยอดคงเหลือหลังหักที่จ่ายผ่านธนาคารครั้งเดียว ใช้ข้อมูลที่ผูกกับชุดคำสั่งแล้ว"""
    if balance.get('status') != 'notify_balance':
        return 'no_payable_balance'
    if order.get('offset_applied') is not True:
        return 'review_history'
    if fee_verified is not True or fee is None:
        return 'verify_fee'
    charge, due = _satang(fee), _satang(balance['outstanding'])
    if charge < 0 or charge >= due or order.get('ordered') is None or _satang(order['ordered']) != due - charge:
        return 'check_amount'
    if order.get('section') not in (33, 39) or order.get('benefit') != 'lump_sum':
        return 'check_benefit'
    status = _voucher_status(order, voucher)
    if status != 'matched':
        return status
    if order.get('hold_status') != 'clear':
        return 'review_hold'
    bank_reports = list(bank_reports)
    for b in bank_reports:
        if _ref(b, 'payment_ref') == _ref(order, 'payment_ref') and not _ref(b, 'transaction_ref'):
            return 'check_reference'
    result = reconcile_order(order, bank_reports)
    return 'net_matched' if result == 'matched' else result


def pending_offset(orders, recovery, *, claim, same_person, marked_w, demand_ar,
                   consent=False, consent_request_ar=False, revised_order=False,
                   cross_office, coordinated=False):
    """OFF67 ข้อ 1 ตรวจยอดรวมคำสั่งของบุคคลเดียวหลังตรวจขอบเขตและเอกสาร ไม่สั่งหัก"""
    filed = date.fromisoformat(claim)
    refs = set()
    total = D(0)
    for ref, amount in orders:
        value = _satang(amount)
        if not isinstance(ref, str) or not ref.strip() or ref.strip() in refs or value <= 0:
            raise ValueError('ตรวจคำสั่งค้างจ่ายและยอดซ้ำ')
        refs.add(ref.strip())
        total += value
    debt = _satang(recovery)
    if not refs or debt <= 0:
        raise ValueError('ต้องมีทั้งเงินเกินสิทธิและเงินค้างจ่าย')
    if same_person is not True or marked_w is not True or demand_ar is not True:
        return dict(status='review_recovery')
    if filed < date(2022, 6, 13):
        if consent_request_ar is not True or consent is not True:
            return dict(status='await_consent')
    elif revised_order is not True and consent is not True:
        return dict(status='await_document')
    if cross_office is not False and (cross_office is not True or coordinated is not True):
        return dict(status='coordinate_offices')
    offset = min(total, debt)
    return dict(status='notify_balance' if total > debt else 'collect_debt' if debt > total else 'balanced',
                offset=offset, outstanding=total-offset, debt=debt-offset)


def collection_review(*, transferred_to_fund, legally_notified, received, checked_on, period_verified=False):
    """OFF67 ข้อ 2 สอบทานเฉพาะกรณียังไม่รับเงิน ไม่ตีความ AR หายว่าไม่เคยแจ้ง"""
    from after_award import section56
    if type(transferred_to_fund) is not bool or type(legally_notified) is not bool:
        return 'investigate_notice'
    if not legally_notified:
        if received is not None:
            return 'investigate_notice'
        return 'review_repayment' if transferred_to_fund else 'serve_notice'
    clock = section56(stage='collect', start=received, checked_on=checked_on)['status']
    if clock != 'review_fund':
        return 'review_early_transfer' if transferred_to_fund and clock == 'within_window' else clock
    # ใช้วันครบกำหนดเบื้องต้นอย่างเดียวชี้ขาดไม่ได้ เช่น กรณีวันหยุด
    if transferred_to_fund and period_verified is not True:
        return 'verify_period'
    return 'refusal_appealable' if transferred_to_fund else 'review_fund'


def linked_paid_methods(calculations, orders, bank_reports, *, sso_reports=None, require_all=False):
    """เทียบเฉพาะใบคำนวณที่เชื่อมกับคำสั่งและผลธนาคารแบบหนึ่งต่อหนึ่งได้"""
    def unique(rows, key):
        result = {}
        for r in rows:
            ref = _ref(r, key)
            if not ref:
                continue
            if ref in result:
                raise ValueError('ตรวจเลขอ้างอิงซ้ำหรือฉบับแก้ก่อนเทียบ')
            result[ref] = r
        return result

    orders, reports = list(orders), list(bank_reports)
    details = None if sso_reports is None else list(sso_reports)
    by_order = unique(orders, 'order_ref')
    unique(orders, 'payment_ref')
    verified = []
    calculations = list(calculations)
    for ref, sheet in unique(calculations, 'order_ref').items():
        order = by_order.get(ref)
        if not order or sheet.get('kind') != 'calculation' or sheet.get('benefit') != 'lump_sum':
            continue
        if order.get('benefit') != 'lump_sum' or order.get('section') != sheet.get('section'):
            continue
        if _ref(order, 'payee_ref') != _ref(sheet, 'payee_ref'):
            continue
        if _ref(sheet, 'payment_ref') and _ref(sheet, 'payment_ref') != _ref(order, 'payment_ref'):
            continue
        if sheet.get('settlement') not in (None, '', 'settled'):
            continue
        if 'account_ref' in sheet and (not _ref(sheet, 'account_ref') or
                                       _ref(sheet, 'account_ref') != _ref(order, 'account_ref')):
            continue
        # ยอดสุทธิหลังหักไม่ใช่ยอดสิทธิเต็ม แม้ธนาคารยืนยันแล้ว
        if order.get('offset_applied', False) is not False:
            continue
        if 'outstanding_snapshot' in order:
            if details is None or not isinstance(order['outstanding_snapshot'], dict):
                continue
            snap = order['outstanding_snapshot']
            status = trace_outstanding(snap, order, details, reports)
            if status == 'matched':
                if (sheet.get('return_scope') != 'interval'
                        or any(sheet.get(k) in (None, '') for k in ('principal', 'accrued', 'observed_return'))
                        or _satang(sheet['principal']) != _satang(snap['principal'])
                        or _satang(sheet['accrued']) + _satang(sheet['observed_return']) != _satang(snap['total_return'])):
                    continue
        else:
            status = (reconcile_order(order, reports) if details is None
                      else reconcile_lump_report(order, details, reports))
        if status != 'matched':
            continue
        if sheet.get('transfer') not in (None, '') and _satang(sheet['transfer']) != _satang(order['ordered']):
            continue
        # ผลโอนตรวจตรงกับยอดสั่งจ่ายแล้ว แต่ยังต้องตรวจองค์ประกอบของใบคำนวณ
        verified.append(sheet | dict(kind='paid', settlement='settled', transfer=order['ordered'],
                                     payment_ref=_ref(order, 'payment_ref')))
    if require_all and len(verified) != len(calculations):
        return None
    return paid_methods(verified, require_all=require_all)


def paid_methods(records, *, require_all=False):
    """คัดเฉพาะผลตอบแทนที่แยกได้ของ ม.33/39 ในชุดเดียวกัน ไม่มีหลักฐานให้คืน None"""
    from old_age import common_return_methods
    inputs = []
    group = None
    seen = set()
    records = list(records)
    for r in records:
        ref = r.get('payment_ref')
        if ref and ref in seen:
            raise ValueError('ตรวจประวัติเลขอ้างอิงซ้ำหรือเงินคืนก่อนเทียบ')
        if ref:
            seen.add(ref)
    for r in records:
        if _hold_pending(r) or not _item_evidence(r):
            continue
        if r.get('kind') != 'paid' or not r.get('entitlement') or r.get('annual_source_id'):
            continue
        if r.get('section') not in (33, 39) or r.get('illustration_rate_id'):
            continue
        if r.get('settlement') != 'settled' or r.get('verified_interval') is not True:
            continue
        if r.get('benefit') != 'lump_sum' or r.get('single_final_payment') is not True:
            continue
        # เฉพาะยอดโอนก้อนเดียวที่จ่ายครบ ไม่มีส่วนอื่นหรือหักกลบ
        fields = ('principal', 'accrued', 'observed_return', 'transfer', 'fee', 'adjustment')
        if any(r.get(k) in (None, '') for k in (*fields, 'start', 'release', 'payment_ref')):
            continue
        principal, accrued, observed, transfer, fee, adjustment = map(_satang, (r[k] for k in fields))
        if r.get('reported_paid') not in (None, '') and _satang(r['reported_paid']) != transfer:
            continue
        if fee or adjustment or principal <= 0 or min(accrued, observed) < 0:
            continue
        # ดอกผลจ่ายคืนทั้งก้อนไม่ใช่ดอกผลงวดท้าย (ACC59 หน้า 21)
        if r.get('return_scope', 'interval') != 'interval':
            continue
        if r.get('return_total') not in (None, '') and _satang(r['return_total']) != accrued + observed:
            continue
        if principal + accrued + observed != transfer:
            continue
        key = r['section'], r['release']
        if group not in (None, key):
            raise ValueError('แยกมาตราและรุ่นระบบก่อนเทียบ')
        group = key
        inputs.append({k: r[k] for k in ('start', 'entitlement', 'principal', 'accrued', 'observed_return')})
    if require_all and len(inputs) != len(records):
        return None
    return common_return_methods(inputs) if inputs else None


def review_returns(uat, sheets, orders, bank, reports, *, section, release, vouchers=None):
    """B03 แยกผล UAT และการจ่ายรุ่นเดียวกัน ตัวอย่างขาดหลักฐานห้ามตัดทิ้งแล้วสรุปจากที่เหลือ"""
    require = coverage.require
    require(section in (33, 39) and type(release) is str and release.strip())
    require(reports is not None)
    uat, sheets, orders, bank, reports = map(list, (uat, sheets, orders, bank, reports))
    for row in uat + sheets:
        require(row.get('release') == release and row.get('section') == section
                and row.get('return_scope') == 'interval' and row.get('verified_interval') is True
                and not row.get('annual_source_id') and not row.get('illustration_rate_id'))
    fields = ('start', 'entitlement', 'principal', 'accrued', 'observed_return')
    cases = []
    seen = set()
    for row in uat:
        require(row.get('environment', 'uat') == 'uat')
        key = (_ref(row, 'result_ref'), _ref(row, 'probe'))
        require(all(key) and key not in seen and row.get('kind') == 'uat' and row.get('accepted') is True)
        # ผลสาธิตเพื่อให้คะแนนตาม TOR69 หน้า 25 อยู่คนละขั้นกับการตรวจรับบำเหน็จ
        require(row.get('stage') == 'acceptance' and row.get('benefit') == 'lump_sum')
        require(coverage.satang_amount(row.get('expected_return')) ==
                coverage.satang_amount(row.get('observed_return')))
        seen.add(key)
        require(all(row.get(k) not in ('', None) for k in fields))
        sample = {k: row[k] for k in fields}
        for k in ('principal', 'accrued', 'observed_return'):
            sample[k] = coverage.satang_amount(sample[k])
        cases.append(sample)
    simulated = coverage.common_return_methods(cases) if cases else None
    settled = common = None
    voucher_path = vouchers is not None or any('voucher_ref' in row for row in orders + bank + reports + sheets)
    vouchers = [] if vouchers is None else list(vouchers)
    if any(row.get('environment', 'production') != 'production'
           for row in orders + vouchers + reports + sheets + bank):
        return dict(uat=simulated, paid=None, common=None, voucher_matched=False, status='incomplete_payment')
    if voucher_path or any('transaction_ref' in row or 'parent_ref' in row
                           for row in orders + bank + reports + sheets):
        if not _bank_children(orders, vouchers, bank, reports, sheets):
            return dict(uat=simulated, paid=None, common=None, voucher_matched=False, status='incomplete_payment')
        if voucher_path and not _full_vouchers(orders, vouchers, bank, reports, sheets):
            return dict(uat=simulated, paid=None, common=None, voucher_matched=False, status='incomplete_payment')
    if any((sheets, orders, bank, reports)):
        # รับเฉพาะชุดที่คัดมาเทียบกัน ไม่ให้คำสั่งที่ขาดใบคำนวณหายจากผล
        refs = {_ref(row, 'order_ref') for row in sheets}
        if not refs or '' in refs or any({_ref(row, 'order_ref') for row in group} != refs
                                        for group in (orders, bank, reports)):
            return dict(uat=simulated, paid=None, common=None, voucher_matched=False, status='incomplete_payment')
        settled = linked_paid_methods(sheets, orders, bank, sso_reports=reports, require_all=True)
        if settled is None:
            return dict(uat=simulated, paid=None, common=None, voucher_matched=False, status='incomplete_payment')
        if cases:
            # ให้ common_return_methods ตรวจประกาศเดียวกันข้ามทั้งสองชุดด้วย
            common = coverage.common_return_methods(cases + [{k: row[k] for k in fields} for row in sheets])
    status = ('missing_evidence' if common is None else 'conflict' if not common
              else 'one_candidate' if len(common) == 1 else 'ambiguous')
    return dict(uat=simulated, paid=settled, common=common, status=status, voucher_matched=voucher_path)


def after_examples():
    from after_award import death_award, resume

    def example(year, n):
        y, m = divmod(4 + n - 1, 12)
        # เริ่ม พ.ค. 2561 หรือ พ.ค. 2565 เสียชีวิตตั้งแต่ฉบับแก้ไขมีผล
        row = death_award(first_due=f'{year}-05-01', death=f'{year+y}-{m+1:02}-15',
                          received_months=n, last_pension=3000)
        return None if row['total_raw'] is None else str(row['total_raw'])

    return dict(
        deaths=[dict(month=n, earlier=example(2018, n), later=example(2022, n))
                for n in (49, 50, 51, 59, 60, 61)],
        resumed=str(resume(reentry='2014-03-03', resume_due='2019-03-01', previous_base=13222,
                           previous_pension='2644.40', new_months=60)['monthly_raw']),
        suspended=str(death_award(first_due='2022-05-01', reentry='2023-05-17', death='2025-06-01',
                                  received_months=12, last_pension=3000, employee=1100,
                                  new_months=11)['total_raw']))


def nine_examples():
    rows = [(f'2023-{m:02d}', 33, dict(employee=300, employer=300)) for m in range(1, 13)]
    total = coverage.grant33_39(rows, '2025-01-01', confirmed_return=25)['total_raw']
    a, b = date(2024, 1, 10), date(2024, 2, 1)
    saved = coverage.savings40(2, [(a, 3)], [(a, [1000]), (b, [0, 0])], b)
    old, current = date(2025, 12, 31), date(2026, 1, 1)
    relatives = dict(family=['A', 'B'], fallback=[[]]*4, verified=True)
    grants = [coverage.shares40(day, 900, fund='grant', named='C', **relatives)
              for day in (old, current)]
    refund = coverage.shares40(current, 100, fund='advance', named='D', **relatives)
    return dict(total=str(total), saved=str(saved['principal']),
                interest=f"{coverage.full_year40(2568, 900, 100):.2f}",
                old=str(grants[0]['C']), current=str(grants[1]['C']), refund=str(refund['D']))


def five_examples():
    history = [(coverage.shift(date(2011, 5, 1), i), 2 if i < 82 else 3) for i in range(188)]
    bounds = coverage.bonus40_bounds(history, at=coverage.AS_OF, final_plan=3, complete=True)
    switch = coverage.advance40(date(2026, 1, 3), [(300, 150)] * 3, reason='switch',
                                event=date(2026, 1, 31), verified=True)
    death = coverage.advance40(date(2018, 1, 5), [(100, 50)] * 6, reason='death',
                               event=date(2018, 4, 1), verified=True)
    shares = coverage.shares40(date(2026, 1, 1), 100, fund='grant', named=None,
                               family=['A', 'B', 'C'], fallback=[[]] * 4, verified=True)
    signatures = coverage.return_signatures()
    rows = [[basis, method, *map(str, values)] for (basis, method), values in signatures.items()]
    return dict(bounds=bounds, switch=str(switch['insured']['undue_switch']),
                advance=str(death['insured']['advance_death']), split=coverage.share_check(shares),
                signatures=rows, distinct=len(set(signatures.values())),
                study=[str(coverage.replay_mfa67(q, 'ROUND_HALF_UP')['total']) for q in ('1', '0.01')])


def four_examples():
    histories = []
    for first in (2, 1):
        history = [(coverage.shift(date(2012, 1, 1), i), first if i == 0 else 2 if i < 75 else 3)
                   for i in range(180)]
        histories.append(coverage.bonus40_bounds(history, at=coverage.AS_OF, final_plan=3, complete=True))
    shares = coverage.shares40(coverage.AS_OF, 100, fund='grant', named=None, family=list('ABC'),
                               fallback=[[]] * 4, verified=True)
    paid = dict(A='33.34', B='33.33', C='33.33')
    permutations = [coverage.observed_remainder(shares, paid, register=list('ABC'), entry=list(order))
                    for order in ('ABC', 'BAC')]
    with (ROOT/'data/foreign-agreements.csv').open(encoding='utf8') as f:
        countries = sorted({row['country'] for row in csv.DictReader(f)})
    return dict(histories=histories, countries=countries,
                order_counts=[len(r['consistent']) for r in permutations])


def receipt_example():
    amounts = dict(principal2=140, principal3=3800, return2='0.10', return3='13.59')
    row = coverage.legacy40_order_check(date(2015, 8, 17), amounts, ordered='3953.70',
                                        voucher='3953.70', decimal_only=True, approved=True,
                                        channel='cash', section=40, scheme='legacy_2_3')
    entry = row['adjustment']
    return dict(items=f"{row['items']:,.2f}", payable=f"{row['payable']:,.2f}",
                diff=str(entry['amount']), debit=entry['debit'], credit=entry['credit'])


def generate():
    matrix = {}
    for case in CASES:
        matrix[case['id']] = {f'{n}-{int(fall)}': simulate(case, n, fall)
                              for n in COUNTS for fall in (False, True)}
    ids = ['MOL6610', 'CIT69', 'MACOST68', 'WEBTOR', 'CORE69', 'TOR69', 'MA68', 'AUD66', 'AUD67', 'AUD68', 'AUD64', 'P50', 'ACT58']
    def read_rows(name):
        with (ROOT/'data'/name).open(encoding='utf8') as f:
            return list(csv.DictReader(f))
    meetings = read_rows('ma68-meetings.csv')
    receipts = read_rows('paid-old-age.csv')
    examples = [display_example(m) for m in ('2022-05', '2022-06', '2022-07')]
    ids += ['FIN61', 'REG40H', 'US16', 'CA23', 'RC65B', 'RC68', 'REQ40J', 'Q40G', 'BEL', 'SSOAE', 'BEWEB']
    ids += ['IT69H1', 'PRD69', 'WATCH69', 'PBS6912', 'R65M', 'LS65B']
    ids += ['AC6907', 'AC6908', 'B6828', 'MAEXP67', 'PROC68']
    ids += [r['source_id'] for r in meetings + receipts if r['source_id']]
    ids += ['B68', 'EX47', 'FR33', 'FR39', 'RS33', 'RS39', 'OS201', 'RG39']
    ids += ['PAY55', 'PAY58', 'PAY61', 'CIT65', 'RJ58', 'RJ52', 'J59B']
    ids += ['ACC59', 'GSBREP', 'FS62', 'P65', 'P69', 'J67PDF', 'LIFE57']
    ids += ['ALIEN60', 'M40Q63', 'M40D58', 'NSF58', 'SAT59', 'M40D61', 'M40D68', 'RET4068']
    ids += ['G58', 'RET2024', 'RET2026', 'MFA67', 'UND40A', 'ADV40A', 'OVER40C']
    ids += ['RC65', 'RC69', 'DE69', 'REQ40B']
    ids += ['AR66', 'OFF67', 'FLOW67', 'IN69', 'AUD68']
    ids += ['ILOAFML', 'PHSSS', 'DCI26']
    ids += ['JPSTAT', 'KR69', 'DOEMOU', 'OC40', 'RET2023']
    offsets = [dict(award=3000, recovery=w, **pension_offset_2557(3000, w))
               for w in (0, 700, 3000, 3700)]
    batch = [('A', 'p1', 'a1', 3000), ('B', 'p2', 'a2', 2000), ('C', 'p3', 'a3', 1500)]
    bank = gsb_batch_2558(batch, batch[:2], batch[2:], returned_to_fund=1500)
    refunds = list(refund_10188())
    totals = {key: str(sum(row[key] for row in refunds))
              for key in ('requested', 'initial_order', 'additional_judgment')}
    mixed = list(month_examples())
    def display_money(row):
        return {k: str(v) if isinstance(v, D) else v for k, v in row.items()}
    pending = []
    for values, debt in [([500, 300, 200], 1000), ([500, 300, 200], 1200), ([500, 400, 300], 1000)]:
        result = pending_offset([(str(i), v) for i, v in enumerate(values)], debt,
                                claim='2022-06-13', same_person=True, marked_w=True,
                                demand_ar=True, revised_order=True, cross_office=False)
        pending.append(dict(orders=' + '.join(map(str, values)), recovery=debt, **display_money(result)))
    net_example = D(pending[2]['outstanding']) - D(5)
    data = dict(netExample=str(net_example), pending=pending, **after_examples(), nine=nine_examples(), five=five_examples(), four=four_examples(), receipt=receipt_example(),
                offsets=list(map(display_money, offsets)), bank=display_money(bank), refund=totals, mixed=mixed, cases=CASES,
                counts=COUNTS, matrix=matrix, meetings=meetings, receipts=receipts, examples=examples,
                urls={i: SOURCES[i]['url'] for i in ids})
    template = (ROOT/'docs/payment-trace-template.html').read_text()
    out = ROOT/'outputs'
    with (out/'pension-offset-2557.csv').open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=offsets[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(offsets)
    with (out/'refund-10188.csv').open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=refunds[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(refunds)
    with (out/'mixed-month.csv').open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=mixed[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(mixed)
    with (out/'display-2022.csv').open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=examples[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(examples)
    with (out/'ma68-trace.csv').open('w', newline='', encoding='utf8') as file:
        writer = csv.writer(file, lineterminator='\n')
        columns = 'job_id request_id estimated_days plan_104 acceptance_ref work_months report_617 service_report_9 diagram_612 release root_cause'.split()
        writer.writerow(['id', 'audit_pdf', 'stage', 'finding', 'discriminate', 'related_control', *columns])
        for c in CASES:
            writer.writerow([c['id'], '|'.join(c['audit']), c['stage'], c['finding'], c['discriminate'], c['related'],
                             *[c.get(field, '') for field in columns]])
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    (out/'payment-trace.html').write_text(template.replace('@@TRACE@@', payload))
    with (out/'payment-trace.csv').open('w', newline='', encoding='utf8') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow('id months profile before_sum after_count after_sum before_raw after_raw entered left'.split())
        for key, group in matrix.items():
            for scenario, row in group.items():
                n, fall = scenario.split('-')
                a, b = row['before'], row['after']
                writer.writerow([key, n, ('rise', 'fall')[int(fall)], a['total'], b['count'], b['total'],
                                 a['raw'], b['raw'], *['|'.join(row[k]) for k in ('entered', 'left')]])


if __name__ == '__main__':
    generate()
