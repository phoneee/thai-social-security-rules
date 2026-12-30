"""ม.33 งวดค่าจ้างรายเดือน นายจ้างรายเดียว หลักฐานประกอบทุกผลลัพธ์"""
import calendar
import csv
import json
import sys
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = ROOT / 'outputs'
SOURCES = {v['id']: v for v in json.loads((DATA/'sources.json').read_text())}
REGIONS = json.loads((DATA/'regions.json').read_text())
for _rule in REGIONS:
    for _party, _parts in _rule.get('split', {}).items():
        if _party != 'government' and sum(map(D, _parts.values())) != D(_rule[_party+'_pct']):
            raise ValueError(f"อัตรารายกรณีไม่เท่าอัตรารวม {_rule['source']} {_party}")
with (DATA/'filing.csv').open(encoding='utf8') as f:
    FILING = list(csv.DictReader(f))
FORMS = (
    ('1995-03', '2002-05', 'F38'), ('1999-01', '2002-05', 'F42'),
    ('2002-05', '2015-10', 'F45'), ('2004-03', '2015-10', 'F46'),
    ('2015-10', '2018-12', 'F58'), ('2018-12', '2026-12', 'F61'),
    ('2026-01', '2026-12', 'F68'),
)
PARTIES = ('government', 'employer', 'employee')
GROUPS = ('four', 'child_old', 'unemployment')
MONTHS = [f'{y}-{m:02}' for y in range(1991, 2027) for m in range(1, 13)]


def intervals(name):
    with (DATA/name).open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    index = {}
    for row in rows:
        first, last = (MONTHS.index(row[k]) for k in ('start', 'end'))
        if first > last:
            raise ValueError(row)
        for month in MONTHS[first:last+1]:
            if month in index:
                raise ValueError(f'ช่วงซ้อน {month}')
            index[month] = row
    if set(index) != set(MONTHS):
        raise ValueError('ช่วงไม่ครบ')
    return index


RATES = intervals('rates.csv')
BASES = intervals('bases.csv')


def contribution(base, pct):
    return (D(base)*D(pct)/100).quantize(D('1'), rounding=ROUND_HALF_UP)


