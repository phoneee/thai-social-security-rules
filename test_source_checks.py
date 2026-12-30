"""ข้อมูลสังเคราะห์ ยกเว้นตัวเลขผลรวมในตัวอย่างคู่มือ ACC59 หน้า 189–191"""
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import unittest

import coverage_rules as c
from test_evidence_review import samples, compare
from archive.pdf_to_markdown import normalize, needs_ocr


def historical(**changes):
    values = dict(paid_on=date(2015, 8, 17), section=40, scheme='legacy_2_3',
                  ordered='3953.70', voucher='3953.70', decimal_only=True,
                  approved=True, channel='cash',
                  components=dict(principal2=140, principal3=3800, return2='0.10', return3='13.59'))
    return c.legacy40_order_check(**(values | changes))


def ruling(first, bonus):
    return dict(posted=[(c.shift(date(2012, 1, 1), i), first if i == 0 else 2 if i < 75 else 3)
                        for i in range(180)], decision_ref=f'SIM-{first}', complete=True, final_plan=3,
                scope='article20_bonus', bonus=bonus, verified=True, prior_right=False, at=c.AS_OF)


class SourceChecks(unittest.TestCase):
    def test_v04_acc59(self):
        row = historical()
        self.assertEqual((row['items'], row['payable']), (Decimal('3953.69'), Decimal('3953.70')))
        self.assertEqual(row['adjustment'], dict(amount=Decimal('0.01'), debit='511060024',
                                                credit='111000040', batch='17_25_aug'))

    def test_v04_reverse_and_daily(self):
        for day, batch in [(25, '17_25_aug'), (26, 'daily')]:
            row = historical(paid_on=date(2015, 8, day), channel='bank2', ordered='3953.68', voucher='3953.68')
            self.assertEqual(row['adjustment'], dict(amount=Decimal('0.01'), debit='112102064',
                                                    credit='511060024', batch=batch))
        self.assertIsNone(historical(ordered='3953.69', voucher='3953.69')['adjustment'])

    def test_v04_wrong_context(self):
        for change in [dict(section=33), dict(section=39), dict(approved=False),
                       dict(paid_on=date(2015, 9, 26)), dict(paid_on=date(2015, 8, 16)),
                       dict(scheme='current'), dict(voucher='3953.695'), dict(components={})]:
            with self.assertRaises(ValueError):
                historical(**change)
        for change in [dict(decimal_only=False), dict(voucher='3953.69')]:
            self.assertIsNone(historical(**change)['payable'])

    def test_v04_wrong_recipient_same_total(self):
        shares = dict.fromkeys('ABC', Fraction(100, 3))
        actual = dict(A='33.34', B='33.33', C='33.33')
        def check(order, verified=True):
            return c.check_split_order(shares, actual, ordered=order, verified=verified)
        self.assertEqual(check(actual), 'matches_order')
        self.assertEqual(check(actual, False), 'await_order')
        self.assertEqual(check(None), 'await_order')
        self.assertEqual(check(dict(A=34, B=33, C=33)), 'review_order')
        self.assertEqual(check(dict(actual, A='33.33', B='33.34')), 'payee_mismatch')

    def test_v03_straddling(self):
        for a, b, expected in [(0, 0, {'plan3'}), (10000, 0, {'plans23'}),
                               (10000, 10000, {'all'}), (0, 10000, set())]:
            self.assertEqual(c.match_bonus40_rulings([ruling(2, a), ruling(1, b)]), expected)

    def test_v03_no_decision(self):
        self.assertIsNone(c.match_bonus40_rulings([]))
        self.assertEqual(c.match_bonus40_rulings([ruling(2, 10000)]), {'plans23', 'all'})
        for change in [dict(verified=False), dict(scope='total'), dict(prior_right=True),
                       dict(complete=False), dict(bonus=9999), dict(decision_ref=' ')]:
            with self.assertRaises(ValueError):
                c.match_bonus40_rulings([ruling(1, 0) | change])
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([ruling(1, 0), ruling(1, 10000)])

    def test_b03_outstanding_reports(self):
        for code in ('B649548B', 'SPDLR01024', 'SPDR01025'):
            for group in (1, 3, 4):
                rows = samples()
                rows[group][0]['report_code'] = code
                result = compare(rows)
                self.assertEqual(result['status'], 'incomplete_payment')
                self.assertIsNone(result['paid'])

    def test_b03_proof_stage(self):
        for change in [dict(stage='poc'), dict(benefit='pension'), dict(expected_return='1.26'),
                       dict(expected_return=None), dict(stage=None)]:
            rows = samples()
            rows[0][0].update(change)
            with self.assertRaises(ValueError):
                compare(rows)

    def test_b06_ph(self):
        rows = c.agreement_evidence('PH')
        self.assertIsNone(rows['agreement_verified'])
        self.assertTrue({'PHSSS', 'DCI26', 'ILOAFML'} <= {r['source_id'] for r in rows['evidence']})

    def test_reading_copy(self):
        self.assertEqual(normalize('หน\uf70bา ๑๘ เล\uf70aม\nกําหนด'), 'หน้า ๑๘ เล่ม\nกำหนด')
        self.assertTrue(needs_ocr('ACC59', 'x' * 200))
        self.assertTrue(needs_ocr('MA68', '   '))
        doc = (Path(__file__).parent/'archive/markdown/M40D61.md').read_text()
        self.assertIn('หนึ่งร้อยแปดสิบเดือน', doc)
        self.assertIn('M40D61.pdf#page=8', doc)
