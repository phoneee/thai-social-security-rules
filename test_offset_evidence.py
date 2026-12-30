"""ตัวอย่างสมมติ ไม่มีข้อมูลผู้รับเงินจริง"""
from datetime import date
from fractions import Fraction
import unittest

import coverage_rules as c
from archive.pdf_to_markdown import needs_ocr
from payment_trace import (registered_claim, review_notice3, trace_offset_transfer,
                           reconcile_order, pending_offset)
from test_evidence_review import samples, compare
from test_five_checks import special
from test_source_checks import ruling


def example(section=33):
    balance = pending_offset([('A', 500), ('B', 400), ('C', 300)], 1000,
                             same_person=True, claim='2023-01-05', demand_ar=True, marked_w=True,
                             cross_office=False, consent=True)
    ids = dict(order_ref='C', payment_ref='pay', payee_ref='person', account_ref='acct')
    order = dict(ids, section=section, benefit='lump_sum', approved=True, finance_approved=True,
                 hold_status='clear', offset_applied=True, ordered=195, voucher_ref='v')
    voucher = dict(ids, voucher_ref='v', amount=195, status='issued', history_verified=True,
                   paid_on='2025-04-02', posted_on='2025-04-02')
    bank = dict(ids, transaction_ref='child', parent_ref='bulk', settlement='settled', transfer=195)
    return balance, order, voucher, [bank]


def trace(args, fee=5, verified=True):
    return trace_offset_transfer(*args, fee=fee, fee_verified=verified)


class Evidence(unittest.TestCase):
    def test_s06_registered(self):
        def filing(postmark, rule='RC69', section=33):
            return registered_claim(section=section, postmark=postmark, rule=rule, received_on='2026-05-04')
        self.assertEqual(filing('2026-05-01', section=39)['filed_on'], '2026-05-01')
        self.assertEqual(filing('2026-04-30')['status'], 'review_previous_filing')
        self.assertEqual(filing(None)['status'], 'verify_postmark')
        self.assertEqual(filing('2026-05-05')['status'], 'review_dates')
        self.assertEqual(filing('2022-06-13', 'RC65')['status'], 'filed')
        self.assertEqual(filing('2025-06-13', 'RC65')['status'], 'review_rule')
        self.assertEqual(filing('2026-05-01', section=40)['status'], 'review_rule')

    def test_s06_silence(self):
        def reminder(day, answer='silent'):
            return review_notice3(received='2024-01-31', checked_on=day, response=answer)
        self.assertEqual(reminder('2024-03-01'), dict(nominal_due='2024-03-01', status='await_reply'))
        self.assertEqual(reminder('2024-03-02')['status'], 'review_silence')
        self.assertEqual(reminder('2024-03-02', 'object')['status'], 'review_objection')
        self.assertEqual(reminder('2024-03-02', 'consent')['status'], 'verify_consent')
        self.assertEqual(review_notice3(received=None, checked_on='2025-01-01',
                                        response='silent')['status'], 'verify_delivery')

    def test_b03_net(self):
        for section in (33, 39):
            args = example(section)
            self.assertEqual(trace(args), 'net_matched')
            self.assertEqual(trace(args, verified=False), 'verify_fee')
            self.assertEqual(trace(args, fee=0), 'check_amount')
            self.assertEqual(trace((*args[:3], [])), 'await_bank')
            rows = samples(section)
            rows[2][0]['offset_applied'] = True
            self.assertEqual(compare(rows, section)['status'], 'incomplete_payment')

    def test_b03_manual(self):
        args = example()
        voucher = args[2]
        voucher.update(posted_on='2025-04-03')
        self.assertEqual(trace(args), 'review_history')
        voucher['manual_verified'] = True
        self.assertEqual(trace(args), 'net_matched')
        voucher['status'] = 'cancelled'
        self.assertEqual(trace(args), 'review_history')

    def test_b03_refs(self):
        args = example()
        args[2]['voucher_ref'] = 'another'
        self.assertEqual(trace(args), 'check_reference')
        args = example()
        args[3][0].pop('transaction_ref')
        self.assertEqual(trace(args), 'check_reference')
        args = example()
        args[3][0]['report_level'] = 'summary'
        self.assertEqual(trace(args), 'check_reference')

    def test_b03_bank_replay(self):
        _, order, _, bank = example()
        self.assertEqual(reconcile_order(order, bank*2), 'matched')
        self.assertEqual(reconcile_order(order, bank+[dict(bank[0], transaction_ref='second')]),
                         'review_history')
        self.assertEqual(reconcile_order(order, bank+[dict(bank[0], settlement='returned')]),
                         'reconcile_bank')

    def test_v03_change_month(self):
        # เม.ย. 2561 คือเดือนแรกของทางเลือก 3 ในชุดจำลองเดิม
        reg = dict(initial=2, requests=[(date(2018, 3, 31), 3)], complete=True)
        case = ruling(2, 10000) | dict(plan_register=reg)
        self.assertEqual(c.match_bonus40_rulings([case]), {'plans23', 'all'})
        reg['requests'] = [(date(2018, 4, 1), 3)]
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([case])
        reg['complete'] = False
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([case])

    def test_v03_december(self):
        history = [(date(2025, 12, 1), 2), (date(2026, 1, 1), 3)]
        changes = [(date(2025, 12, 31), 3)]
        def check(rows):
            return c.verify_plan_postings(rows, initial=2, requests=changes, at=date(2026, 1, 31))
        self.assertEqual(check(history), 3)
        with self.assertRaises(ValueError):
            check(history+history)
        with self.assertRaises(ValueError):
            check([(date(2025, 12, 1), 3)])

    def test_v04_partial(self):
        shares = dict.fromkeys('ABC', Fraction(100, 3))
        order = dict(A='33.34', B='33.33', C='33.33')
        rows = [dict(payee_ref=p, amount=v, payment_ref='pay'+p, settled=True, full_payment=True)
                for p, v in order.items()]
        def check(transfers):
            return c.review_split40(shares, order, transfers, verified=True)
        self.assertEqual(check(reversed(rows)), 'matches_order')
        self.assertEqual(check(rows[:2]), 'await_payment')
        self.assertEqual(check(rows+rows[:1]), 'review_history')
        rows[2]['settled'] = False
        self.assertEqual(check(rows), 'await_payment')
        rows[2].update(settled=True, amount='33.34')
        rows[0]['amount'] = '33.33'
        self.assertEqual(check(rows), 'payee_mismatch')

    def test_b06_germany(self):
        evidence = c.agreement_evidence('DE')
        self.assertIsNone(evidence['agreement_verified'])
        self.assertIn('DE69', {r['source_id'] for r in evidence['evidence']})
        with self.assertRaises(ValueError):
            special(180, agreement_ref='DE69', agreement_verified=True)

    def test_damaged_text_layer(self):
        self.assertTrue(needs_ocr('RC69', '1>N&?0&2ํ@%?\x0f'*40))
