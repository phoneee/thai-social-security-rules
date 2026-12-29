import unittest
from decimal import Decimal as D
from old_age.benefits import ANNUAL, RETURNS
from old_age import (annual_returns, exact_satang, first_pension,
                     legacy_returns, lump_sum, pension_credits, period_return,
                     return_rate, survivor_balance)
from rules import MONTHS, SOURCES


class TestPensionHistory(unittest.TestCase):
    def test_judgment_3616_2564(self):
        # จำลองตำแหน่งงวดก่อนหน้า ใช้จำนวนเดือนและฐานท้ายตาม J64PDF
        months = [m for m in MONTHS if '1999-01' <= m <= '2016-07'][-188:]
        credits = pension_credits([(m, 33, 15000) for m in months[:-54]] +
                                  [(m, 39, None) for m in months[-54:]])
        # เดือนครบอายุตามคำให้การในสำเนา ไม่ใช้คดีนี้ยืนยันเดือนเริ่มจ่าย
        r, = first_pension(credits, age55_month='2017-02',
                           insurance_end_month='2016-08', december_1998=False)
        self.assertEqual(r['months'], 188)
        self.assertEqual(r['monthly_exact_satang'], D('1164.00'))

    def test_multiple_and_assessed(self):
        # นายจ้างหลายรายหรือ ม.33+39 นับหนึ่งเดือนต่อคน
        records = [('2025-10', 33, 0), ('2025-11', 33, 400), ('2025-11', 33, 900),
                   ('2025-12', 33, 12000), ('2025-12', 39, None),
                   ('2026-01', 33, 13000), ('2026-01', 39, None),
                   ('2026-02', 33, 8200), ('2026-03', 39, None)]
        self.assertEqual(pension_credits(records),
                         {'2025-11': 1650, '2025-12': 15000, '2026-01': 17500,
                          '2026-02': 8200, '2026-03': 4800})
        for bad in [[('2025-01', 33, None)], [('2026-01', 39, None)]*2,
                    [('2026-01', 40, 100)], [('1998-12', 33, 10000)]]:
            with self.assertRaises(ValueError):
                pension_credits(bad)

    def test_skip_zero_not_unknown(self):
        months = [m for m in MONTHS if m >= '2000-01'][:181]
        data = [(m, 33, 0 if m == months[-2] else 12000) for m in months]
        credits = pension_credits(data)
        def result():
            return first_pension(credits, age55_month='2023-01',
                                 insurance_end_month=months[-1], december_1998=False)[0]
        r = result()
        self.assertEqual(r['months'], 180)
        self.assertEqual(r['basis_months'][0], months[-61])
        self.assertNotIn(months[-2], r['basis_months'])
        self.assertEqual(r['monthly_exact_satang'], D('2400.00'))
        credits[months[-1]] = None
        self.assertIsNone(result()['monthly_exact_satang'])
        credits[months[-1]] = D('12001.50')
        self.assertEqual(result()['monthly_raw'], D('2400.005'))
        self.assertIsNone(result()['monthly_exact_satang'])


