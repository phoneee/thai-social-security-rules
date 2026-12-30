"""คำนวณจากงวดชราภาพที่ตรวจแล้ว ไม่ย้อนหาฐานจากยอดเงินสมทบที่ปัดเศษ"""
import csv
from datetime import date
from decimal import Decimal as D, InvalidOperation, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext

from rules import BASES, DATA

FIRST = '1998-12'
NEW_RULE = '2027-09'
MINIMUM = D(720)


def _month(value):
    if not isinstance(value, str) or len(value) != 7:
        raise ValueError('ใช้เดือน ค.ศ. YYYY-MM')
    if date.fromisoformat(value + '-01').isoformat()[:7] != value:
        raise ValueError('ใช้เดือน ค.ศ. YYYY-MM')
    return value


def _amount(value):
    try:
        amount = D(str(value))
    except InvalidOperation as exc:
        raise ValueError('ระบุจำนวนเงิน') from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError('จำนวนเงินต้องไม่ติดลบ')
    return amount


def _positive(value):
    amount = _amount(value)
    if not amount:
        raise ValueError('ต้องมีจำนวนเงินบวกที่ยืนยันแล้ว')
    return amount


def _money(value):
    amount = _amount(value)
    if amount != amount.quantize(D('.01')):
        raise ValueError('จำนวนเงินต้องละเอียดไม่เกินสตางค์')
    return amount


def exact_satang(raw):
    """ยอดที่ไม่ต้องตัดสินวิธีปัด ไม่ยืนยันยอดโอน"""
    if raw is not None and raw == raw.quantize(D('.01')):
        return raw.quantize(D('.01'))
    return None


with (DATA / 'enacted-bases.csv').open(encoding='utf8') as f:
    ENACTED = list(csv.DictReader(f))


def wage_limits(month):
    """ฐานต่ำสุดและสูงสุดตามกฎที่ประกาศแล้ว รวมงวดอนาคตตาม B68 ข้อ 3"""
    if _month(month) in BASES:
        return BASES[month]
    return next((r for r in ENACTED if r['start'] <= month and (not r['end'] or month <= r['end'])), None)


def pension_credits(records, *, projected=False):
    """TOR69 หน้า 18 หนึ่งรายการต่อเดือนต่อแหล่งที่ตรวจแล้ว รวมก่อนเทียบเพดาน

    projected=True รับงวดหลังปฏิทินที่ตรวจแล้ว ใช้เพดานที่ประกาศล่วงหน้าเพื่อจำลองเท่านั้น
    """
    totals, seen39 = {}, set()
    for month, section, wage in records:
        if (_month(month) not in BASES and not (projected and wage_limits(month))) or month <= FIRST:
            raise ValueError('แยก ธ.ค. 2541 และใช้เฉพาะงวดหลังจากนั้นในทะเบียน')
        if section == 39:
            if month in seen39 or wage is not None:
                raise ValueError('ระบุ ม.39 ที่ยืนยันแล้วเพียงครั้งเดียว โดยไม่ใส่ค่าจ้าง')
            seen39.add(month)
            amount = D(4800)
        elif section == 33:
            # ค่าจ้างที่รายงานแล้วรวมถึงงวดหนี้ประเมิน ไม่ใช้ยอดนำส่ง
            amount = _money(wage)
        else:
            raise ValueError('ใช้ได้เฉพาะ ม.33 และ ม.39')
        if amount:
            totals[month] = totals.get(month, D(0)) + amount
    return {m: min(D(wage_limits(m)['max']), max(D(wage_limits(m)['min']), total))
            for m, total in totals.items()}


def _next(month):
    year, number = map(int, _month(month).split('-'))
    if number == 12:
        return f'{year+1:04}-01'
    return f'{year:04}-{number+1:02}'


