"""ตรวจเลขจากเอกสารกับกรณีจำลองแยกกัน ตัวเลขจำลองไม่ใช่ UAT ของ สปส."""
import csv
import unittest
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP

from old_age import common_return_methods, compare_return_methods, legacy_returns, return_rate
from rules import DATA, SOURCES


class PublishedExamples(unittest.TestCase):
    def test_cy55_leap_year_exit_and_decision(self):
        with (DATA / 'return-comparisons.csv').open(encoding='utf8') as f:
            row, = (r for r in csv.DictReader(f) if r['source_id'] == 'CY55')
        args = {k: row[k] for k in ('start', 'entitlement', 'principal', 'accrued',
                                    'annual_source_id', 'observed_return')}
        result = compare_return_methods(**args)
        self.assertEqual(result['rate_mode'], 'annual_replay')
        rows = result['comparisons']
        self.assertEqual({(r['numerator'], r['denominator'], r['candidate']) for r in rows
                          if r['rounding'] == ROUND_HALF_UP},
                         {(11, 12, D('542.67')), (333, 365, D('540.10')), (333, 366, D('538.62'))})
        self.assertEqual({(r['basis'], r['rounding']) for r in rows if r['matches']},
                         {('months', ROUND_HALF_UP), ('months', ROUND_HALF_EVEN)})
        # ลองตัดที่วันวินิจฉัยแบบรวมวัน/เดือนนั้น
        later = compare_return_methods(**(args | dict(entitlement='2004-12-10')))
        self.assertFalse(any(r['matches'] for r in later['comparisons']))
        with self.assertRaises(ValueError):
            common_return_methods([args])

    def test_cy55_old_decision_uses_prior_rate_not_reprinted_rate(self):
        payments = dict(enumerate([1700, 3100, 4600, 6400, 8200, 5600], 1999))
        result = legacy_returns(payments, '2004-12-10')
        self.assertEqual(result['source_id'], 'RET2004')
        self.assertEqual(result['partial_raw'], D(29600) * D('.065') * 11 / 12)
        self.assertEqual(result['partial_raw'] - D(29600) * D('.02') * 11 / 12, D(1221))

    def test_sk68_reprinted_numbers_do_not_establish_a_2020_rate(self):
        self.assertIn('SK68', SOURCES)
        self.assertEqual(return_rate('2020-11-30')['pct'], D('4.52'))
        with self.assertRaises(ValueError):
            compare_return_methods(start='2020-01-01', months=11, annual_source_id='RET2005',
                                   principal=29600, accrued=0, observed_return='542.67')

    def test_press_examples_distinguish_half_from_above_half(self):
        expected = {'PC66': ('RET2022', D('1331.235'), True),
                    'PC67': ('RET2023', D('973.4175'), False)}
        with (DATA / 'return-illustrations.csv').open(encoding='utf8') as f:
            for args in csv.DictReader(f):
                source = args.pop('source_id')
                self.assertIn(source, SOURCES)
                effective, raw, tie = expected.pop(source)
                self.assertEqual(return_rate(args.pop('filing'))['source_id'], effective)
                self.assertEqual(return_rate(args['entitlement'])['source_id'], effective)
                result = compare_return_methods(**args)
                self.assertEqual(result['rate_mode'], 'illustration_only')
                hits = [r for r in result['comparisons'] if r['matches']]
                self.assertEqual({(r['numerator'], r['denominator'], r['interest_raw'],
                                   r['half_satang']) for r in hits}, {(9, 12, raw, tie)})
                self.assertEqual({r['rounding'] for r in hits}, {ROUND_HALF_UP, ROUND_HALF_EVEN})
                with self.assertRaises(ValueError):
                    common_return_methods([args])
                del args['illustration_rate_id']
                with self.assertRaises(ValueError):  # มีวันเปลี่ยนอัตราระหว่างช่วง
                    compare_return_methods(**args)
        self.assertFalse(expected)

    def test_illustration_needs_explicit_observation_and_next_year_rate(self):
        args = dict(start='2022-01-01', entitlement='2022-09-30', principal=51300,
                    accrued=0, observed_return='1331.24', illustration_rate_id='RET2023')
        for change in (dict(start='2022-02-01'), dict(annual_source_id='RET2023'),
                       dict(observed_return=None), dict(illustration_rate_id='RET2024'),
                       dict(illustration_rate_id='RET2022')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare_return_methods(**(args | change))


# ชุดจำลองอัตรา RET2023 เลือกฐานให้มีค่ากึ่งสตางค์ที่เลขก่อนปัดเป็นเลขคู่
BASES = ('5550', '5018.75', '5642.50')


def sample(base, observed):
    return dict(start='2024-01-01', entitlement='2024-02-29', principal=base,
                accrued=0, observed_return=observed)


class LeapYearControls(unittest.TestCase):
    def test_each_denominator_has_its_own_exact_tie(self):
        for base, fraction, raw in zip(BASES, [(2, 12), (60, 365), (60, 366)],
                                       ['32.005', '28.545', '32.005']):
            rows = compare_return_methods(**sample(base, None))['comparisons']
            self.assertEqual({(r['numerator'], r['denominator'], r['interest_raw'])
                              for r in rows if r['half_satang']}, {(*fraction, D(raw))})

    def test_three_observations_identify_each_of_nine_hypotheses(self):
        for basis, amounts in {
            'months': ['32.00 28.94 32.53', '32.01 28.94 32.54', '32.00 28.94 32.54'],
            'days_fixed': ['31.56 28.54 32.09', '31.57 28.55 32.09', '31.57 28.54 32.09'],
            'days_in_year': ['31.48 28.46 32.00', '31.48 28.47 32.01', '31.48 28.47 32.00'],
        }.items():
            for mode, values in zip((ROUND_DOWN, ROUND_HALF_UP, ROUND_HALF_EVEN), amounts):
                observations = [sample(b, v) for b, v in zip(BASES, values.split())]
                with self.subTest(basis=basis, mode=mode):
                    self.assertEqual(common_return_methods(observations), {(basis, mode)})

    def test_ambiguous_conflicting_missing_and_mixed_rates(self):
        first = sample('5550', '32.00')
        self.assertEqual(common_return_methods([first]),
                         {('months', ROUND_DOWN), ('months', ROUND_HALF_EVEN)})
        self.assertEqual(common_return_methods([first, sample('5018.75', '28.54')]), set())
        other = first | dict(start='2024-06-01', entitlement='2024-06-30')
        for group in ([], [sample('5550', None)], [first, other]):
            with self.assertRaises(ValueError):
                common_return_methods(group)
