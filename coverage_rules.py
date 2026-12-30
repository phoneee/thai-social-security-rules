"""จุดตรวจรายเงื่อนไข ใช้วันที่ ค.ศ. และข้อมูลที่สอบทานแล้ว ดู docs/coverage-nine.md"""
import csv
from pathlib import Path
from calendar import monthrange
from datetime import date
from decimal import Decimal
from fractions import Fraction

from old_age import common_return_methods, compare_return_methods, lump_sum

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
    # G58 ม.36 เพิ่ม ม.77 ทวิ วรรคสาม ครบ 180 เดือนก็เข้าทางพิเศษได้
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


def satang_amount(value):
    amount = money(value)
    require(amount == amount.quantize(Decimal('0.01')))
    return amount


def foreign_grant(at, rows, *, agreement_ref, agreement_verified, prior_award, confirmed_return=None,
                  foreign, ended, nonresident_intent, filed_proof):
    """B06 รับเฉพาะงวดไทยที่ตรวจแล้ว และหลักฐานยืนยันว่าความตกลงใช้กับคำขอนี้ได้"""
    flags(prior_award, agreement_verified)
    require(not prior_award and isinstance(agreement_ref, str) and agreement_ref.strip())
    # รหัสเอกสารประกอบเดี่ยว ๆ ยังไม่ใช่เลขรับรองการใช้สิทธิรายนี้
    require(agreement_ref.strip().upper() not in ({r['source_id'] for r in _agreement_rows()} | {'SSOAE'}))
    rows = list(rows)
    route = foreign_route(at, len(rows), foreign=foreign, agreement=agreement_verified, ended=ended,
                          nonresident_intent=nonresident_intent, filed_proof=filed_proof)
    require(route in ('insured_only', 'both_and_return'))
    seen = set()
    own = employer = Decimal(0)
    for month, section, item in rows:
        day = date.fromisoformat(month + '-01')
        require(day.isoformat()[:7] == month and date(1998, 12, 1) <= day <= at)
        require(month not in seen and section in (33, 39) and 'employee' in item)
        seen.add(month)
        own += satang_amount(item['employee'])
        if route == 'both_and_return':
            require('employer' in item)
            employer += satang_amount(item['employer'])
    if route == 'insured_only':
        require(confirmed_return is None)
        interest = Decimal(0)
    else:
        interest = None if confirmed_return is None else satang_amount(confirmed_return)
    return dict(months=len(rows), employee=own, employer=employer, return_raw=interest,
                total_raw=None if interest is None else own + employer + interest,
                agreement_ref=agreement_ref, source_ids='G58 ALIEN60')


def bonus40_bounds(posted, *, at, final_plan, complete):
    """V03 งวดจริงที่เคลียร์แล้ว รวมเฉพาะงวดเดิมที่ตรวจ ม.26 แล้ว ไม่รับ ม.8/1 รุ่นยกเลิก"""
    require(M40 <= at <= AS_OF and complete is True and final_plan == 3)
    seen = set()
    counts = {1: 0, 2: 0, 3: 0}
    for month, plan in posted:
        require(month.day == 1 and date(2011, 5, 1) <= month <= at and month not in seen)
        require(type(plan) is int and plan in counts)
        require(plan != 3 or month >= M40.replace(day=1))
        seen.add(month)
        counts[plan] += 1
    require(seen)
    # ตรวจขอบของสองวิธีนับ ถ้าต่างกันยังใช้ยอด 10,000 ไม่ได้
    low, high = counts[3], len(seen)
    bonus = 10000 if low >= 180 else 0 if high < 180 else None
    # ต่างแผนยังไม่ยืนยัน เปรียบเทียบเฉพาะแผน 3 / มีส่วนชราภาพ / ทุกแผน
    funded = counts[2] + counts[3]
    scenarios = {k: 10000 if n >= 180 else 0 for k, n in
                 [('plan3', low), ('plans23', funded), ('all', high)]}
    return dict(by_plan=counts, plan3_only=low, old_age_months=funded, all_months=high,
                scenarios=scenarios, bonus=bonus,
                pre_decree=sum(m < M40.replace(day=1) for m in seen),
                transition_month=M40.replace(day=1) in seen,
                post_transition=sum(m > M40.replace(day=1) for m in seen),
                plan3_calendar_limit=12 * (at.year - M40.year) + at.month - M40.month + 1)