def pension_start(age55_month, insurance_end_month):
    """ม.77 ทวิ สำหรับผู้ครบเกณฑ์เดือนส่งแล้วและสิ้นสภาพจริง"""
    return _next(max(_month(age55_month), _month(insurance_end_month)))


def first_pension(credits, *, age55_month, insurance_end_month, december_1998,
                  p69_comparison=False):
    """ม.33/39 สิทธิครั้งแรก กฎปี 2550 จากประวัติที่ครบยกเว้น ธ.ค. 2541

    p69_comparison=True คิดยอดตามกฎปี 2550 เพื่อเทียบตาม P69 ข้อ 17 เท่านั้น

    credits เป็น dict เดือนที่ยืนยันการส่ง -> ฐานรายเดือนที่รับรอง หรือ None หากไม่ทราบฐาน
    แยก ธ.ค. 2541 เป็น True/False/None (ยังไม่ทราบ) และไม่รับซ้ำใน credits
    """
    start = pension_start(age55_month, insurance_end_month)
    if start >= NEW_RULE and not p69_comparison:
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
                   source_ids='ACT58 D41 SSO62 J64 J64PDF B39 P50 MIN56 TOR69')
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
        row['monthly_exact_satang'] = exact_satang(row['monthly_raw'])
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


with (DATA / 'old-age-adjustments.csv').open(encoding='utf8') as f:
    ADJUSTMENTS = list(csv.DictReader(f))
with (DATA / 'old-age-returns.csv').open(encoding='utf8') as f:
    RETURNS = list(csv.DictReader(f))
ANNUAL = {int(r['return_year']): r for r in RETURNS if r['return_year']}


def _adjustment(month):
    return next((r for r in ADJUSTMENTS if r['start'] <= month <= r['end']), None)


def lump_sum_extra(month, wage):
    """ส่วนเพิ่มเฉพาะ P50 ข้อ 6(2) เมื่อยืนยันเงื่อนไขและค่าจ้างในช่วงลดอัตราแล้ว"""
    row = _adjustment(_month(month))
    if row:
        return dict(extra_raw=_positive(wage) * D(row['extra_pct']) / 100,
                    source_id=row['source_id'])
    return None


def _day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError('ใช้วันที่ ค.ศ. YYYY-MM-DD')
    return parsed


def return_rate(on):
    """อัตราที่มีผล ณ วันอ้างอิง ไม่เหมารวมเป็นอัตราทั้งปี"""
    _day(on)
    if not '2019-06-18' <= on <= '2026-12-30':
        raise ValueError('วันนอกช่วงประกาศแบบมีผลต่อเนื่องที่ตรวจแล้ว')
    rate = next(r for r in reversed(RETURNS) if r['rate_from'] and r['rate_from'] <= on)
    return dict(pct=D(rate['annual_pct']), source_id=rate['source_id'],
                effective=rate['rate_from'])


def period_return(on, *, principal, accrued, numerator, denominator):
    """ผลตอบแทนช่วงอัตราเดียว เมื่อยืนยันฐานและสัดส่วนปีแล้ว ไม่กำหนดจำนวนวันเอง"""
    if type(numerator) is not int or type(denominator) is not int or not 0 < numerator <= denominator:
        raise ValueError('ระบุสัดส่วนปีที่ยืนยันแล้ว')
    rate = return_rate(on)
    base = _amount(principal) + _amount(accrued)
    return dict(**rate, base=base, return_raw=base * rate['pct'] * numerator / (100 * denominator))


def _annual_comparison_rate(year, source_id, months, accrued):
    rule = ANNUAL.get(year)
    # J59 เทียบอัตราที่จ่ายกับอัตราเดิมที่ศาลคงไว้ เฉพาะการจำลองเต็มปี 2551
    if year == 2008 and months == 12 and source_id == 'RET2008':
        rule = ANNUAL[2007]
    if not rule or rule['source_id'] != source_id:
        raise ValueError('ประกาศไม่ตรงปีผลตอบแทนที่ตรวจแล้ว')
    if rule['basis'] == 'principal' and accrued:
        raise ValueError('ปีนี้ใช้เฉพาะเงินต้นเป็นฐาน')
    return dict(source_id=source_id, pct=D(rule['annual_pct']))


