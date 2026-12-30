"""ข้อมูลจำลองเพื่อแยกสมมติฐาน ไม่ใช่ชุด UAT หรือผลจ่ายของ สปส."""
import unittest
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP

from old_age import compare_return_methods, lump_sum


def compare(start, end, amount=10000, observed=None):
    return compare_return_methods(start=start, entitlement=end, principal=amount,
                                  accrued=0, observed_return=observed)['comparisons']


class ReturnMethods(unittest.TestCase):
    def test_leap_day_distinguishes_divisors(self):
        rows = compare('2024-01-01', '2024-02-29')
        results = {(r['numerator'], r['denominator']): r['candidate']
                   for r in rows if r['rounding'] == ROUND_DOWN}
        # อัตรา RET2023 ยังมีผล ณ ก.พ. 2567
        self.assertEqual(results, {(2, 12): D('57.66'), (60, 365): D('56.87'),
                                   (60, 366): D('56.72')})
        self.assertTrue(all(r['matches'] is None for r in rows))

    def test_inclusive_day_and_month(self):
        rows = compare('2026-05-01', '2026-05-01', observed='0.81')
        self.assertEqual({r['numerator'] for r in rows}, {1})
        # ปีปกติแยกตัวหารคงที่กับจำนวนวันจริงของปีไม่ได้
        self.assertEqual({r['basis'] for r in rows if r['matches']},
                         {'days_fixed', 'days_in_year'})

    def test_two_half_satang_cases_separate_rounding_methods(self):
        def monthly(amount):
            return {r['rounding']: r['candidate']
                    for r in compare('2026-05-01', '2026-05-31', amount)
                    if r['basis'] == 'months'}
        # 2.97% ต่อปี ผลเมื่อคิด 1/12 เป็น 24.255 และ 25.245 บาท
        self.assertEqual(monthly(9800), {ROUND_DOWN: D('24.25'), ROUND_HALF_UP: D('24.26'),
                                         ROUND_HALF_EVEN: D('24.26')})
        self.assertEqual(monthly(10200), {ROUND_DOWN: D('25.24'), ROUND_HALF_UP: D('25.25'),
                                          ROUND_HALF_EVEN: D('25.24')})

    def test_isolated_return_not_whole_transfer(self):
        out = compare_return_methods(start='2026-05-01', entitlement='2026-05-03',
                                     principal=9600, accrued=200, observed_return='24.25')
        self.assertEqual(out['source_id'], 'RET2026')
        self.assertEqual([(r['basis'], r['rounding']) for r in out['comparisons'] if r['matches']],
                         [('months', ROUND_DOWN)])
        self.assertFalse(any(r['matches'] for r in compare('2026-05-01', '2026-05-03',
                                                           9800, '9824.25')))
        payments = {f'2025-{m:02}': dict(employee=400, employer=400) for m in range(1, 13)}
        self.assertIsNone(lump_sum(payments, entitlement='2026-05-03')['total_exact_satang'])

    def test_unsupported_comparisons(self):
        for start, end in [('2026-04-01', '2026-04-02'), ('2025-12-01', '2026-01-01'),
                           ('2026-05-02', '2026-05-15'), ('2026-06-01', '2026-05-31'),
                           ('2018-05-01', '2018-05-03')]:
            with self.subTest(start=start), self.assertRaises(ValueError):
                compare(start, end)
        with self.assertRaises(ValueError):
            compare('2026-05-01', '2026-05-31', observed='24.255')
