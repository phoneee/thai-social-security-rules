"""จุดตรวจรายเงื่อนไข ใช้วันที่ ค.ศ. และข้อมูลที่สอบทานแล้ว ดู docs/coverage-nine.md"""
from calendar import monthrange
from datetime import date
from decimal import Decimal
from fractions import Fraction

from old_age import lump_sum

M40 = date(2018, 3, 28)
AS_OF = date(2026, 12, 30)


def require(condition):
    if not condition:
        raise ValueError("ตรวจหลักฐานหรือช่วงกฎหมายก่อนคำนวณ")


def flags(*values):
    require(all(type(v) is bool for v in values))


def count(n):
    require(type(n) is int and n >= 0)
    return n


def money(value):
    require(type(value) in (int, Decimal, str))
    amount = Decimal(value)
    require(amount.is_finite() and amount >= 0)
    return amount


def shift(day, months):
    year, m = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, m + 1, min(day.day, monthrange(year, m + 1)[1]))


def age_window(born, at, ceiling):
    require(born <= at <= AS_OF)
    # วันที่ครบรอบตามปฏิทิน ไม่ตัดเศษปีลง ตรวจวันเกิด 29 ก.พ. แยก
    require((born.month, born.day) != (2, 29))
    return shift(born, 180) <= at <= shift(born, ceiling * 12)


def covered33(born, at, *, employee, in_scope, insured_continuously_since_60):
    """L01 ผู้เรียกตรวจข้อยกเว้นตามวันและความต่อเนื่อง ณ วันครบอายุ"""
    flags(employee, in_scope, insured_continuously_since_60)
    ordinary = age_window(born, at, 60)
    require(not insured_continuously_since_60 or at >= shift(born, 720))
    return employee and in_scope and (ordinary or insured_continuously_since_60)


def application39(months33, ended, applied, *, under_38_2, deadline=None):
    """L02 เฉพาะเกณฑ์ยื่นปกติ วันสิ้นสภาพและวันยื่นจริง ไม่ใช่วันมีคำสั่ง"""
    flags(under_38_2)
    require(ended <= applied <= AS_OF)
    if deadline is None:
        deadline = shift(ended, 6)
    require(ended <= deadline)
    return under_38_2 and count(months33) >= 12 and applied <= deadline


def extended_cover(first_out, event, *, exit_clause, qualified, next_cover=None,
                   verified_end_exclusive=None):
    """L04 เฉพาะหมวด 2–5 ของลักษณะ 3 ไม่มีเครดิตชราภาพเพิ่ม"""
    flags(qualified)
    require(first_out <= event <= AS_OF)
    require(exit_clause in ('38.2', '41.3', '41.4', '41.5'))
    end = shift(first_out, 6)
    if verified_end_exclusive is not None:
        require(exit_clause == '38.2' and end <= verified_end_exclusive <= shift(first_out, 12))
        end = verified_end_exclusive
    if next_cover is not None:
        require(next_cover >= first_out)
        if event >= next_cover:
            return 'new_cover_review'
    return 'chapters_2_to_5' if qualified and event < end else 'outside_extension'


def entry40(born, applied, *, permitted_status, employee33, insured39, excluded_public):
    """L05 ตรวจกลุ่มบุคคล ม.3 จากหลักฐาน ไม่รับเลขบัตร"""
    require(applied >= M40)
    flags(permitted_status, employee33, insured39, excluded_public)
    age = age_window(born, applied, 65 if applied >= date(2020, 6, 24) else 60)
    return age and permitted_status and not (employee33 or insured39 or excluded_public)


def exit40(reason):
    require(reason in ('33', '39', 'opt_out', 'death'))
    return 'survivor_review' if reason == 'death' else 'retain_disability_and_old_age'


def grant33_39(rows, entitlement, *, confirmed_return=None):
    """B03 รายการ (เดือน, มาตรา, ยอดแยกฝ่าย) หลังรวมฐานรายคนและตรวจสิทธิแล้ว"""
    payments = {}
    for month, section, amounts in rows:
        require(section in (33, 39) and month not in payments)
        payments[month] = amounts
    require(12 <= len(payments) < 180)
    return lump_sum(payments, entitlement=entitlement, confirmed_return=confirmed_return)


def foreign_route(at, months, *, foreign, agreement, ended, nonresident_intent, filed_proof):
    """B06 เฉพาะเส้นทางพิเศษ ข้อ 1–4 ไม่ปฏิเสธช่องสิทธิปกติ"""
    require(date(2017, 1, 17) <= at <= AS_OF and count(months) > 0)
    flags(foreign, agreement, ended, nonresident_intent, filed_proof)
    if not (foreign and agreement and ended and nonresident_intent and filed_proof):
        return 'check_ordinary_and_evidence'
    if months >= 180:
        return 'review_pension_overlap'
    return 'both_and_return' if months >= 12 else 'insured_only'


def annual40(year_be):
    """V01 บัญชีท้ายฉบับ 2537 เฉพาะปีตามตารางก่อนเปลี่ยนเป็นรายเดือน"""
    require(2537 <= count(year_be) <= 2553)
    return 2880 if year_be <= 2538 else 3110 if year_be <= 2540 else 3360


def legacy40_route(at, months, *, minimum_funded):
    """เฉพาะสิทธิ ม.8/1 ที่ตรวจเงื่อนไขเกษียณแล้ว ก่อนยกเลิก"""
    require(date(2013, 12, 10) <= at < date(2015, 9, 26))
    flags(minimum_funded)
    return 'pension' if count(months) >= 420 or minimum_funded else 'grant'