def review_plan3_grant(principal, accrued, posted, *, at, final_plan, age60, continuing, complete):
    """ม.20 ตรวจยอดก่อนปัดจากงวดที่เคลียร์แล้ว เมื่อยังไม่มีผลชี้ขาดการนับเดือน"""
    flags(age60, continuing)
    require(age60 and not continuing and money(principal) > 0)
    bounds = bonus40_bounds(posted, at=at, final_plan=final_plan, complete=complete)
    base = money(principal) + money(accrued)
    bonus = bounds['bonus']
    return dict(before_bonus=base, bonus=bonus, total=None if bonus is None else base + bonus,
                scenarios={k: base + v for k, v in bounds['scenarios'].items()})


def advance40(paid, installments, *, event, reason, verified):
    """V03/V04 หนึ่งใบเสร็จเดิมงวดต่อเนื่อง (ส่วนผู้ประกันตน, ส่วนรัฐ) ที่ยังไม่เคยคืน
    ใช้หลังตรวจยอดจริงและตัดรายการซ้ำแล้ว คืนผลคัดแยกก่อนอนุมัติ ไม่มีการย้ายยอดเอง
    """
    require(verified is True and M40 <= event <= AS_OF and date(2011, 5, 1) <= paid <= AS_OF)
    require(reason in ('switch', 'death') and 1 <= len(installments) <= 12)
    start = paid.replace(day=1)
    pivot = event.replace(day=1)
    require(start <= pivot <= shift(start, len(installments) - 1))
    if reason == 'switch':
        require(M40 <= paid <= event)
    if paid > event:
        require(reason == 'death' and len(installments) == 1)
    rows = {}
    for index, (insured, state) in enumerate(installments):
        month = shift(start, index)
        own = satang_amount(insured)
        require(own > 0)
        if paid > event:
            route = 'undue_after_death'
        elif month <= pivot:
            route = 'posted'
        elif reason == 'switch':
            route = 'undue_switch'
        else:
            route = 'advance_death'
        rows[month] = dict(route=route, insured=own, state=satang_amount(state))
    totals = {key: sum((r['insured'] for r in rows.values() if r['route'] == key), Decimal(0))
              for key in ('posted', 'undue_switch', 'advance_death', 'undue_after_death')}
    return dict(months=rows, insured=totals, source_ids='UND40A PLAN40' if reason == 'switch'
                else 'ADV40A UND40A')


def share_check(shares):
    """ค่าก่อนปัดจาก shares40 รายก้อน รักษายอดรวมเป็นสตางค์โดยไม่เลือกคนได้เศษ"""
    require(shares and all(isinstance(value, Fraction) and value >= 0 for value in shares.values()))
    require(len(set(shares.values())) == 1)
    total = sum(shares.values()) * 100
    require(total.denominator == 1)
    base, remainder = divmod(total.numerator, len(shares))
    return dict(total_satang=total.numerator, floor_each=base, remainder_satang=remainder,
                exact_each=base if remainder == 0 else None)


def check_paid_shares(shares, paid):
    """ตรวจผลรายคนที่สกุลบาทละเอียดถึงสตางค์ ไม่ตัดสินผู้รับเศษแทนผู้มีอำนาจ"""
    check = share_check(shares)
    require(set(paid) == set(shares))
    values = [int(satang_amount(v) * 100) for v in paid.values()]
    if sum(values) != check['total_satang']:
        return 'total_mismatch'
    if max(values) - min(values) > 1:
        return 'split_mismatch'
    return 'remainder_review' if check['remainder_satang'] else 'exact'


# สามโจทย์สังเคราะห์ในช่วงประกาศเดียวกัน มิใช่การอนุมานยอดจริง
ROUNDING_PROBES = ((600, 30), (18250, 5), (610, 30))


def return_probes():
    return [dict(start='2024-06-01', entitlement=f'2024-06-{day:02d}', principal=base,
                 accrued=0) for base, day in ROUNDING_PROBES]


def return_signatures():
    """B03 เวกเตอร์ผลลัพธ์แต่ละคู่ตัวหาร/วิธีปัด สำหรับตรวจ UAT เท่านั้น"""
    signatures = {}
    for sample in return_probes():
        result = compare_return_methods(**sample)
        for row in result['comparisons']:
            key = (row['basis'], row['rounding'])
            signatures.setdefault(key, []).append(row['candidate'])
    return {key: tuple(values) for key, values in signatures.items()}


def match_probes(observed):
    """เฉพาะผลแยกดอกผลจากโจทย์ทดสอบเดียวกันทั้งสามข้อ ตามลำดับ"""
    probes = return_probes()
    require(len(observed) == len(probes))
    return common_return_methods([dict(sample, observed_return=satang_amount(value))
                                  for sample, value in zip(probes, observed)])


