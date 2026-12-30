"""ขอบเขตการทดสอบใน docs/five-checks.md ใช้ข้อมูลจำลอง ยกเว้นตัวอย่าง ADV40A"""
from datetime import date
from decimal import Decimal
from fractions import Fraction
import unittest

import coverage_rules as c


def special(n, **overrides):
    facts = dict(agreement_ref='SIM-VERIFIED', agreement_verified=True, prior_award=False, foreign=True, ended=True,
                 nonresident_intent=True, filed_proof=True)
    rows = [(c.shift(date(2010, 1, 1), i).isoformat()[:7], 33,
             dict(employee=100, employer=90)) for i in range(n)]
    return c.foreign_grant(date(2026, 1, 1), rows, **dict(facts, **overrides))


def history(n):
    return [(c.shift(date(2011, 5, 1), i), 2 if i < 82 else 3) for i in range(n)]


class Five(unittest.TestCase):
    def test_b03_nine_signatures(self):
        out = c.return_signatures()
        self.assertEqual(len(out), 9)
        self.assertEqual(len(set(out.values())), 9)
        for key, vector in out.items():
            self.assertEqual(c.match_probes(vector), {key})

    def test_b03_half_satang(self):
        for basis, expected in [('months', '1.26 38.48 1.29'),
                                ('days_fixed', '1.25 6.32 1.27'),
                                ('days_in_year', '1.24 6.31 1.26')]:
            self.assertEqual(c.match_probes(expected.split()), {(basis, 'ROUND_HALF_EVEN')})
        self.assertEqual(c.match_probes(['1.24', '6.30', '1.26']), {('days_in_year', 'ROUND_DOWN')})

    def test_b03_insufficient_or_unknown(self):
        self.assertEqual(c.match_probes([0, 0, 0]), set())
        for row in [[], [0, 0], ['1.265', 0, 0], [1, None, 1]]:
            with self.assertRaises(ValueError):
                c.match_probes(row)

    def test_b06_threshold(self):
        self.assertEqual(special(11)['total_raw'], 1100)
        for n in (12, 179, 180, 181):
            self.assertEqual(special(n, confirmed_return='1.25')['total_raw'],
                             190*n + Decimal('1.25'))
        self.assertIsNone(special(180)['total_raw'])

    def test_b06_evidence(self):
        for invalid in [dict(agreement_verified=False), dict(prior_award=True), dict(agreement_ref=None), dict(agreement_ref=' '),
                        dict(nonresident_intent=False), dict(ended=False), dict(foreign=False),
                        dict(filed_proof=False)]:
            with self.assertRaises(ValueError):
                special(180, **invalid)
        with self.assertRaises(ValueError):
            special(11, confirmed_return=1)

    def test_b06_duplicate_or_ineligible_month(self):
        facts = dict(agreement_ref='SIM', agreement_verified=True, foreign=True, prior_award=False, ended=True,
                     nonresident_intent=True, filed_proof=True)
        row = ('2024-01', 33, dict(employee=10))
        for bad in [row, ('2024-02', 40, row[2]), ('2026-01', 39, row[2])]:
            with self.assertRaises(ValueError):
                c.foreign_grant(date(2025, 12, 31), [row, bad], **facts)

    def test_v03_count_boundary(self):
        def bounds(n):
            return c.bonus40_bounds(history(n), at=date(2026, 12, 30), complete=True, final_plan=3)
        self.assertEqual(bounds(179)['bonus'], 0)
        self.assertIsNone(bounds(180)['bonus'])
        self.assertEqual(bounds(188)['plan3_only'], 106)
        self.assertEqual(bounds(188)['all_months'], 188)
        self.assertIsNone(bounds(188)['bonus'])

    def test_v03_count_quality(self):
        rows = history(180)
        for bad in [rows + [rows[0]], rows + [(date(2011, 4, 1), 1)],
                    [(date(2017, 1, 1), 3)], [(date(2027, 1, 1), 2)]]:
            with self.assertRaises(ValueError):
                c.bonus40_bounds(bad, at=c.AS_OF, final_plan=3, complete=True)
        with self.assertRaises(ValueError):
            c.bonus40_bounds(rows, at=c.AS_OF, final_plan=3, complete=False)

    def test_v03_switch_full_advance(self):
        # จ่ายแผน 3 ถึง มี.ค. ยื่นลดเป็นแผน 2 เดือน ม.ค. คืนยอดเดิมทั้งสองงวด ไม่ใช่เฉพาะส่วนต่าง
        row = c.advance40(date(2026, 1, 3), [(300, 150)]*3, reason='switch',
                          event=date(2026, 1, 31), verified=True)
        self.assertEqual(row['insured']['posted'], 300)
        self.assertEqual(row['insured']['undue_switch'], 600)
        self.assertEqual(row['months'][date(2026, 2, 1)]['state'], 150)
        self.assertEqual(row['insured']['advance_death'], 0)

    def test_v03_switch_year(self):
        row = c.advance40(date(2025, 11, 5), [(70, 30)]*4, reason='switch',
                          event=date(2025, 12, 1), verified=True)
        self.assertEqual(row['insured']['undue_switch'], 140)
        self.assertEqual(row['insured']['posted'], 140)

    def test_v03_refund_evidence(self):
        for entries, check in [([(100, 50)], False), ([(100, 50)]*13, True), ([(0, 50)], True)]:
            with self.assertRaises(ValueError):
                c.advance40(date(2025, 12, 1), entries, reason='switch',
                            event=date(2025, 12, 2), verified=check)

    def test_v04_official_example(self):
        # ADV40A หน้า PDF 13 จ่ายก่อนกฎใหม่ แต่เสียชีวิตในช่วงกฎใหม่
        row = c.advance40(date(2018, 1, 5), [(100, 50)]*6, reason='death',
                          event=date(2018, 4, 1), verified=True)
        self.assertEqual(row['insured']['advance_death'], 200)
        self.assertEqual(row['months'][date(2018, 4, 1)]['route'], 'posted')
        self.assertEqual(row['months'][date(2018, 5, 1)]['route'], 'advance_death')

    def test_v04_after_death(self):
        row = c.advance40(date(2018, 4, 2), [(100, 50)], reason='death',
                          event=date(2018, 4, 1), verified=True)
        self.assertEqual(row['insured']['undue_after_death'], 100)
        self.assertEqual(row['insured']['posted'], 0)
        self.assertEqual(row['insured']['advance_death'], 0)

    def test_v04_exact_and_remainder(self):
        shares = dict.fromkeys('ABC', Fraction(100, 3))
        self.assertEqual(c.share_check(shares), dict(total_satang=10000, floor_each=3333,
                                                     remainder_satang=1, exact_each=None))
        for winner in shares:
            paid = dict.fromkeys(shares, '33.33')
            paid[winner] = '33.34'
            self.assertEqual(c.check_paid_shares(shares, paid), 'remainder_review')
        self.assertEqual(c.check_paid_shares(dict.fromkeys('AB', Fraction(50)),
                                             dict(A=50, B=50)), 'exact')

    def test_v04_bad_splits(self):
        shares = dict.fromkeys('ABC', Fraction(100, 3))
        for value in ('33.33', '33.34'):
            self.assertEqual(c.check_paid_shares(shares, dict.fromkeys('ABC', value)), 'total_mismatch')
        self.assertEqual(c.check_paid_shares(shares, dict(A=34, B=33, C=33)), 'split_mismatch')
        with self.assertRaises(ValueError):
            c.check_paid_shares(shares, dict(A=50, B=50))
        with self.assertRaises(ValueError):
            c.share_check({'A': Fraction(1, 200)})

    def test_b03_mfa67_table(self):
        for mode in ('ROUND_HALF_UP', 'ROUND_HALF_EVEN'):
            row = c.replay_mfa67('1', mode)
            self.assertEqual(row['annual'], [324, 877, 1176, 1367, 2137, 2474, 2519])
            self.assertEqual(row['total'], 86474)
            self.assertTrue(row['illustration_only'])
        self.assertNotEqual(c.replay_mfa67('1', 'ROUND_DOWN')['total'], 86474)
        self.assertEqual(c.replay_mfa67('0.01', 'ROUND_HALF_UP')['total'], Decimal('86473.31'))
        self.assertEqual(c.replay_mfa67(None, 'ROUND_HALF_UP')['total'],
                         Decimal('86473.3122900780408'))
