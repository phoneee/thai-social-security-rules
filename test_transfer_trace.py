"""ตัวอย่างยอดหักจาก AR66 หน้า 3–4 ข้อมูลคำสั่งและผลโอนทั้งหมดเป็นข้อมูลจำลอง"""
from fractions import Fraction
import unittest

import coverage_rules as c
from payment_trace import collection_review, pending_offset, trace_outstanding
from test_evidence_review import samples, compare
from test_five_checks import special
from test_source_checks import ruling


def linked(section=33):
    rows = samples(section)
    order = rows[2][0]
    order['insured_ref'] = 'insured'
    order['outstanding_snapshot'] = dict(
        report_code='SPDLR01024', order_ref=order['order_ref'], payee_ref=order['payee_ref'],
        insured_ref='insured', principal=600, total_return='1.25', total='601.25',
        history_verified=True, disposition='full_payment')
    return rows


def offset(amounts, debt=1000, **changes):
    facts = dict(claim='2022-06-13', same_person=True, marked_w=True, demand_ar=True,
                 revised_order=True, cross_office=False)
    return pending_offset([(str(i), amount) for i, amount in enumerate(amounts)], debt, **(facts | changes))


class Trace(unittest.TestCase):
    def test_b03_chain(self):
        for section in (33, 39):
            rows = linked(section)
            self.assertEqual(compare(rows, section)['status'], 'one_candidate')
            order, bank, reports = rows[2][0], rows[3], rows[4]
            snap = order['outstanding_snapshot']
            self.assertEqual(trace_outstanding(snap, order, [], bank), 'await_report')
            self.assertEqual(trace_outstanding(snap, order, reports, []), 'await_bank')
            self.assertEqual(trace_outstanding(snap, order, reports, bank+bank), 'review_history')
            for key, val in [('insured_ref', 'wrong'), ('payee_ref', 'wrong'), ('history_verified', None),
                             ('section', 40), ('total', '601.26'), ('disposition', 'O'), ('disposition', 'offset')]:
                order['outstanding_snapshot'] = snap | {key: val}
                self.assertEqual(compare(rows, section)['status'], 'incomplete_payment')
            order['outstanding_snapshot'] = snap | dict(principal='599.99', total_return='1.26')
            self.assertIsNone(compare(rows, section)['common'])

    def test_b03_no_bank_or_other_uat(self):
        for code in ('BN649510', 'B649548M', 'BNR0001', 'BNR00001'):
            rows = linked()
            rows[3][0]['report_code'] = code
            self.assertIsNone(compare(rows)['paid'])
        rows = linked()
        rows[0][0]['benefit'] = 'dental'
        with self.assertRaises(ValueError):
            compare(rows)

    def test_s06_balances(self):
        self.assertEqual(offset([500, 300, 200])['status'], 'balanced')
        self.assertEqual(offset([500, 300, 200], 1200)['debt'], 200)
        self.assertEqual(offset([500, 400, 300]),
                         dict(status='notify_balance', offset=1000, debt=0, outstanding=200))
        self.assertEqual(offset(['0.02'], '0.01')['outstanding'], c.satang_amount('0.01'))
        with self.assertRaises(ValueError):
            pending_offset([('X', 1), (' X', 1)], 2, claim='2023-01-01', same_person=True,
                           marked_w=True, demand_ar=True, cross_office=False)

    def test_s06_consent(self):
        old = dict(claim='2022-06-12', consent_request_ar=True)
        self.assertEqual(offset([1000], **old)['status'], 'await_consent')
        self.assertEqual(offset([1000], **old, consent=True)['status'], 'balanced')
        self.assertEqual(offset([1000], revised_order=False)['status'], 'await_document')
        self.assertEqual(offset([1000], cross_office=True)['status'], 'coordinate_offices')
        self.assertEqual(offset([1000], cross_office=True, coordinated=True)['status'], 'balanced')
        for key in ('same_person', 'marked_w', 'demand_ar'):
            self.assertEqual(offset([1000], **{key: False})['status'], 'review_recovery')

    def test_s06_notice(self):
        def check(notice, received=None, fund=True, day='2026-03-01'):
            return collection_review(transferred_to_fund=fund, legally_notified=notice,
                                     received=received, checked_on=day)
        self.assertEqual(check(None), 'investigate_notice')
        self.assertEqual(check(False), 'review_repayment')
        self.assertEqual(check(False, fund=False), 'serve_notice')
        self.assertEqual(check(True), 'missing_start')
        self.assertEqual(check(True, '2024-02-29', day='2026-02-28'), 'review_early_transfer')
        self.assertEqual(check(True, '2024-02-29'), 'verify_period')
        self.assertEqual(collection_review(transferred_to_fund=True, legally_notified=True,
                                           received='2024-02-29', checked_on='2026-03-04',
                                           period_verified=True), 'refusal_appealable')
        self.assertEqual(check(True, '2024-02-29', False), 'review_fund')

    def test_b06_negotiations(self):
        data = c.agreement_evidence('IN')
        self.assertIsNone(data['agreement_verified'])
        self.assertIn('IN69', {row['source_id'] for row in data['evidence']})
        with self.assertRaises(ValueError):
            special(180, agreement_ref=' in69 ', agreement_verified=True)

    def test_v03_zero_transfer_is_not_zero_award(self):
        case = ruling(2, 0)
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([case | dict(basis='net_transfer')])
        # ก่อนครบ 180 ทุกแนวได้ศูนย์ จึงยังตัดสมมติฐานใดไม่ได้
        self.assertEqual(c.match_bonus40_rulings([case | dict(posted=case['posted'][1:])]),
                         {'all', 'plans23', 'plan3'})

    def test_v03_mixed_grant(self):
        case = ruling(2, 0)
        facts = dict(at=case['at'], final_plan=3, age60=True, continuing=False, complete=True)
        # 75 งวดทางเลือก 2 และ 105 งวดทางเลือก 3 ดอกผลจำลอง
        result = c.review_plan3_grant(19500, '10.50', case['posted'], **facts)
        self.assertIsNone(result['total'])
        self.assertIsNone(result['bonus'])
        self.assertEqual(result['before_bonus'], c.money('19510.50'))
        self.assertEqual(result['scenarios']['plans23'], c.money('29510.50'))
        self.assertEqual(result['scenarios']['plan3'], result['before_bonus'])
        short = c.review_plan3_grant(19450, 10, case['posted'][1:], **facts)
        self.assertEqual(short['total'], 19460)
        with self.assertRaises(ValueError):
            c.review_plan3_grant(19500, 10, case['posted'], **(facts | dict(complete=False)))

    def test_v04_last_order_is_not_last_recipient(self):
        shares = dict.fromkeys('ABC', Fraction(100, 3))
        first = dict(A='33.34', B='33.33', C='33.33')
        last = dict(A='33.33', B='33.33', C='33.34')
        self.assertEqual(c.check_split_order(shares, last, ordered=None, verified=False), 'await_order')
        self.assertEqual(c.check_split_order(shares, last, ordered=first, verified=True), 'payee_mismatch')