class TestLumpSum(unittest.TestCase):
    def test_official_example(self):
        # SSO45 หน้า 22–24 รายการสมมติแยกรายเดือนที่รวมได้ตามตัวอย่าง
        payments = {f'{year}-{m:02}': dict(employee=100, employer=100)
                    for year, n in [(1999,10),(2000,9),(2001,10)] for m in range(1,n+1)}
        r = lump_sum(payments, entitlement='2002-01-31', decision='2002-03-01')
        self.assertEqual(r['return_raw'], D('472.80'))
        self.assertEqual(r['total_exact_satang'], D('6272.80'))
        self.assertEqual(r['extra_raw'], 0)

    def test_research_example(self):
        additions = dict(enumerate([1700,3100,4600,6400,8200,5600], start=1999))
        # เทียบ 11/12 ตามตาราง RSU109 โดยจำลองเดือนวินิจฉัย ธ.ค.
        r = legacy_returns(additions, '2004-12-15')
        self.assertEqual(r['source_id'], 'RET2004')
        self.assertEqual(r['ledger'][-1]['interest'], 1560)
        # ตารางใช้ 2% ของปี 2547 ที่ประกาศ มี.ค. 2548 ย้อนหลัง
        self.assertEqual(r['partial_raw'], D(29600)*D('0.065')*11/12)
        retrospective = D(29600)*D('0.02')*11/12
        self.assertEqual(round(retrospective,2), D('542.67'))
        self.assertIsNone(exact_satang(retrospective))
        self.assertEqual(round(29600+r['ledger'][-1]['accrued']+retrospective,2),D('32995.27'))

    def test_compounding_boundary(self):
        rows = annual_returns({2007: 1000, 2009: 200}, 2009)
        self.assertEqual([r['base'] for r in rows], [1000,1000,1264])
        self.assertEqual(rows[-1]['interest'], D('51.192'))
        self.assertEqual(rows[-1]['source_id'], 'RET2010')
        with self.assertRaises(ValueError):
            annual_returns({2018: 100}, 2019)

    def test_rates(self):
        self.assertEqual(len(RETURNS),27)
        self.assertEqual(sorted(ANNUAL),list(range(1999,2019)))
        for r in RETURNS:
            self.assertIn(r['source_id'],SOURCES)
            if r['rate_from']:
                self.assertEqual(return_rate(r['rate_from'])['source_id'],r['source_id'])
        self.assertEqual(return_rate('2026-04-01')['pct'],D('2.81'))
        self.assertEqual(return_rate('2026-04-02')['pct'],D('2.97'))
        self.assertEqual(period_return('2026-10-01',principal=9000,accrued=1000,
                                       numerator=1,denominator=2)['return_raw'], D('148.5'))

    def test_periods_stop_at_entitlement(self):
        # สัดส่วนสมมติที่ผู้เรียกยืนยัน ไม่ใช่ข้อสรุปเรื่องตัวหารของ สปส.
        payments = {f'2025-{m:02}': dict(employee=400, employer=400) for m in range(1,13)}
        periods = [dict(start='2026-01-01', end='2026-04-01', principal=9600, accrued=400,
                        numerator=1, denominator=4),
                   dict(start='2026-04-02', end='2026-07-01', principal=9600, accrued=400,
                        numerator=1, denominator=4)]
        def calculate():
            return lump_sum(payments, entitlement='2026-07-01', periods=periods)
        result = calculate()
        self.assertEqual(result['return_raw'], D('544.50'))
        self.assertEqual(result['total_exact_satang'], D('10144.50'))
        self.assertEqual([r['source_id'] for r in result['ledger']], ['RET2025','RET2026'])
        for start, end in [('2026-04-03','2026-07-01'), ('2026-04-02','2026-07-02'),
                           ('2026-04-01','2026-07-01')]:
            periods[-1].update(start=start, end=end)
            with self.assertRaises(ValueError):
                calculate()
        periods[0]['end'] = '2026-03-31'
        with self.assertRaises(ValueError):
            calculate()

    def test_tiers_and_gaps(self):
        months = [m for m in MONTHS if m >= '2025-01']
        data = {m: dict(employee=450,employer=450) for m in months[:11]}
        self.assertEqual(lump_sum(data,entitlement='2026-05-01')['total_raw'],4950)
        data['2025-12'] = dict(employee=450,employer=450)
        self.assertIsNone(lump_sum(data,entitlement='2026-05-01')['total_raw'])
        r = lump_sum(data,entitlement='2026-05-01',confirmed_return='170.23')
        self.assertEqual(r['total_exact_satang'],D('10970.23'))
        self.assertIn('RET2026',r['source_ids'])
        data['2022-05'] = dict(employee=5,employer=5)
        with self.assertRaises(ValueError):
            lump_sum(data,entitlement='2026-05-01',confirmed_return=0)
        data['2022-05']['wage']=10000
        r = lump_sum(data,entitlement='2026-05-01',confirmed_return='170.23')
        self.assertEqual(r['total_exact_satang'],D('11275.23'))
        self.assertIn('LS65B',r['source_ids'])
        for n in (0,179,180):
            data = {m: dict(employee=100,employer=100,wage=0) for m in MONTHS[-n:]} if n else {}
            if n == 179:
                self.assertEqual(lump_sum(data,entitlement='2026-12-30',confirmed_return=100)['total_raw'],35900)
            else:
                with self.assertRaises(ValueError):
                    lump_sum(data,entitlement='2026-12-30')

    def test_survivor(self):
        def balance(first,death,count):
            return survivor_balance(first_due=first,death=death,paid_months=count,last_pension=3000)
        self.assertEqual(balance('2020-01-01','2022-04-28',28),30000)
        self.assertEqual(balance('2020-01-01','2022-04-29',28),96000)
        self.assertEqual(balance('2018-01-01','2022-04-29',52),30000)
        self.assertEqual(balance('2022-05-01','2026-08-20',52),24000)
        self.assertEqual(balance('2017-01-01','2021-12-10',60),30000)
        self.assertEqual(balance('2018-01-01','2023-01-10',61),0)
        with self.assertRaises(ValueError):
            balance('2018-01-01','2022-12-10',60)
        with self.assertRaises(ValueError):
            balance('2018-01-01','2022-12-10',58)
