"""จุดตรวจหลังเกิดสิทธิบำนาญ ม.33/39 ใช้วันที่ ค.ศ. และยอดดิบก่อนปัด"""
from datetime import date, timedelta
from decimal import Decimal as D

CHANGE = date(2022, 4, 29)
CARE = date(2027, 9, 1)


def _date(value, *, earliest=date(2013, 12, 1)):
    day = date.fromisoformat(value)
    if day.isoformat() != value or day < earliest:
        raise ValueError('ตรวจวันที่ YYYY-MM-DD และช่วงกฎหมาย')
    return day


def _amount(value, *, positive=False):
    if isinstance(value, (bool, float)):
        raise ValueError('ใช้ Decimal หรือข้อความจำนวนเงิน')
    amount = D(value)
    if not amount.is_finite() or amount < 0 or (positive and amount == 0):
        raise ValueError('ตรวจยอดที่ยืนยันแล้ว')
    return amount


def _count(n):
    if type(n) is not int or n < 0:
        raise ValueError('จำนวนงวดต้องเป็นจำนวนเต็มไม่ติดลบ')
    return n


def _gap(start, end):
    if start > end:
        raise ValueError('ลำดับวันไม่ถูกต้อง')
    return 12 * (end.year - start.year) + end.month - start.month


def resume(*, reentry, resume_due, previous_pension, previous_base, new_months,
           previous_months=None, care_base=None):
    """S01 วันเริ่มรับใหม่และฐานผ่านการยืนยันมาแล้ว รับเฉพาะการกลับเข้าหนึ่งครั้ง"""
    from old_age import resumed_pension
    stop, due = _date(reentry), _date(resume_due)
    span = _gap(stop, due)
    if not span or _count(new_months) > span:
        raise ValueError('ตรวจระยะเวลางดและงวดสมทบครั้งหลัง')
    pension = _amount(previous_pension, positive=True)
    base = _amount(previous_base, positive=True)
    result = dict(stop_month=reentry[:7], resume_month=resume_due[:7], monthly_raw=None)
    if due < CARE:
        amount = resumed_pension(resume_due_month=resume_due[:7], previous_pension=pension,
                                 previous_average=base, new_months=new_months)
        return dict(result, status='P50', monthly_raw=amount)
    # ยืนยันฐานที่คุ้มครองและฐานใหม่ตามข้อ 4, 6 ก่อนใช้ ส่วนข้อ 16–17 ตรวจแยก
    if previous_months is None or care_base is None:
        return dict(result, status='review_care_inputs')
    if _count(previous_months) < 180:
        raise ValueError('ขาดงวดที่ก่อสิทธิบำนาญเดิม')
    rate = D('.20') + (previous_months + new_months - 180) * D('.00125')
    protected = max(base, _amount(care_base, positive=True))
    raw = max(D(720), rate * protected)
    return dict(result, status='P69_component', rate=rate, base=protected, monthly_raw=raw)


def survivor_factor(first, event, received):
    """S02/S03 จำนวนเท่าของบำนาญเดิม เฉพาะประวัติต่อเนื่องที่ตรวจแล้ว"""
    if _count(received) > 60:
        return 0
    if event < CHANGE:
        return 10
    left = 60 - received
    if first < CHANGE:
        if left == 0:
            raise ValueError('ตรวจกรณีคุ้มครองเดิมครบ 60 เดือนพอดี')
        return max(10, left)
    return left


def _combined(employee, employer, returns):
    if None in (employee, employer, returns):
        return None
    return _amount(employee) + _amount(employer) + _amount(returns)