def monthly(month):
    r, b = RATES[month], BASES[month]
    local = [x for x in REGIONS if x['from'] <= month <= x['through']]
    regions = [x['source'] for x in local]
    refs = r['refs'].split()
    legal = bool(set(refs) & set('R34 R41 R43 R45 R52 R55 R56 R63 R64J R64S R65M R65O'.split()))
    if 'R41' in refs and '1998-12' <= month < '2001-01':
        legal = ('R41C' if month < '1999-04' else 'R42') in refs
    gaps = []
    if month < '1991-03':
        status = 'pre_collection'
    elif not legal:
        status = 'corroborated' if {'CAB42', 'SSO45'}.intersection(refs) else 'research'
        gaps.append(r['schedule'])
    elif r['total'] == '-':
        status = 'partial_statute'
        gaps.append(r['schedule'])
    elif r['four'] == '-':
        status = 'total_only'
        gaps.append('ขาดหลักฐานจัดสรรหลังลดหย่อน')
    elif 'AR63' in refs:
        # อัตรารวมมาจากประกาศ ส่วนอัตรารายกรณีมาจากรายงาน สปส. ไม่ใช่บัญชีท้าย
        status = 'reported_split'
    else:
        status = 'statute'
    if '1991-03' <= month < '1995-03':
        gaps.append('ยังไม่พบหลักปัดเศษเดิม แสดงยอดก่อนปัด')
    if month == '1995-03':
        gaps.append('ถึง 29 มี.ค. เงินเดือนหาร 30 เพดานวันละ 500 ตั้งแต่ 30 มี.ค. ฐานเดือนละ 1650–15000 และปัดรายคน แบบขอคืนแยกเดือน ยังขาดวิธีรวมกรณีจ่ายคร่อมวันที่ 30')
    if month == '1998-12':
        gaps.append('พบการนำส่งจากค่าจ้าง ธ.ค. แบบฉบับที่ 2 เริ่ม 25 ม.ค. 2542 ยังขาดวิธีเลือกฐานสองกรณีเมื่อจ่ายก่อนหรือคร่อมวันที่ 31')
    acts = 'L33' if month < '1995-03' else 'L33 L37' if month < '1999-04' else 'L33 L37 G42 L42 ACT33'
    if month == '1995-03':
        acts += ' B38'
    if '1991-03' <= month < '1995-03':
        refs.extend(['OCS35', 'NSO57'])
    if month == '1995-03':
        refs.extend(['OCS35', 'RF38'])
    if month in ('1995-03', '1998-12'):
        refs.extend(['SSO45', 'J43'])
    if month == '1998-12':
        refs.extend(['SSO68H', 'F42', 'CU42A', 'CU42B'])
    extensions = [x['id'] for x in FILING if x['start'] <= month <= x['end']]
    if regions:
        unsplit = [x['source'] for x in local if 'split' not in x]
        gaps.append('ตรวจทะเบียนนายจ้างและผู้ประกันตนตาม ' + ' '.join(regions)
                    + (' ยังไม่ยืนยันการจัดสรรรายกรณีหลังลดหย่อนของ ' + ' '.join(unsplit) if unsplit else ''))
    # แบบที่มีผลในเดือนปฏิทิน ใช้วันยื่นจริงตรวจซ้ำเมื่อเปลี่ยนแบบ
    forms = [code for start, end, code in FORMS if start <= month <= end]
    row = dict(month=month, be=int(month[:4])+543, evidence=status,
               min_thb=b['min'], cap_thb=b['max'], rate_refs=r['refs'],
               schedule=r['schedule'], base_ref=b['ref'], act=acts,
               daily_cap_thb=500 if '1991-03' <= month < '1995-03' else '',
               regional_review=' '.join(regions), filing_refs=' '.join(extensions),
               form_refs=' '.join(forms))
    if row['daily_cap_thb']:
        row['schedule'] += ' ม.6 เงินเดือนหาร 30 ตรวจเพดานวันละ 500 ใช้เงินเดือนที่ได้รับเต็มงวดฐานสูงสุด 15000 ก่อนปัดฝ่ายละ 225 บาท'
    for i, party in enumerate(PARTIES):
        def value(key):
            return r[key].split('/')[i] if r[key] != '-' else ''
        row[party+'_pct'] = value('total') if legal else ''
        row['candidate_'+party+'_pct'] = '' if legal else value('total')
        if party != 'government':
            row[party+'_at_cap_thb'] = contribution(b['max'], value('total')) if b['max'] and row[party+'_pct'] else ''
        for group in GROUPS:
            row[group+'_'+party+'_pct'] = value(group) if legal else ''
        group_rates = [value(g) for g in GROUPS]
        if all(group_rates) and value('total') and sum(map(D, group_rates)) != D(value('total')):
            raise ValueError((month, party))
    row['gap'] = ' | '.join(gaps)
    row['source_ids'] = ' '.join(list(dict.fromkeys(acts.split() + b['ref'].split() + refs + regions
                                          + [x['split_source'] for x in local if 'split' in x] + extensions + forms)))
    for k in row['source_ids'].split():
        if not SOURCES[k]['url'].startswith('https://'):
            raise ValueError(k)
    return row


def daily_breakdown(month, wages):
    """ค่าจ้างที่ทราบแยกวันแล้ว นายจ้างเดียว ยอดก่อนปัดเท่านั้น"""
    row = monthly(month)
    if not row['daily_cap_thb'] or len(wages) != calendar.monthrange(*map(int, month.split('-')))[1]:
        raise ValueError('ต้องระบุค่าจ้างครบทุกวันในงวดฐานรายวัน')
    amounts = [D(str(x)) for x in wages]
    if any(not x.is_finite() or x < 0 or x != x.quantize(D('.01')) for x in amounts):
        raise ValueError('ค่าจ้างรายวันต้องไม่ติดลบและละเอียดถึงสตางค์')
    bases = [min(x, D(row['daily_cap_thb'])) for x in amounts]
    base = sum(bases)
    return historical_result(row, base, daily_bases=bases)


def historical_result(row, base, **details):
    return dict(month=row['month'], base=base, gap=row['gap'], **details,
                sources=[SOURCES[k] for k in row['source_ids'].split()],
                **{p: dict(pct=row[p+'_pct'], raw=base*D(row[p+'_pct'])/100,
                           payable=None) for p in PARTIES})


