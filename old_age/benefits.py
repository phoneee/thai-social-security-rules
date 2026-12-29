"""คำนวณจากงวดชราภาพที่ตรวจแล้ว ไม่ย้อนหาฐานจากยอดเงินสมทบที่ปัดเศษ"""
import csv
from datetime import date
from decimal import Decimal as D, InvalidOperation

from rules import DATA

FIRST = '1998-12'
NEW_RULE = '2027-09'
MINIMUM = D(720)


def _month(value):
    if not isinstance(value, str) or len(value) != 7:
        raise ValueError('ใช้เดือน ค.ศ. YYYY-MM')
    if date.fromisoformat(value + '-01').isoformat()[:7] != value:
        raise ValueError('ใช้เดือน ค.ศ. YYYY-MM')
    return value


def _positive(value):
    try:
        amount = D(str(value))
    except InvalidOperation as exc:
        raise ValueError('ระบุจำนวนเงิน') from exc
    if not amount.is_finite() or amount <= 0:
        raise ValueError('ต้องมีจำนวนเงินบวกที่ยืนยันแล้ว')
    return amount


def _next(month):
    year, number = map(int, _month(month).split('-'))
    if number == 12:
        return f'{year+1:04}-01'
    return f'{year:04}-{number+1:02}'


def pension_start(age55_month, insurance_end_month):
    """ม.77 ทวิ สำหรับผู้ครบเกณฑ์เดือนส่งแล้วและสิ้นสภาพจริง"""
    return _next(max(_month(age55_month), _month(insurance_end_month)))


def first_pension(credits, *, age55_month, insurance_end_month, december_1998):
    """ม.33/39 สิทธิครั้งแรก กฎปี 2550 จากประวัติที่ครบยกเว้น ธ.ค. 2541

    credits เป็น dict เดือนที่ยืนยันการส่ง -> ฐานรายเดือนที่รับรอง หรือ None หากไม่ทราบฐาน
    แยก ธ.ค. 2541 เป็น True/False/None (ยังไม่ทราบ) และไม่รับซ้ำใน credits
    """
    start = pension_start(age55_month, insurance_end_month)
    if start >= NEW_RULE:
        raise ValueError('ใช้กฎปี 2569 และตรวจบทเปลี่ยนผ่าน ต้องมีข้อมูลอ้างอิง สปส.')
    if not isinstance(credits, dict) or FIRST in credits or not any(
            december_1998 is state for state in (True, False, None)):
        raise ValueError('แยกเครดิต ธ.ค. 2541 จากประวัติรายเดือน')
    verified = {m: None if v is None else _positive(v)
                for m, v in credits.items() if _month(m) > FIRST}
    months = sorted(verified)
    if months and months[-1] > insurance_end_month:
        raise ValueError('มีเครดิตหลังสิ้นสภาพ')
    if insurance_end_month < FIRST:
        if december_1998 is True:
            raise ValueError('เครดิต ธ.ค. 2541 หลังสิ้นสภาพ')
        december_1998 = False
    cases = (False, True) if december_1998 is None else (december_1998,)
    results = []
    for credit in cases:
        count = len(months) + int(credit)
        row = dict(december_1998=credit, months=count, pension_months_met=count >= 180,
                   start=None, pct=None, monthly_raw=None, missing_bases=[],
                   basis_months=[],
                   source_ids='ACT58 D41 SSO62 J64 B39 P50 MIN56')
        if count >= 180:
            rate = D(20) + D('1.5') * ((count - 180) // 12)
            row.update(start=start, pct=rate)
            # 180 เดือนขึ้นไป งวดแรกสุดไม่อยู่ใน 60 เดือนท้าย
            last = months[-60:]
            row['basis_months'] = last
            row['missing_bases'] = [m for m in last if verified[m] is None]
            if not row['missing_bases']:
                total = sum(verified[m] for m in last)
                row['monthly_raw'] = max(MINIMUM, total * rate / 6000)
        results.append(row)
    return results


def resumed_pension(*, resume_due_month, previous_pension, previous_average, new_months):
    """P50 ข้อ 3 เมื่อยืนยันสิทธิเดิมและการกลับเข้าประกันตนแล้ว"""
    if not '2013-12' <= _month(resume_due_month) < NEW_RULE:
        raise ValueError('นอกช่วงสูตรคืนสิทธิที่ตรวจแล้ว')
    if type(new_months) is not int or new_months < 0:
        raise ValueError('จำนวนเดือนส่งครั้งหลังต้องเป็นจำนวนเต็มไม่ติดลบ')
    extra = _positive(previous_average) * D('0.015') * (new_months // 12)
    return max(MINIMUM, _positive(previous_pension) + extra)


def lump_sum_extra(month, wage):
    """ส่วนเพิ่มเฉพาะ P50 ข้อ 6(2) เมื่อยืนยันเงื่อนไขและค่าจ้างในช่วงลดอัตราแล้ว"""
    _month(month)
    with (DATA/'old-age-adjustments.csv').open() as file:
        for row in csv.DictReader(file):
            if row['start'] <= month <= row['end']:
                return dict(extra_raw=_positive(wage) * D(row['extra_pct']) / 100,
                            source_id=row['source_id'])
    return None