def replay_mfa67(quantum, rounding):
    """MFA67 ตาราง 3–4 เท่านั้น อัตราและเงินสมทบเป็นสมมติฐานในรายงาน"""
    require(quantum in ('1', '0.01', None) and rounding in
            ('ROUND_DOWN', 'ROUND_HALF_UP', 'ROUND_HALF_EVEN'))
    total = Decimal(0)
    returns = []
    for rate in ('3', '4', '3.5', '3', '3.7', '3.5', '3'):
        total += 10800
        raw = total * Decimal(rate) / 100
        annual = raw if quantum is None else raw.quantize(Decimal(quantum), rounding=rounding)
        returns.append(annual)
        total += annual
    return dict(annual=returns, total=total, source_id='MFA67', illustration_only=True)


def _agreement_rows():
    with Path(__file__).with_name('data').joinpath('foreign-agreements.csv').open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def agreement_evidence(country):
    """ทะเบียนเบาะแสตามสัญชาติ ไม่อนุมานสิทธิตาม ม.77 ทวิ จากสถานะหรือปีเอกสาร"""
    require(type(country) is str and len(country) == 2 and country.isascii()
            and country.isalpha() and country.isupper() and country != 'TH')
    rows = [r for r in _agreement_rows() if r['country'] == country]
    return dict(country=country, evidence=rows, agreement_verified=None,
                status='review_scope_and_date' if rows else 'no_record')


def observed_remainder(shares, paid, *, register, entry):
    """V04 ตรวจผู้รับเศษย้อนหลัง ไม่สร้างรายการจ่าย ไม่ถือว่าลำดับใดมีฐานกฎหมาย"""
    status = check_paid_shares(shares, paid)
    if status != 'remainder_review':
        return dict(status=status, recipients=None, consistent=None)
    check = share_check(shares)
    n = check['remainder_satang']
    recipients = frozenset(k for k, v in paid.items()
                           if satang_amount(v) * 100 == check['floor_each'] + 1)
    consistent = set()
    for label, order in [('register', register), ('entry', entry)]:
        require(isinstance(order, (tuple, list)) and len(order) == len(shares) and set(order) == set(shares))
        if recipients == set(order[:n]):
            consistent.add(label + '_first')
        if recipients == set(order[-n:]):
            consistent.add(label + '_last')
    return dict(status=status, recipients=recipients, consistent=consistent)


def legacy40_order_check(paid_on, components, *, ordered, voucher, decimal_only, approved,
                         channel, section, scheme):
    """ทวน ACC59 หน้า 189–191 เฉพาะกรณี ม.40 เดิมตามตัวอย่างก่อนยกเลิกทางเลือกบำนาญ"""
    require(section == 40 and scheme == 'legacy_2_3' and approved is True)
    require(date(2015, 8, 17) <= paid_on < date(2015, 9, 26))
    require(channel in ('cash', 'bank2') and type(decimal_only) is bool)
    require(set(components) == {'principal2', 'principal3', 'return2', 'return3'})
    items = sum(satang_amount(v) for v in components.values())
    total, receipt = satang_amount(ordered), satang_amount(voucher)
    require(total > 0)
    if total != receipt or not decimal_only:
        return dict(status='refer_for_review', payable=None, adjustment=None)
    delta = total - items
    entry = None
    if delta:
        asset = '111000040' if channel == 'cash' else '112102064'
        expense = '511060024'
        entry = dict(amount=abs(delta), debit=expense if delta > 0 else asset,
                     credit=asset if delta > 0 else expense,
                     batch='17_25_aug' if paid_on.day < 26 and paid_on.month == 8 else 'daily')
    return dict(status='correct_history' if entry else 'balanced', items=items,
                payable=receipt, adjustment=entry)


def review_split40(shares, ordered, transfers, *, verified, payment_refs=None):
    """ตรวจผลจ่ายสุทธิรายคนกรณีจ่ายเต็มครั้งเดียว ไม่ใช้ลำดับในแบบคำขอจัดเงินเศษ"""
    if verified is not True or ordered is None:
        return 'await_order'
    if set(ordered) != set(shares) or check_paid_shares(shares, ordered) not in ('exact', 'remainder_review'):
        return 'review_order'
    transfers = list(transfers)
    if payment_refs is not None:
        if set(payment_refs) != set(shares) or any(
                row.get('payment_ref') != payment_refs.get(row.get('payee_ref')) for row in transfers):
            return 'check_reference'
    if any('transaction_ref' in row or 'parent_ref' in row for row in transfers):
        children = set()
        for row in transfers:
            child = row.get('transaction_ref')
            if not isinstance(child, str) or not child.strip() or child.strip() == str(row.get('parent_ref', '')).strip():
                return 'check_reference'
            if child.strip() in children:
                return 'review_history'
            children.add(child.strip())
    paid, refs = {}, set()
    for row in transfers:
        person = row.get('payee_ref')
        ref = row.get('payment_ref')
        if person not in shares or type(ref) is not str or not ref.strip():
            return 'check_reference'
        if ref.strip() in refs or person in paid:
            return 'review_history'
        if row.get('settled') is not True or row.get('full_payment') is not True:
            return 'await_payment'
        refs.add(ref.strip())
        paid[person] = row['amount']
    if set(paid) != set(shares):
        return 'await_payment'
    return check_split_order(shares, paid, ordered=ordered, verified=True)