def legacy_pension40(balance, years, rate, expected_months):
    """ม.14/1 วรรคสี่ ฉบับ 2556 เฉพาะตัวประกอบที่ยืนยันแล้ว ใช้อัตราเป็นสัดส่วน"""
    r = Fraction(money(rate))
    require(count(years) > 0 and count(expected_months) > 0 and r > 0)
    return Fraction(money(balance)) * ((1 + r) ** years - 1) / (years * r * expected_months)


def settle_legacy40(paid, accrued, advance, *, election, filed, already_settled):
    """ม.8/1 หลังยกเลิก ต้องสอบทะเบียนเลือกโอนในกำหนดและประวัติชำระก่อน"""
    flags(already_settled)
    require(not already_settled and election in ('transfer', 'refund'))
    require(type(filed) is date and date(2015, 9, 26) <= filed <= AS_OF)
    if election == 'transfer':
        require(filed <= date(2016, 3, 23))  # SAT59 PDF 28, NSF58 ม.5
    total = money(paid) + money(accrued) + money(advance)
    return {election: total}


def contribution40(month, plan):
    """อัตราหลักสำหรับงวดเต็ม ม.6–8 แยกจากฐานบำเหน็จ ม.19–20"""
    require(date(2018, 4, 1) <= month <= AS_OF and month.day == 1 and type(plan) is int)
    require(plan in (1, 2, 3))
    reduced = date(2021, 8, 1) <= month < date(2022, 8, 1)
    return ((42, 60, 180) if reduced else (70, 100, 300))[plan - 1]


def plan_changes(initial, requests):
    require(type(initial) is int and initial in (1, 2, 3))
    history = [(M40.replace(day=1), initial)]
    years = set()
    for filed, plan in requests:
        require(M40 <= filed <= AS_OF and filed.year not in years)
        require(filed >= history[-1][0] and type(plan) is int and plan in (1, 2, 3) and plan != history[-1][1])
        years.add(filed.year)
        history.append((shift(filed.replace(day=1), 1), plan))
    return history


def savings40(initial, requests, batches, as_of):
    """V03 batches = [(วันจ่าย, [ยอดออมเพิ่มที่ยืนยันแยกรายเดือนจากเดือนจ่าย])]."""
    require(M40 <= as_of <= AS_OF)
    requests = list(requests)
    require(all(filed <= as_of for filed, _ in requests))
    history = plan_changes(initial, requests)
    principal = Decimal(0)
    posted, future = {}, []
    seen = set()
    for paid, extras in batches:
        require(M40 <= paid <= as_of and 1 <= len(extras) <= 12)
        for n, extra in enumerate(extras):
            month = shift(paid.replace(day=1), n)
            require(month not in seen)
            seen.add(month)
            effective, plan = next(row for row in reversed(history) if row[0] <= month)
            # CIT69 หน้า 33 ข้อ 3.2 ห้ามนำส่งแผนใหม่ก่อนเดือนมีผล
            if effective > paid:
                raise ValueError("งวดล่วงหน้าคร่อมแผน ต้องแยกหลักฐานแผนเดิมและห้ามลงแผนใหม่ก่อนมีผล")
            top = money(extra)
            require(top <= 1000 and (plan != 1 or not top))
            if month > as_of:
                future.append(month)
                continue
            posted[month] = plan
            principal += {1: 0, 2: 50, 3: 150}[plan] + top
    return dict(principal=principal, posted=posted, future=sorted(future))


def grant40(principal, accrued, *, age60, continuing, plan, verified_months):
    """ยอดก่อนปัด เฉพาะเมื่อจำนวนเดือนที่ใช้ตาม ม.19/20 และ 26 ยืนยันแล้ว"""
    flags(age60, continuing)
    require(age60 and not continuing and plan in (2, 3) and count(verified_months) > 0)
    bonus = 10000 if plan == 3 and verified_months >= 180 else 0
    return money(principal) + money(accrued) + bonus


RATES40 = {2566: '0.0260', 2567: '0.0419', 2568: '0.0358'}


def full_year40(year_be, verified_principal, carried_return):
    require(year_be in RATES40)
    return (money(verified_principal) + money(carried_return)) * Decimal(RATES40[year_be])


def shares40(death, amount, *, fund, named, family, fallback, verified):
    """V04 เรียกแยกสองก้อน verified รวมเงื่อนไขก่อนรับเงินและทะเบียนผู้รับแต่ละก้อน"""
    require(M40 <= death <= AS_OF and verified is True and fund in ('grant', 'advance'))
    require(isinstance(family, (tuple, list)) and isinstance(fallback, (tuple, list))
            and len(fallback) == 4 and all(isinstance(g, (tuple, list)) for g in fallback))
    people = [p for group in (family, *fallback) for p in group]
    if named is not None:
        people.append(named)
    require(all(type(p) is str and p.strip() for p in people) and len(people) == len(set(people)))
    priority = fund == 'advance' or death >= date(2026, 1, 1)
    recipients = list(family)
    if named is not None:
        recipients = [named] if priority else recipients + [named]
    if not recipients:
        recipients = next((group for group in fallback if group), ())
    require(recipients)
    return dict.fromkeys(recipients, Fraction(money(amount)) / len(recipients))