def compare_return_methods(*, start, principal, accrued, entitlement=None, observed_return=None,
                           annual_source_id=None, months=None, illustration_rate_id=None):
    """เทียบผลตอบแทนเฉพาะช่วง แยกจากต้นเงินและผลสะสม ไม่อนุมัติยอดจ่าย

    ปกติใช้ฐานคงที่และอัตรา ณ วันเกิดสิทธิภายในช่วงเดียว
    annual_source_id จำลองฐานรวมตามตารางรายปีย้อนหลังเท่านั้น
    ถ้าตารางให้เพียงเศษปี ระบุ months แทนวันเกิดสิทธิ จะไม่เทียบรายวัน
    illustration_rate_id ตรวจเลขในบทความที่ใช้อัตราปีถัดไป แยกจากอัตราที่มีผลจริง
    """
    first = _day(start)
    if first.day != 1:
        raise ValueError('เริ่มต้นเดือน')
    if months is None:
        if entitlement is None:
            raise ValueError('ระบุวันเกิดสิทธิ')
        last = _day(entitlement)
        if first > last or first.year != last.year:
            raise ValueError('ใช้ช่วงเดียวภายในปีปฏิทิน')
        days = (last - first).days + 1
        year_days = date(first.year, 12, 31).timetuple().tm_yday
        fractions = [('months', last.month - first.month + 1, 12),
                     ('days_fixed', days, 365), ('days_in_year', days, year_days)]
    else:
        if (annual_source_id is None or entitlement is not None or
                type(months) is not int or not 1 <= months <= 12):
            raise ValueError('ใช้จำนวนเดือน 1–12 แทนวันที่เฉพาะตารางรายปี')
        fractions = [('months', months, 12)]
    principal, accrued = _money(principal), _money(accrued)
    if not principal:
        raise ValueError('ระบุเงินต้นมากกว่าศูนย์')
    observed = None if observed_return is None else _money(observed_return)
    if illustration_rate_id is not None:
        if (annual_source_id is not None or observed is None or first.month != 1
                or first.year < 2019):
            raise ValueError('จำลองบทความจาก 1 มกราคม ระบุผลตอบแทนและแหล่งอัตราเดียว')
        # บทความคูณอัตราประกาศปีถัดไปกับฐานรวมทั้งปี ไม่ใช้คำนวณสิทธิ
        rule = next((r for r in RETURNS if r['source_id'] == illustration_rate_id
                     and r['rate_from'].startswith(str(first.year + 1) + '-')), None)
        if rule is None:
            raise ValueError('ต้องเป็นประกาศต่อเนื่องที่เริ่มใช้ปีถัดไป')
        rate = dict(source_id=rule['source_id'], pct=D(rule['annual_pct']))
        mode_name = 'illustration_only'
    elif annual_source_id is None:
        mode_name = 'effective'
        rate = return_rate(start)
        if rate['source_id'] != return_rate(entitlement)['source_id']:
            raise ValueError('ใช้ช่วงที่ไม่มีการเปลี่ยนประกาศอัตรา')
    else:
        if first.month != 1:
            raise ValueError('ตารางรายปีเริ่ม 1 มกราคม')
        mode_name = 'annual_replay'
        rate = _annual_comparison_rate(first.year, annual_source_id, months, accrued)
    rows = []
    with localcontext() as ctx:
        ctx.prec = 64
        for basis, numerator, denominator in fractions:
            # ตัวหารคงที่อาจให้ 366/365 ในปีอธิกสุรทิน ทดสอบได้เฉพาะที่นี่
            raw = (principal + accrued) * rate['pct'] * numerator / (100 * denominator)
            half_satang = raw % D('.01') == D('.005')
            for mode in (ROUND_DOWN, ROUND_HALF_UP, ROUND_HALF_EVEN):
                value = raw.quantize(D('.01'), rounding=mode)
                rows.append(dict(basis=basis, numerator=numerator, denominator=denominator,
                                 rounding=mode, interest_raw=raw, candidate=value, half_satang=half_satang,
                                 matches=None if observed is None else value == observed))
    return dict(source_id=rate['source_id'], pct=rate['pct'], rate_mode=mode_name, comparisons=rows)


