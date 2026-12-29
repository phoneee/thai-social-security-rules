import csv
import unittest
from decimal import Decimal as D

from old_age import first_pension, lump_sum_extra, pension_start, resumed_pension
from rules import DATA, MONTHS, SOURCES, gap_rows, monthly


class TestOldAge(unittest.TestCase):
    def calculate(self, credits, december=None, end='2026-11'):
        return first_pension(credits, age55_month='2020-06', insurance_end_month=end,
                             december_1998=december)

    def test_earliest_and_december(self):
        # ฎีกา 783/2550 มีข้อเท็จจริงว่า ธ.ค. 2541 ถึง ก.พ. 2545 รวม 39 เดือน
        records = {m: None for m in MONTHS if '1991-03' <= m <= '2002-02' and m != '1998-12'}
        self.assertEqual(self.calculate(records, True)[0]['months'], 39)
        self.assertEqual(self.calculate(records, False)[0]['months'], 38)
        self.assertEqual(self.calculate({'1995-03': None}, False)[0]['months'], 0)

    def test_thresholds(self):
        months = [m for m in MONTHS if m >= '1999-01']
        for size, expected in [(179, [None, 3000]), (180, [3000, 3000]),
                               (190, [3000, 3000]), (191, [3000, 3225])]:
            results = self.calculate(dict.fromkeys(months[:size], 15000))
            self.assertEqual([r['monthly_raw'] for r in results], expected)
            self.assertEqual([r['months'] for r in results], [size, size+1])
        self.assertEqual(self.calculate(dict.fromkeys(months[:180], 1650), False)[0]['monthly_raw'],720)

    def test_mixed_and_missing(self):
        months = [m for m in MONTHS if m >= '1999-01'][:181]
        records = dict.fromkeys(months, None)
        del records[months[30]]
        records.update(dict.fromkeys(months[-60:-30], 15000))
        records.update(dict.fromkeys(months[-30:], 4800))
        self.assertEqual(self.calculate(records, False)[0]['monthly_raw'], 1980)
        records[months[-1]] = None
        result = self.calculate(records, False)[0]
        self.assertEqual(result['missing_bases'], [months[-1]])
        self.assertEqual(result['pct'], 20)
        self.assertIsNone(result['monthly_raw'])

    def test_previous_right_3307(self):
        for months, amount in [(11,'2644.40'), (12,'2842.73'), (60,'3636.05')]:
            self.assertEqual(resumed_pension(resume_due_month='2019-03', previous_pension='2644.40',
                                             previous_average=13222, new_months=months), D(amount))

    def test_rule_date_and_inputs(self):
        self.assertEqual(pension_start('2025-12','2024-01'),'2026-01')
        self.assertEqual(pension_start('2021-05','2026-02'),'2026-03')
        self.assertEqual(pension_start('2021-05','2021-05'),'2021-06')
        for data in [{'1998-12': 15000}, {'1999-13': 15000}, {'2026-12': 1000}]:
            with self.assertRaises(ValueError):
                self.calculate(data)
        with self.assertRaises(ValueError):
            self.calculate({}, end='2027-08')
        with self.assertRaises(ValueError):
            self.calculate({}, 'unknown')

    def test_zero_is_not_proof_of_credit(self):
        for value in (0, 'NaN', -1, 'missing'):
            with self.assertRaises(ValueError):
                self.calculate({'2001-01': value}, False)

    def test_extra(self):
        for month, extra in [('2009-07',100), ('2012-06',100), ('2021-01',45),
                             ('2021-03',130), ('2022-05',295)]:
            self.assertEqual(lump_sum_extra(month, 10000)['extra_raw'], extra)
        for month in ('2012-07', '2021-04', '2022-08', '2022-10'):
            self.assertIsNone(lump_sum_extra(month, 10000))

    def test_authorities_and_month_refs(self):
        with (DATA/'decision-authority.csv').open() as f:
            for r in csv.DictReader(f):
                self.assertTrue(set(r['source_ids'].split()) <= SOURCES.keys())
        rows = list(gap_rows(monthly(m) for m in MONTHS))
        self.assertEqual(sum(bool(r['old_age_effect']) for r in rows), 50)
        for r in rows:
            self.assertTrue(set(r['benefit_refs'].split()) <= SOURCES.keys())