def explain(month, wage, scope):
    """scope = general เมื่อยืนยันว่าไม่มีข้อยกเว้น หรือชื่อจังหวัดตามทะเบียนที่เข้าเงื่อนไข"""
    row = monthly(month)
    if scope == 'general' and row['daily_cap_thb']:
        if isinstance(wage, str) and wage.lstrip().startswith('['):
            wage = json.loads(wage, parse_float=D)
        if isinstance(wage, list):
            return daily_breakdown(month, wage)
        salary = D(str(wage))
        if not salary.is_finite() or salary <= 0 or salary != salary.quantize(D('.01')):
            raise ValueError('ระบุเงินเดือนเต็มงวดเป็นจำนวนบวกละเอียดถึงสตางค์')
        # 30 × min(salary / 30, 500) เลี่ยงการปัดระหว่างทาง
        ceiling = 30 * row['daily_cap_thb']
        return historical_result(row, min(salary, D(ceiling)), salary=salary,
                                 divisor_days=30, salary_cap=ceiling)
    if not row['employee_pct'] or not row['cap_thb']:
        raise ValueError(row['gap'] or row['schedule'])
    wage = D(str(wage))
    floor = D(row['min_thb'])
    if not wage.is_finite() or wage <= 0 or wage != wage.quantize(D('.01')):
        raise ValueError('ระบุค่าจ้างที่เป็นบวก ทศนิยมไม่เกินสองตำแหน่ง')
    if wage < floor and not {'F46', 'F58', 'F61'}.intersection(row['form_refs'].split()):
        raise ValueError('งวดนี้รองรับค่าจ้างเต็มเดือนตั้งแต่ฐานขั้นต่ำ')
    base = min(max(wage, floor), D(row['cap_thb']))
    override = None
    if scope != 'general':
        matches = [x for x in REGIONS if scope in x['provinces']
                   and x['source'] in row['regional_review'].split()]
        if len(matches) != 1:
            raise ValueError('ไม่พบประกาศเดียวที่ตรงกับงวดและจังหวัดตามทะเบียน')
        override = matches[0]
    result = dict(month=month, wage=wage, scope=scope, cap=row['cap_thb'], base=base,
                  schedule=override['source'] + ' ข้อ 1' if override else row['schedule'],
                  sources=[SOURCES[k] for k in row['source_ids'].split()])
    for party in ('employee', 'employer'):
        pct = (override or row)[party+'_pct']
        parts = None
        if override and 'split' in override:
            parts = {g: base*D(override['split'][party][g])/100 for g in GROUPS}
        elif not override and row['evidence'] in ('statute', 'reported_split'):
            parts = {g: base*D(row[g+'_'+party+'_pct'])/100 for g in GROUPS}
        result[party] = dict(pct=pct, raw=base*D(pct)/100, payable=contribution(base,pct),
                             allocation_raw=parts)
    return result


def write(name, rows):
    with (OUT/name).open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def gap_rows(rows):
    with (DATA/'early-evidence.csv').open(encoding='utf8') as f:
        research = list(csv.DictReader(f))
    for row in rows:
        if not row['gap']:
            continue
        gap = {k: row[k] for k in ('month', 'evidence', 'gap', 'source_ids')}
        match = next((item for item in research
                      if item['start'] <= row['month'] <= item['end']), {})
        for field in ('research_refs', 'old_age_effect', 'benefit_refs'):
            gap[field] = match.get(field, '')
        yield gap


def build():
    OUT.mkdir(exist_ok=True)
    rows = [monthly(m) for m in MONTHS]
    write('monthly.csv', rows)
    write('gaps.csv', list(gap_rows(rows)))
    write('sources.csv', list(SOURCES.values()))
    local = []
    for row in rows:
        for rule in REGIONS:
            if rule['source'] not in row['regional_review'].split():
                continue
            local.append(dict(month=row['month'], source=rule['source'],
                              provinces=' '.join(rule['provinces']),
                              cap_thb=row['cap_thb'], **{
                                  p + '_pct': rule[p + '_pct'] for p in PARTIES[1:]}, **{
                                  p + '_at_cap_thb': contribution(row['cap_thb'], rule[p + '_pct'])
                                  for p in PARTIES[1:]},
                              split_source=rule.get('split_source', ''), **{
                                  f'{g}_{p}_pct': rule.get('split', {}).get(p, {}).get(g, '')
                                  for p in PARTIES for g in GROUPS}))
    write('regional.csv', local)


if __name__ == '__main__':
    if len(sys.argv) == 1:
        build()
    elif len(sys.argv) == 4:
        try:
            print(json.dumps(explain(*sys.argv[1:]), ensure_ascii=False, default=str, indent=2))
        except (ValueError, KeyError, ArithmeticError) as e:
            sys.exit(f'ตรวจงวด ค่าจ้าง หรือขอบเขตอีกครั้ง — {e}')
    else:
        sys.exit('python3 rules.py [YYYY-MM wage general|จังหวัดที่เข้าเงื่อนไข]')