def death_award(*, first_due, death, received_months, last_pension=None,
                before_first=False, reentry=None, new_months=None,
                employee=None, employer=None, returns=None):
    """S02/S03 ยอดรวมก่อนแบ่งทายาท ยืนยันเหตุและประวัติการรับแยกจากจำนวนครั้งโอน"""
    first, died = _date(first_due), _date(death)
    elapsed = _gap(first, died) + 1
    n = _count(received_months)
    if type(before_first) is not bool:
        raise ValueError('ต้องยืนยันว่าเสียชีวิตก่อนรับครั้งแรกหรือไม่')
    if before_first:
        if n or any(v is not None for v in (last_pension, reentry, new_months)):
            raise ValueError('ตรวจสถานะก่อนรับครั้งแรก')
        return dict(route='before_first', total_raw=_combined(employee, employer, returns))
    if not n:
        raise ValueError('ตรวจการรับบำนาญครั้งแรก ไม่อนุมานจากการไม่มีผลโอน')
    last = _amount(last_pension, positive=True) if last_pension is not None else None
    if last is None:
        raise ValueError('ขาดบำนาญงวดสุดท้ายก่อนตายหรือก่อนงด')
    if reentry is None:
        if n != elapsed or any(v is not None for v in (new_months, employee, employer, returns)):
            raise ValueError('ตรวจงวดที่ขาด การงด หรือยอดต่างช่วง')
        if n == 60 and first < CHANGE <= died:
            return dict(route='review_transition', total_raw=None)
        factor = survivor_factor(first, died, n)
        return dict(route='receiving', factor=factor, total_raw=last * factor)
    start = _date(reentry)
    if _gap(first, start) != n or _count(new_months) > _gap(start, died) + 1:
        raise ValueError('ตรวจเดือนงดและยอดสมทบครั้งหลัง')
    if n > 60:
        return dict(route='review_over_60', total_raw=None)
    if n == 60 and first < CHANGE <= died:
        return dict(route='review_transition', total_raw=None)
    factor = survivor_factor(first, died, n)
    if new_months == 0 and any(v is not None and _amount(v) != 0 for v in (employee, employer, returns)):
        raise ValueError('พบยอดรอบใหม่ทั้งที่ไม่มีงวดสมทบ')
    if died < CARE and new_months < 12:
        if any(v is not None and _amount(v) != 0 for v in (employer, returns)):
            raise ValueError('ข้อ 6(1) ใช้เฉพาะส่วนผู้ประกันตน')
        added = None if employee is None else _amount(employee)
    else:
        added = _combined(employee, employer, returns)
    return dict(route='suspended', factor=factor, previous_raw=last * factor, new_raw=added,
                total_raw=None if added is None else last * factor + added)


def disability(*, concurrent, pension_paid_before, gross_lump, onset=None, covered_from=None, covered_until=None):
    """S05 เฉพาะผู้ที่ยืนยันสิทธิ ม.71 แล้ว ส่งวันสิ้นคุ้มครอง ม.38 ที่ตรวจแล้ว"""
    if type(concurrent) is not bool:
        raise ValueError('ยืนยันลำดับการเกิดสิทธิก่อน')
    paid = _amount(pension_paid_before)
    if concurrent:
        if paid:
            raise ValueError('ตรวจยอดที่รับก่อนเกิดสิทธิพร้อมกัน')
        route = 'section71_and_lump'
    else:
        if (not paid or not onset or not covered_from or not covered_until
                or not _date(covered_from) <= _date(onset) <= _date(covered_until)):
            return dict(route='review_section38', net_raw=None)
        route = 'stop_and_offset'
    if gross_lump is None:
        return dict(route=route, net_raw=None)
    gross = _amount(gross_lump)
    if paid > gross:
        return dict(route='review_excess', net_raw=None)
    return dict(route=route, offset=paid, net_raw=gross - paid)


def life_check(*, as_of, residence, registry_ok=None, received=None, verified=False, review_year=None):
    """S06 คัดคิวตรวจ ณ วันอ้างอิง สถานะนี้ไม่สั่งงดจ่าย"""
    today = _date(as_of)
    if today < date(2014, 1, 1) or residence not in ('thai', 'foreign_in', 'foreign_out'):
        raise ValueError('ตรวจช่วงระเบียบ สัญชาติ และถิ่นพำนัก')
    if type(verified) is not bool:
        raise ValueError('ตรวจสถานะหลักฐาน')
    year = today.year if review_year is None else review_year
    if type(year) is not int or not 2014 <= year <= today.year:
        raise ValueError('ตรวจปีเอกสารการมีชีวิตอยู่')
    if verified or (residence == 'thai' and registry_ok is True):
        return dict(status='verified')
    if today >= CARE and year >= CARE.year:
        return dict(status='review_P69_registry')
    if residence == 'thai':
        if received is None:
            return dict(status='request_proof')
        receipt = _date(received)
        _gap(receipt, today)
        due = receipt + timedelta(days=30)
    else:
        due = date(year, 10, 31)
    return dict(status='review_overdue' if today > due else 'await_proof',
                nominal_due=due.isoformat(), route=residence)


def nominal_two_years(first):
    try:
        return first.replace(year=first.year + 2)
    except ValueError:  # 29 ก.พ.
        return date(first.year + 2, 2, 28)


def section56(*, stage, start, checked_on):
    """S06 แยกวันเกิดสิทธิยื่นคำขอจากวันรับแจ้งสั่งจ่าย คัดกรองก่อนตรวจวันหยุด"""
    if stage not in ('claim', 'collect'):
        raise ValueError('ตรวจประเภทกำหนดเวลา')
    if start is None:
        return dict(status='missing_start')
    first = _date(start, earliest=date(1998, 12, 31))
    checked = _date(checked_on, earliest=first)
    if first < date(2015, 10, 20):
        return dict(status='review_transition')
    due = nominal_two_years(first)
    late = 'refer_secretary' if stage == 'claim' else 'review_fund'
    return dict(status=late if checked > due else 'within_window', nominal_due=due.isoformat())