def common_return_methods(samples):
    """วิธีที่ตรงทุกยอดของชุดเดียวกัน ใช้เฉพาะช่วงอัตราเดียวที่มีผลจริง"""
    common = None
    source = None
    for sample in samples:
        if sample.get('observed_return') is None:
            raise ValueError('ต้องมีผลตอบแทนแยกช่วงทุกตัวอย่าง')
        result = compare_return_methods(**sample)
        if result['rate_mode'] != 'effective' or source not in (None, result['source_id']):
            raise ValueError('แยกชุดตามประกาศที่ใช้จริง ห้ามรวมตัวอย่างย้อนหลัง')
        source = result['source_id']
        hits = {(r['basis'], r['rounding']) for r in result['comparisons'] if r['matches']}
        common = hits if common is None else common & hits
    if common is None:
        raise ValueError('ต้องระบุตัวอย่าง')
    return common


def verified_periods(periods, entitlement):
    """ช่วงต่อเนื่องรวมวันต้นและปลาย ฐาน ผลสะสมยกมาและสัดส่วนปีต้องยืนยันจากบัญชี"""
    if not periods:
        raise ValueError('ต้องระบุช่วงผลตอบแทน')
    end = None
    ledger = []
    total = _amount(periods[0]['accrued'])
    for item in periods:
        start, stop = _day(item['start']), _day(item['end'])
        if start > stop or (end is not None and (start - end).days != 1):
            raise ValueError('ช่วงไม่ต่อเนื่องหรือซ้อนกัน')
        row = period_return(item['start'], principal=item['principal'], accrued=item['accrued'],
                            numerator=item['numerator'], denominator=item['denominator'])
        if row['source_id'] != return_rate(item['end'])['source_id']:
            raise ValueError('แยกช่วงเมื่อเปลี่ยนอัตรา')
        total += row['return_raw']
        ledger.append(dict(row, start=item['start'], end=item['end']))
        end = stop
    if end != _day(entitlement):
        raise ValueError('ตัดผลตอบแทน ณ วันเกิดสิทธิ')
    return total, ledger


def annual_returns(additions, through_year):
    """เงินต้นเพิ่มรายปีที่ตรวจแล้ว ย้อนตามประกาศรายปีเต็มปี ไม่มีการปัดระหว่างทาง"""
    return _annual_ledger(additions, through_year)


def tfpa_lump_sum(additions, *, through_month):
    """จำลอง TFPA67 ตัวอย่าง 2-13/14/16/19 จากเงินต้นเพิ่มรายปีที่ตรวจแล้ว

    ระบุเดือนสุดท้ายตามเหตุเกิดสิทธิและระบุศูนย์ในปีที่ไม่มีเงินเพิ่ม
    คำนวณย้อนหลังตามอัตราประจำปี ไม่ยืนยันอัตรา ณ วันสั่งจ่ายหรือยอดโอน
    """
    year, month = map(int, _month(through_month).split('-'))
    if not 2009 <= year <= 2018:
        raise ValueError('จำลองเฉพาะปีสุดท้าย 2552–2561 ที่มีอัตราระบุปี')
    if not additions or any(type(y) is not int or y not in ANNUAL for y in additions):
        raise ValueError('ต้องมีเงินต้นเพิ่มรายปีในทะเบียน')
    if set(additions) != set(range(min(additions), year + 1)):
        raise ValueError('ระบุทุกปีจนถึงปีสุดท้าย ใส่ 0 เมื่อยืนยันว่าไม่มีเงินเพิ่ม')
    ledger = _annual_ledger(additions, year, tfpa_month=month)
    last = ledger[-1]
    if not last['principal']:
        raise ValueError('ต้องมีเงินต้น')
    return dict(source_id='TFPA67', through_month=through_month, ledger=ledger,
                principal=last['principal'], estimated_return=last['accrued'],
                estimated_total=last['principal'] + last['accrued'])


