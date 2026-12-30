"""แยกยอดที่จ่ายแล้ว คำพิพากษา และตัวอย่างสอนคำนวณ ม.33/39"""
import csv
import unittest
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP

from old_age import annual_returns, compare_return_methods, lump_sum_extra
from rules import DATA, SOURCES


class ObservedReturns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = {}
        with (DATA / 'return-comparisons.csv').open(encoding='utf8') as f:
            for row in csv.DictReader(f):
                key = row.pop('source_id'), row.pop('locator'), row.pop('kind')
                if key[0] not in SOURCES or key in cls.results:
                    raise ValueError(key)
                row['entitlement'] = row['entitlement'] or None
                row['months'] = int(row['months']) if row['months'] else None
                cls.results[key] = compare_return_methods(**row)['comparisons']

    def test_bp63_month_fraction_nearest_but_not_tie(self):
        rows = self.results['BP63', '52', 'training']
        self.assertEqual({(r['numerator'], r['denominator']) for r in rows}, {(11, 12)})
        self.assertEqual({r['rounding']: r['candidate'] for r in rows},
                         {ROUND_DOWN: D('542.66'), ROUND_HALF_UP: D('542.67'),
                          ROUND_HALF_EVEN: D('542.67')})
        self.assertEqual({r['rounding'] for r in rows if r['matches']},
                         {ROUND_HALF_UP, ROUND_HALF_EVEN})
        prior = annual_returns(dict(enumerate([1700, 3100, 4600, 6400, 8200], 1999)), 2003)[-1]
        interest = prior['accrued'] + D('542.67')
        self.assertEqual(interest, D('3395.27'))
        self.assertEqual(prior['principal'] + 5600 + interest, D('32995.27'))
        self.assertEqual(D('3395.28') - interest, D('.01'))  # ตัวบวกในภาพขัดกับยอดรวม

    def test_j59_paid_and_adjudicated_are_not_two_payments(self):
        amounts = {}
        for kind in ('paid', 'adjudicated'):
            rows = self.results['J59', '9484/2559', kind]
            self.assertEqual(len(rows), 3)  # ไม่สมมติวันสิ้นสภาพ
            self.assertTrue(all(r['basis'] == 'months' and r['matches'] for r in rows))
            amounts[kind] = rows[0]['candidate']
        self.assertEqual(amounts, {'paid': D('89.13'), 'adjudicated': D('5615.44')})
        self.assertEqual(amounts['adjudicated'] - amounts['paid'], D('5526.31'))

    def test_tfpa_dates_distinguish_fraction_then_rounding(self):
        matches = {}
        for page in ('44', '46', '49'):
            rows = self.results['TFPA67', page, 'training']
            self.assertEqual(len(rows), 9)
            matches[page] = {(r['basis'], r['rounding']) for r in rows if r['matches']}
        self.assertEqual(matches['44'], {('months', mode) for mode in
                                         (ROUND_DOWN, ROUND_HALF_UP, ROUND_HALF_EVEN)})
        self.assertEqual(matches['46'], {('months', ROUND_DOWN)})
        self.assertEqual(matches['49'], {('months', ROUND_DOWN)})

    def test_es67_screen_total_includes_government_column(self):
        # เทียบตัวเลขที่ฐานสมมติ 15,000 ไม่อนุมานฐานจริงของบุคคลจากยอดหน้าจอ
        for year, months, amount in [(2021, (1, 2, 3), '457.50'), (2022, (5, 6, 7), '1327.50')]:
            self.assertEqual(sum(lump_sum_extra(f'{year}-{m:02}', 15000)['extra_raw']
                                 for m in months), D(amount))
        govt = D('332.52') + D('457.50') + D('1327.50')
        self.assertEqual(govt, D('2117.52'))
        self.assertEqual(D('54238.22') + D('54440.36') + govt, D('110796.10'))
        self.assertFalse({'ES67', 'J57'} & {key[0] for key in self.results})

    def test_replay_requires_valid_rate_basis_and_cutoff(self):
        original = dict(start='2008-01-01', annual_source_id='RET2009', months=12,
                        principal=89134, accrued=0)
        for changes in [dict(months=i) for i in (None, 0, 13, True)] + [
                dict(entitlement='2008-12-31'), dict(start='2008-02-01'), dict(accrued=1),
                dict(annual_source_id='RET2008', months=11), dict(annual_source_id=None),
                dict(annual_source_id='RET2010'), dict(start='2024-01-01', annual_source_id='RET2024')]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                compare_return_methods(**(original | changes))

    def test_unknown_day_sweep_in_leap_years(self):
        # ลองทุกจำนวนวันเต็มโดยไม่บันทึกวันสมมติเป็นวันเกิดสิทธิจริง
        for year, source, principal, target, expected in [
                (2004, 'RET2005', 29600, '542.67', set()),
                (2008, 'RET2009', 89134, '89.13', {('days_fixed', 365), ('days_in_year', 366)})]:
            start = date(year, 1, 1)
            hits = set()
            for offset in range(366):
                end = start + timedelta(days=offset)
                result = compare_return_methods(start=start.isoformat(), entitlement=end.isoformat(),
                                                principal=principal, accrued=0,
                                                annual_source_id=source, observed_return=target)
                hits.update((r['basis'], r['numerator']) for r in result['comparisons']
                            if r['basis'] != 'months' and r['matches'])
            self.assertEqual(hits, expected)

    def test_full_leap_year_fixed_denominator_is_comparison_only(self):
        rows = compare_return_methods(start='2008-01-01', entitlement='2008-12-31',
                                      annual_source_id='RET2009', principal=89134, accrued=0,
                                      observed_return='89.13')['comparisons']
        self.assertEqual({(r['numerator'], r['denominator']) for r in rows if r['matches']},
                         {(12, 12), (366, 366)})
        self.assertEqual(sum(r['matches'] for r in rows), 6)
