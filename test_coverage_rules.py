"""ข้อมูลจำลองทั้งหมด ยอดเปรียบเทียบก่อนปัด ไม่ใช่ผลสั่งจ่าย"""
from datetime import date as d
from decimal import Decimal
from fractions import Fraction
import unittest

import coverage_rules as c


def contributions(n):
    return [(f'{2009 + i//12}-{i%12+1:02d}', 33,
             dict(employee=300, employer=300, wage=0)) for i in range(n)]


class Nine(unittest.TestCase):
    def test_l01_age(self):
        def entry(at, continuous=False, born=d(1965, 6, 1)):
            return c.covered33(born, at, employee=True, in_scope=True,
                               insured_continuously_since_60=continuous)
        self.assertFalse(entry(d(2025, 5, 31), born=d(2010, 6, 1)))
        self.assertTrue(entry(d(2025, 6, 1), born=d(2010, 6, 1)))
        self.assertTrue(entry(d(2025, 6, 1)))
        self.assertFalse(entry(d(2025, 6, 2)))
        self.assertTrue(entry(d(2025, 6, 2), True))

    def test_l01_status(self):
        for employee, scope in [(False, True), (True, False)]:
            self.assertFalse(c.covered33(d(1985, 1, 1), d(2025, 1, 1), employee=employee,
                                         in_scope=scope, insured_continuously_since_60=False))
        with self.assertRaises(ValueError):
            c.covered33(d(1985, 1, 1), d(2025, 1, 1), employee=True,
                        in_scope=None, insured_continuously_since_60=False)

    def test_l02_clock(self):
        def within(n, day):
            return c.application39(n, d(2025, 1, 10), d(2025, 7, day), under_38_2=True)
        self.assertEqual([within(12, n) for n in (9, 10, 11)], [True, True, False])
        self.assertFalse(within(11, 9))
        self.assertFalse(within(9, 9))

    def test_l02_end(self):
        end = d(2023, 8, 31)
        self.assertFalse(c.application39(12, end, d(2024, 2, 29), under_38_2=False))
        self.assertTrue(c.application39(12, end, d(2024, 2, 29), under_38_2=True))
        self.assertTrue(c.application39(12, end, d(2024, 3, 1), under_38_2=True,
                                        deadline=d(2024, 3, 1)))

    def test_l04_resume(self):
        def probe(day, **kw):
            return c.extended_cover(d(2000, 8, 1), day, exit_clause='38.2', qualified=True, **kw)
        self.assertEqual(probe(d(2001, 1, 31)), 'chapters_2_to_5')
        self.assertEqual(probe(d(2001, 2, 1)), 'outside_extension')
        self.assertEqual(probe(d(2001, 2, 7), next_cover=d(2001, 2, 1)), 'new_cover_review')
        self.assertEqual(probe(d(2001, 2, 7), verified_end_exclusive=d(2001, 8, 1)), 'chapters_2_to_5')

    def test_l04_scope(self):
        for clause in ('41.3', '41.4', '41.5'):
            self.assertEqual(c.extended_cover(d(2024, 9, 1), d(2025, 1, 1),
                             exit_clause=clause, qualified=False), 'outside_extension')
        with self.assertRaises(ValueError):
            c.extended_cover(d(2024, 9, 1), d(2025, 1, 1), exit_clause='41.2', qualified=True)

    def test_l05_entry(self):
        kw = dict(permitted_status=True, employee33=False, insured39=False, excluded_public=False)
        born = d(1955, 6, 24)
        self.assertFalse(c.entry40(born, d(2020, 6, 23), **kw))
        self.assertTrue(c.entry40(born, d(2020, 6, 24), **kw))
        self.assertFalse(c.entry40(born, d(2020, 6, 25), **kw))
        for field in kw:
            self.assertFalse(c.entry40(born, d(2020, 6, 24), **dict(kw, **{field: not kw[field]})))

    def test_l05_exit(self):
        for reason in ('33', '39', 'opt_out'):
            self.assertEqual(c.exit40(reason), 'retain_disability_and_old_age')
        self.assertEqual(c.exit40('death'), 'survivor_review')

    def test_b03_limits(self):
        for n in (11, 180):
            with self.assertRaises(ValueError):
                c.grant33_39(contributions(n), '2025-01-01')
        for n in (12, 179):
            row = c.grant33_39(contributions(n), '2025-01-01', confirmed_return=25)
            self.assertEqual(row['total_raw'], n * 600 + 25)

        adjusted = contributions(12)
        adjusted[6][2]['wage'] = 10000  # ก.ค. 2552 ส่วนเพิ่ม 1% เมื่อเข้าเงื่อนไข
        row = c.grant33_39(adjusted, '2025-01-01', confirmed_return=25)
        self.assertEqual((row['extra_raw'], row['total_raw']), (100, 7325))
        del adjusted[6][2]['wage']
        with self.assertRaises(ValueError):
            c.grant33_39(adjusted, '2025-01-01', confirmed_return=25)

    def test_b03_gaps(self):
        rows = contributions(13)[1:]
        rows[0] = ('2008-12', 39, dict(employee=144, employer=0))
        result = c.grant33_39(rows, '2025-01-01')
        self.assertEqual((result['employee'], result['employer']), (3444, 3300))
        self.assertIsNone(result['total_raw'])
        for bad in [('2008-12', 33, rows[1][2]), ('2014-01', 40, rows[1][2])]:
            with self.assertRaises(ValueError):
                c.grant33_39(rows + [bad], '2025-01-01')

    def test_b06_routes(self):
        kw = dict(foreign=True, agreement=True, ended=True, nonresident_intent=True, filed_proof=True)
        self.assertEqual([c.foreign_route(d(2025, 1, 1), n, **kw) for n in (11, 12, 179, 180)],
                         ['insured_only', 'both_and_return', 'both_and_return', 'review_pension_overlap'])
        for field in kw:
            self.assertEqual(c.foreign_route(d(2025, 1, 1), 12, **dict(kw, **{field: False})),
                             'check_ordinary_and_evidence')
        with self.assertRaises(ValueError):
            c.foreign_route(d(2025, 1, 1), 12, **dict(kw, agreement=None))

    def test_v01_history(self):
        self.assertEqual([c.annual40(y) for y in range(2537, 2543)], [2880]*2 + [3110]*2 + [3360]*2)
        self.assertEqual([c.legacy40_route(d(2015, 9, 25), n, minimum_funded=ok)
                          for n, ok in [(419, False), (420, False), (419, True)]],
                         ['grant', 'pension', 'pension'])
        with self.assertRaises(ValueError):
            c.legacy40_route(d(2015, 9, 26), 420, minimum_funded=True)
        self.assertEqual(c.legacy_pension40(12000, 2, '0.05', 120), Fraction(205, 2))

    def test_v01_transfer(self):
        for key in ('transfer', 'refund'):
            row = c.settle_legacy40(100, 2, 100, election=key, filed=d(2015, 9, 26),
                                    already_settled=False)
            self.assertEqual(row, {key: 202})
        for choice, done in [(None, False), ('refund', True)]:
            with self.assertRaises(ValueError):
                c.settle_legacy40(100, 2, 100, election=choice, filed=d(2016, 3, 23),
                                  already_settled=done)

    def test_v01_deadline(self):
        def settle(day, choice):
            return c.settle_legacy40(100, 2, 100, election=choice, filed=day, already_settled=False)
        self.assertEqual(settle(d(2016, 3, 23), 'transfer'), {'transfer': 202})
        self.assertEqual(settle(d(2016, 3, 24), 'refund'), {'refund': 202})
        for day in (d(2015, 9, 25), d(2016, 3, 24)):
            with self.assertRaises(ValueError):
                settle(day, 'transfer')

    def test_v03_switch(self):
        a, b = d(2024, 1, 10), d(2024, 2, 1)
        row = c.savings40(2, [(a, 3)], [(a, [1000]), (b, [0, 0])], b)
        self.assertEqual((row['principal'], row['future']), (1200, [d(2024, 3, 1)]))
        with self.assertRaises(ValueError):
            c.savings40(2, [(a, 3)], [(a, [0, 0])], b)
        with self.assertRaises(ValueError):
            c.plan_changes(2, [(a, 3), (b, 1)])

    def test_v03_calendar(self):
        jan, feb = d(2026, 1, 1), d(2026, 2, 1)
        requests = [(d(2025, 12, 31), 2), (jan, 3)]
        row = c.savings40(1, requests, [(jan, [0]), (feb, [0])], feb)
        self.assertEqual(row['posted'], {jan: 2, feb: 3})
        self.assertEqual(row['principal'], 200)
        with self.assertRaises(ValueError):
            c.savings40(1, requests, [(jan, [0, 0])], feb)

    def test_v03_payments(self):
        a = d(2024, 1, 1)
        self.assertEqual(len(c.savings40(3, [], [(a, [0]*12)], a)['future']), 11)
        for plan, batches in [(1, [(a, [1])]), (2, [(a, [1001])]), (2, [(a, [0]*13)]),
                              (3, [(a, [0]), (a, [0])]), (2, [(a, [-1])])]:
            with self.assertRaises(ValueError):
                c.savings40(plan, [], batches, a)

    def test_v03_full_year(self):
        self.assertEqual([c.full_year40(y, 900, 100) for y in range(2566, 2569)],
                         [26, Decimal('41.90'), Decimal('35.80')])
        for m, amount in [('2021-07', 300), ('2021-08', 180), ('2022-01', 180),
                          ('2022-02', 180), ('2022-07', 180), ('2022-08', 300)]:
            self.assertEqual(c.contribution40(d.fromisoformat(m+'-01'), 3), amount)
        with self.assertRaises(ValueError):
            c.full_year40(2569, 900, 100)

    def test_v03_bonus(self):
        for plan, months, expected in [(2, 180, 9000), (3, 179, 26850), (3, 180, 37000)]:
            self.assertEqual(c.grant40((50 if plan == 2 else 150)*months, 0, age60=True,
                             continuing=False, plan=plan, verified_months=months), expected)
        with self.assertRaises(ValueError):
            c.grant40(27000, 0, age60=True, continuing=True, plan=3, verified_months=180)

    def test_v04_priority(self):
        for death in [d(2025, 12, 31), d(2026, 1, 1)]:
            kw = dict(family=['A', 'B'], fallback=[[]]*4, verified=True)
            self.assertEqual(c.shares40(death, 900, fund='grant', named=None, **kw),
                             dict(A=450, B=450))
            expected = dict(A=300, B=300, C=300) if death.year == 2025 else dict(C=900)
            self.assertEqual(c.shares40(death, 900, fund='grant', named='C', **kw), expected)
            self.assertEqual(c.shares40(death, 100, fund='advance', named='D', **kw), dict(D=100))

    def test_v04_fallback(self):
        kw = dict(fund='grant', named=None, verified=True, family=[],
                  fallback=[[], ['X', 'Y', 'Z'], ['K'], []])
        row = c.shares40(d(2026, 1, 1), 100, **kw)
        self.assertEqual(row, dict.fromkeys('XYZ', Fraction(100, 3)))
        for bad in [dict(verified=False), dict(family=['A'], named='A'), dict(fallback=[[]]*4)]:
            with self.assertRaises(ValueError):
                c.shares40(d(2026, 1, 1), 100, **dict(kw, **bad))