def _annual_ledger(additions, through_year, *, tfpa_month=None):
    if not additions or through_year not in ANNUAL or not all(
            year in ANNUAL and year <= through_year for year in additions):
        raise ValueError('ใช้เฉพาะปีเต็มที่มีอัตราระบุปี ค.ศ. 1999–2018')
    principal = accrued = D(0)
    ledger = []
    with localcontext() as ctx:
        ctx.prec = 128
        for year in range(min(additions), through_year + 1):
            principal += _money(additions.get(year, 0))
            rule = ANNUAL[year]
            base = principal + (accrued if rule['basis'] == 'principal_plus_returns' else 0)
            interest = base * D(rule['annual_pct']) / 100
            row = dict(year=year, principal=principal, base=base, source_id=rule['source_id'])
            if tfpa_month is not None:
                months = tfpa_month if year == through_year else 12
                raw = interest * months / 12
                if year < 2009 and exact_satang(raw) is None:
                    raise ValueError('ตัวอย่างก่อนปี 2552 ไม่ยืนยันวิธีจัดการเศษสตางค์')
                interest = raw.quantize(D('.01'), rounding=ROUND_DOWN)
                row.update(months=months, interest_raw=raw)
            accrued += interest
            row.update(interest=interest, accrued=accrued)
            ledger.append(row)
    return ledger


def legacy_returns(additions, decision):
    """SSO45 PDF 26–28 เฉพาะปีที่ใช้ยอดเงินสมทบสุทธิและตัดก่อนเดือนวินิจฉัย"""
    when = _day(decision)
    if not 2000 <= when.year <= 2008 or not additions or min(additions) < 1999 or max(additions) > when.year:
        raise ValueError('ปีไม่ตรงช่วงคำนวณตามคู่มือเดิม')
    prior = {y: v for y, v in additions.items() if y < when.year}
    ledger = annual_returns(prior, when.year - 1) if prior else []
    if ANNUAL[when.year - 1]['published'] > decision:
        raise ValueError('ตรวจสิทธิเดิมก่อนประกาศอัตราของปีก่อน')
    principal = sum(_money(v) for v in additions.values())
    accrued = ledger[-1]['accrued'] if ledger else D(0)
    rule = ANNUAL[when.year - 1]
    partial = principal * D(rule['annual_pct']) * (when.month - 1) / 1200
    return dict(ledger=ledger, partial_raw=partial, return_raw=accrued + partial,
                total_raw=principal + accrued + partial, source_id=rule['source_id'])