def verify_plan_postings(posted, *, initial, requests, at):
    """ตรวจเฉพาะช่วง พ.ร.ฎ. 2561 เป็นต้นมา จากทะเบียนเปลี่ยนทางเลือกที่ครบแล้ว"""
    require(M40 <= at <= AS_OF)
    requests = list(requests)
    require(all(filed <= at for filed, _ in requests))
    history = plan_changes(initial, requests)
    seen = set()
    for month, plan in posted:
        require(month.day == 1 and M40.replace(day=1) <= month <= at and month not in seen)
        effective_plan = next(p for start, p in reversed(history) if start <= month)
        require(type(plan) is int and plan == effective_plan)
        seen.add(month)
    require(seen)
    return next(p for start, p in reversed(history) if start <= at)


def review_march40(*, paid_on, plan, initial, requests, new_member, verified):
    """ตรวจงวด มี.ค. 2561 จากหลักฐานวันจ่ายจริง ไม่ใช้วันลงบัญชีแทน"""
    flags(new_member, verified)
    if not verified or paid_on is None:
        return 'verify_receipt'
    require(type(plan) is int and plan in (1, 2, 3))
    if paid_on < M40:
        return 'review_article26' if plan != 3 else 'review_old_plan'
    if paid_on >= date(2018, 4, 1):
        return 'review_period'
    history = plan_changes(initial, requests)
    if plan != history[0][1] or (not new_member and initial == 3):
        return 'review_plan'
    return 'matched'


def match_bonus40_rulings(cases):
    """เทียบเฉพาะผลวินิจฉัยส่วนเพิ่ม ม.20 ที่แยกยอดแล้ว ไม่อนุมัติจากเสียงส่วนใหญ่"""
    possible = None
    refs = set()
    for case in cases:
        ref = case.get('decision_ref')
        require(type(ref) is str and ref.strip() and ref.strip() not in refs)
        refs.add(ref.strip())
        require(case.get('verified') is True and case.get('scope') == 'article20_bonus'
                and case.get('prior_right') is False)
        # ห้ามนำยอดหลังหักหรือยอดโอนรวมมาสวมเป็นผลวินิจฉัยส่วนเพิ่ม
        require(case.get('basis', 'awarded_bonus') == 'awarded_bonus')
        observed = satang_amount(case.get('bonus'))
        require(observed in (0, 10000))
        posted = list(case['posted'])
        if 'march_receipt' in case:
            require('plan_register' in case)
            reg = case['plan_register']
            if case['march_receipt']['new_member']:
                require(all(m >= M40.replace(day=1) for m, _ in posted))
            march = [plan for month, plan in posted if month == M40.replace(day=1)]
            require(len(march) == 1 and review_march40(plan=march[0], initial=reg['initial'],
                    requests=reg['requests'], **case['march_receipt']) == 'matched')
        if 'plan_register' in case:
            # ตรวจเฉพาะกฎหมายปัจจุบัน ไม่ทับงวดเดิมที่ผ่านการตรวจมาตรา 26
            current = [(m, p) for m, p in posted if m >= M40.replace(day=1)]
            reg = case['plan_register']
            require(reg.get('complete') is True)
            require(verify_plan_postings(current, initial=reg['initial'], requests=reg['requests'],
                                         at=case['at']) == case['final_plan'])
        bounds = bonus40_bounds(posted, at=case['at'], final_plan=case['final_plan'],
                                complete=case.get('complete'))
        hits = {name for name, value in bounds['scenarios'].items() if value == observed}
        possible = hits if possible is None else possible & hits
    return possible


def check_split_order(shares, paid, *, ordered, verified):
    """ตรวจต่อคนหลังตรวจผู้มีสิทธิและคำสั่งของเงินก้อนเดียวกันแล้ว"""
    status = check_paid_shares(shares, paid)
    if status not in ('exact', 'remainder_review'):
        return status
    if verified is not True or ordered is None:
        return 'await_order'
    if set(ordered) != set(shares) or check_paid_shares(shares, ordered) != status:
        return 'review_order'
    if any(satang_amount(ordered[k]) != satang_amount(paid[k]) for k in shares):
        return 'payee_mismatch'
    return 'matches_order'
