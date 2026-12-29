"""ตรวจตัวอย่าง TFPA/SET ปี 2567 แยกจากกฎจ่ายเงินและกรณีเฉพาะคดี"""
import unittest
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_UP

from old_age import annual_returns, exact_satang, legacy_returns, tfpa_lump_sum
from old_age.benefits import RETURNS
from rules import SOURCES


class TestHistoricalExamples(unittest.TestCase):
    def test_old_decision_month_excluded(self):
        # TFPA67 PDF 41 ต.ค. 2548 จึงใช้ 9/12 กับอัตรา 2% ของปี 2547
        additions = dict(enumerate([700, 800, 2400, 2800, 3600, 0, 0], 1999))
        result = legacy_returns(additions, '2005-10-02')
        self.assertEqual(result['partial_raw'], D('154.50'))
        self.assertEqual(result['total_raw'], D('11854.20'))

    def test_full_year_and_truncation_before_compounding(self):
        # 2-13 ทำงานถึง 31 ธ.ค. 2556 ออกจากงาน 1 ม.ค. 2557
        additions = dict(enumerate([6600, 7920, 9120, 9600, 10080, 10320, 10800], 2007))
        r = tfpa_lump_sum(additions, through_month='2013-12')
        self.assertIn(r['source_id'], SOURCES)
        ledger = r['ledger']
        self.assertEqual(ledger[2]['interest_raw'], D('974.84796'))
        self.assertEqual(ledger[3]['base'], D('34645.16'))
        self.assertEqual([row['interest'] for row in ledger],
                         list(map(D, '415.80 14.52 974.84 1472.41 1884.86 2423.70 3058.43'.split())))
        self.assertEqual(r['estimated_total'], D('74684.56'))
        # ไม่ปัดระหว่างปีแล้วปัดครั้งเดียวจะต่างกัน 3 สตางค์
        raw = annual_returns(additions, 2013)[-1]['accrued']
        self.assertEqual(raw.quantize(D('.01'), rounding=ROUND_HALF_UP), D('10244.59'))
        self.assertEqual(r['estimated_return'], D('10244.56'))

    def test_entitlement_month_included_without_contributions(self):
        # 2-14 ครบอายุ 3 พ.ค. 2556 ยื่น มี.ค. 2557 ไม่มีเงินเพิ่มปี 2554–56
        additions = dict(enumerate([6600, 7920, 9120, 9600, 0, 0, 0], 2007))
        r = tfpa_lump_sum(additions, through_month='2013-05')
        last = r['ledger'][-1]
        self.assertEqual((last['months'], last['base'], last['interest']),
                         (5, D('39151.19'), D('696.56')))
        self.assertEqual(r['estimated_total'], D('39847.75'))

    def test_death_and_disability(self):
        # 2-16 และ 2-19 ใช้ยอดรายปีตามตาราง PDF 46, 49
        additions = dict(enumerate([4000] + [10000] * 15 + [9000], 2002))
        for month, interest, total in [('08', '4626.36', '224232.41'),
                                       ('11', '6361.25', '225967.30')]:
            with self.subTest(month=month):
                r = tfpa_lump_sum(additions, through_month='2018-' + month)
                last = r['ledger'][-1]
                self.assertEqual(last['base'], D('219606.05'))
                self.assertEqual(last['interest'], D(interest))
                nearest = last['interest_raw'].quantize(D('.01'), rounding=ROUND_HALF_UP)
                self.assertEqual(nearest - D(interest), D('.01'))
                self.assertEqual(r['estimated_total'], D(total))

    def test_half_satang_is_an_assumption(self):
        # ข้อมูลสมมติสำหรับแยกวิธีปัด ไม่มีคำสั่งจ่ายจริงรองรับยอดกึ่งกลาง
        r = tfpa_lump_sum({2013: 1050}, through_month='2013-12')
        raw = r['ledger'][0]['interest_raw']
        self.assertEqual(raw, D('44.835'))
        self.assertEqual(r['estimated_return'], D('44.83'))
        self.assertEqual(raw.quantize(D('.01'), rounding=ROUND_HALF_UP), D('44.84'))
        self.assertIsNone(exact_satang(raw))

    def test_no_extrapolation(self):
        for data, cutoff in [({2019: 100}, '2019-05'), ({2008: 500}, '2008-12'),
                             ({2007: 123, 2008: 0, 2009: 0}, '2009-12'),
                             ({2013: 100, 2015: 0}, '2015-01'), ({2013: 0}, '2013-01')]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                tfpa_lump_sum(data, through_month=cutoff)

    def test_judgment_9484_2559_protected_rate(self):
        # ตรวจเฉพาะยอดตามคดี ไม่ถือว่าคดีชี้วิธีปัดทั่วไป
        self.assertIn('J59', SOURCES)
        base = D(89134)
        # ใช้เฉพาะอัตราจากสองประกาศกับฐานเดียวกัน ณ สิ้นปี 2551
        rates = {r['source_id']: D(r['annual_pct']) for r in RETURNS}
        protected = base * rates['RET2008'] / 100
        later = base * rates['RET2009'] / 100
        self.assertEqual((protected, later), (D('5615.442'), D('89.134')))
        for mode in (ROUND_DOWN, ROUND_HALF_UP):
            amounts = [n.quantize(D('.01'), rounding=mode) for n in (protected, later)]
            self.assertEqual(amounts, [D('5615.44'), D('89.13')])
            self.assertEqual(amounts[0] - amounts[1], D('5526.31'))