def lump_sum(payments, *, entitlement, confirmed_return=None, decision=None, periods=None):
    """บำเหน็จปกติ 1–179 งวดหลังตรวจสิทธิ แต่ละงวดเป็นยอดเข้ากลุ่มบุตร/ชราภาพจริง

    employee และ employer ไม่รวมเงินเพิ่มพิเศษ ใส่ wage เฉพาะฐานที่เข้าเงื่อนไข
    ส่วนเพิ่ม ถ้าไม่เข้าเงื่อนไขในช่วงนั้นให้ระบุ wage=0 โดยชัดแจ้ง
    """
    when = _day(entitlement)
    if not '1999-07-01' <= entitlement <= '2026-12-30' or not 1 <= len(payments) < 180:
        raise ValueError('ใช้กับสิทธิบำเหน็จ 1–179 เดือนตามช่วงที่ตรวจแล้ว')
    if sum(x is not None for x in (decision, confirmed_return, periods)) > 1:
        raise ValueError('เลือกวิธีหาผลตอบแทนวิธีเดียว')
    if decision is not None and _day(decision) < when:
        raise ValueError('ตรวจวันวินิจฉัยหรือยอดผลตอบแทนที่ยืนยันแล้ว')
    both = len(payments) >= 12
    refs = ['P42' if entitlement < '2007-09-19' else 'P50', 'TOR69']
    employee = employer = extra = D(0)
    additions = {}
    for m, item in sorted(payments.items()):
        if not FIRST <= _month(m) <= entitlement[:7]:
            raise ValueError('งวดอยู่นอกช่วงชราภาพหรือหลังเกิดสิทธิ')
        if 'employee' not in item or (both and 'employer' not in item):
            raise ValueError(f'ขาดยอดรายฝ่าย {m}')
        own = _money(item['employee'])
        other = _money(item['employer']) if both else D(0)
        employee += own
        employer += other
        year = int(m[:4])
        additions[year] = additions.get(year, D(0)) + own + other
        if both and _adjustment(m):
            if 'wage' not in item:
                raise ValueError(f'ต้องตรวจฐานสำหรับส่วนเพิ่ม {m}')
            if _money(item['wage']):
                supplement = lump_sum_extra(m, item['wage'])
                extra += supplement['extra_raw']
                refs.append(supplement['source_id'])
    ledger = []
    if not both:
        if confirmed_return is not None or decision is not None or periods is not None:
            raise ValueError('งวดต่ำกว่า 12 เดือนไม่บวกผลตอบแทนตามสูตรเดิม')
        interest = D(0)
    elif decision is not None:
        details = legacy_returns(additions, decision)
        interest = details['return_raw']
        ledger = details['ledger']
        refs.extend(['SSO45', details['source_id']] + [r['source_id'] for r in details['ledger']])
    elif periods is not None:
        interest, ledger = verified_periods(periods, entitlement)
        refs.extend(r['source_id'] for r in ledger)
    else:
        interest = None if confirmed_return is None else _money(confirmed_return)
        if entitlement >= '2019-06-18':
            refs.append(return_rate(entitlement)['source_id'])
    total = None if interest is None else employee + employer + extra + interest
    return dict(months=len(payments), employee=employee, employer=employer, extra_raw=extra,
                return_raw=interest, ledger=ledger, total_raw=total, total_exact_satang=exact_satang(total),
                source_ids=' '.join(dict.fromkeys(refs)))


def survivor_balance(*, first_due, death, paid_months, last_pension):
    """เสียชีวิตหลังรับบำนาญอยู่ตาม P50/P65 เฉพาะส่วนของบำนาญเดิม"""
    if not date(2013, 12, 1) <= _day(first_due) <= _day(death) <= date(2026, 12, 30):
        raise ValueError('ตรวจเดือนเริ่มสิทธิและเดือนตาย')
    if type(paid_months) is not int or paid_months < 1:
        raise ValueError('ต้องทราบจำนวนงวดที่รับบำนาญแล้ว')
    elapsed = (int(death[:4]) - int(first_due[:4])) * 12 + int(death[5:7]) - int(first_due[5:7]) + 1
    if paid_months != elapsed:
        raise ValueError('ต้องตรวจงวดที่รับไม่ตรงกับระยะเวลาตั้งแต่เริ่มสิทธิถึงเดือนตาย')
    if paid_months > 60:
        return D(0)
    remaining = 60 - paid_months
    if death < '2022-04-29':
        remaining = 10
    elif first_due < '2022-04-29':
        if not remaining:
            raise ValueError('ต้องตรวจบทเปลี่ยนผ่านเมื่อเสียชีวิตในเดือนที่ 60 พอดี')
        remaining = max(10, remaining)
    return _positive(last_pension) * remaining
