"""ข้อมูลจำลอง ไม่ใช่รายการโอนหรือผลตรวจรับของ สปส."""
import unittest
from datetime import date

import coverage_rules as c
from payment_trace import claim_rule, registered_claim, review_returns
from test_evidence_review import samples
from test_five_checks import special


def evidence(section=33):
    rows = samples(section)
    vouchers = []
    for i, (order, transfer) in enumerate(zip(rows[2], rows[3])):
        order['voucher_ref'] = f'v{i}'
        transfer.update(transaction_ref=f't{i}', parent_ref='batch')
        vouchers.append(dict(order, amount=order['ordered'], status='issued', history_verified=True,
                             paid_on='2024-08-01', posted_on='2024-08-01'))
    return rows, vouchers


def review(rows, vouchers=None, section=33):
    return review_returns(*rows, section=section, release='synthetic', vouchers=vouchers)


class ClaimRule(unittest.TestCase):
    def test_s06_change(self):
        for section in (33, 39):
            for day, rule in [('2022-06-12', None), ('2022-06-13', 'RC65'), ('2022-10-02', 'RC65'),
                              ('2022-10-03', 'RC65B'), ('2025-12-18', 'RC65B'), ('2025-12-19', 'RC68'),
                              ('2026-04-30', 'RC68'), ('2026-05-01', 'RC69')]:
                self.assertEqual(claim_rule(section, date.fromisoformat(day)), rule)
            self.assertEqual(registered_claim(section=section, postmark='2026-04-30',
                                              received_on='2026-05-04', rule='RC68',
                                              entitled_on='2024-04-30')['window']['status'], 'within_window')

    def test_s06_form40(self):
        for day, rule in [('2023-03-14', None), ('2023-03-15', 'REQ40J'),
                          ('2026-05-07', 'REQ40J'), ('2026-05-08', 'REQ40B')]:
            self.assertEqual(claim_rule(40, date.fromisoformat(day)), rule)
        for day, status in [('2026-02-28', 'within_window'), ('2026-03-01', 'review_late')]:
            result = registered_claim(section=40, postmark=day, received_on='2026-03-03',
                                      entitled_on='2024-02-29')
            self.assertEqual(result['window'], dict(nominal_due='2026-02-28', status=status))

    def test_b03_join(self):
        for section in (33, 39):
            rows, vouchers = evidence(section)
            self.assertEqual(review(rows, vouchers[::-1], section)['status'], 'one_candidate')
            self.assertEqual(review(rows, section=section)['status'], 'incomplete_payment')
            rows[0] = []
            self.assertEqual(review(rows, vouchers, section)['status'], 'missing_evidence')

    def test_b03_voucher(self):
        for bad in [dict(amount='601.24'), dict(status='C'), dict(section=39), dict(history_verified=False),
                    dict(payee_ref='other'), dict(account_ref='other'), dict(payment_ref='old'),
                    dict(order_ref='old'), dict(voucher_ref='v2'), dict(posted_on='2024-07-31')]:
            rows, vouchers = evidence()
            vouchers[0].update(bad)
            self.assertEqual(review(rows, vouchers)['status'], 'incomplete_payment', bad)
        rows, vouchers = evidence()
        for items in [[], vouchers[:-1], vouchers + [vouchers[0]]]:
            self.assertIsNone(review(rows, items)['paid'])
        vouchers[0]['posted_on'] = '2024-08-02'
        self.assertIsNone(review(rows, vouchers)['paid'])
        vouchers[0]['manual_verified'] = True
        self.assertEqual(review(rows, vouchers)['status'], 'one_candidate')

    def test_b03_cross_reference(self):
        self.assertFalse(review(samples())['voucher_matched'])
        rows, vouchers = evidence()
        self.assertTrue(review(rows, vouchers)['voucher_matched'])
        for idx, key in [(1, 'voucher_ref'), (3, 'voucher_ref'), (4, 'transaction_ref')]:
            rows, vouchers = evidence()
            rows[idx][0][key] = 'other'
            self.assertFalse(review(rows, vouchers)['voucher_matched'])
        rows = samples()
        rows[4][0]['voucher_ref'] = 'v0'
        self.assertIsNone(review(rows)['paid'])

    def test_b03_transaction(self):
        for bad in [dict(transaction_ref=''), dict(transaction_ref='t1'), dict(transaction_ref='batch'),
                    dict(settlement='returned'), dict(transfer='601.24')]:
            rows, vouchers = evidence()
            rows[3][0].update(bad)
            self.assertIsNone(review(rows, vouchers)['common'], bad)

    def test_v03_principal(self):
        result = c.savings40(2, [(date(2024, 1, 10), 3)],
                             [(date(2024, 1, 8), [0]), (date(2024, 2, 1), [0])], date(2024, 2, 29))
        self.assertEqual(result['principal'], 200)
        self.assertEqual(list(result['posted'].values()), [2, 3])

    def test_b06_belgium(self):
        record = c.agreement_evidence('BE')
        self.assertIsNone(record['agreement_verified'])
        self.assertEqual({r['source_id'] for r in record['evidence']}, {'BEL', 'BEWEB'})
        for ref in ('BEL', 'BEWEB', 'SSOAE'):
            with self.assertRaises(ValueError):
                special(180, agreement_ref=ref)

    def test_v04_two_satang(self):
        ordered = dict(A='33.34', B='33.33', C='33.34')
        for names in ('ABC', 'CBA', 'BAC'):
            shares = c.shares40(c.AS_OF, '100.01', fund='grant', named=None, family=list(names),
                                fallback=[[]] * 4, verified=True)
            paid = dict(A='33.34', B='33.34', C='33.33')
            self.assertEqual(c.check_split_order(shares, paid, ordered=None, verified=False), 'await_order')
            self.assertEqual(c.check_split_order(shares, paid, ordered=ordered, verified=True), 'payee_mismatch')

    def test_b03_parent(self):
        for index, mismatch in [(1, dict(transaction_ref='t1')), (4, dict(parent_ref='old'))]:
            rows, vouchers = evidence()
            rows[index][0].update(mismatch)
            self.assertEqual(review(rows, vouchers)['status'], 'incomplete_payment')
        rows, vouchers = evidence()
        rows[1][0].update(transaction_ref='t0', parent_ref='batch')
        self.assertTrue(review(rows, vouchers)['voucher_matched'])

    def test_v03_calendar(self):
        rows = [(c.shift(date(2012, 1, 1), i), 2 if i < 75 else 3) for i in range(180)]
        result = c.bonus40_bounds(rows, at=c.AS_OF, final_plan=3, complete=True)
        self.assertEqual(result['pre_decree'], 74)
        self.assertEqual(result['plan3_calendar_limit'], 106)
        self.assertEqual(result['plan3_only'], 105)
        self.assertIsNone(result['bonus'])

    def test_b06_canada(self):
        result = c.agreement_evidence('CA')
        self.assertIsNone(result['agreement_verified'])
        self.assertEqual({r['source_id'] for r in result['evidence']}, {'CA23', 'CAWEB'})
        for ref in ('CA23', 'CAWEB'):
            with self.assertRaises(ValueError):
                special(180, agreement_ref=ref)

    def test_v04_duplicate_child(self):
        shares = c.shares40(c.AS_OF, '100.01', fund='grant', named=None, family=list('ABC'),
                            fallback=[[]] * 4, verified=True)
        order = dict(A='33.34', B='33.33', C='33.34')
        rows = [dict(payee_ref=k, amount=v, payment_ref='pay'+k, transaction_ref=k,
                     parent_ref='batch', settled=True, full_payment=True) for k, v in order.items()]
        self.assertEqual(c.review_split40(shares, order, rows, verified=True), 'matches_order')
        for child, expected in [('A', 'review_history'), ('batch', 'check_reference'), (None, 'check_reference')]:
            rows[2]['transaction_ref'] = child
            self.assertEqual(c.review_split40(shares, order, rows, verified=True), expected)

    def test_b03_no_voucher_child(self):
        for section in (33, 39):
            rows, _ = evidence(section)
            for order in rows[2]:
                del order['voucher_ref']
            result = review(rows, section=section)
            self.assertEqual(result['status'], 'one_candidate')
            self.assertFalse(result['voucher_matched'])
            rows[3][0]['transaction_ref'] = 't1'
            self.assertEqual(review(rows, section=section)['status'], 'incomplete_payment')
            for bank in rows[3]:
                del bank['transaction_ref']
            self.assertIsNone(review(rows, section=section)['common'])

    def test_v03_march(self):
        for count in (179, 180):
            rows = [(c.shift(date(2012, 1, 1), i), 2 if i < 75 else 3)
                    for i in range(180) if count == 180 or i != 74]
            bounds = c.bonus40_bounds(rows, at=c.AS_OF, final_plan=3, complete=True)
            self.assertEqual(bounds['pre_decree'], 74)
            self.assertEqual(bounds['transition_month'], count == 180)
            self.assertEqual(bounds['post_transition'], 105)
            self.assertEqual(bounds['bonus'], None if count == 180 else 0)

    def test_b06_usa(self):
        record = c.agreement_evidence('US')
        self.assertIsNone(record['agreement_verified'])
        self.assertEqual({r['source_id'] for r in record['evidence']}, {'US16', 'USSSA'})
        for ref in ('US16', 'USSSA'):
            with self.assertRaises(ValueError):
                special(180, agreement_ref=ref)

    def test_v04_parent_only(self):
        shares = c.shares40(c.AS_OF, '100.01', fund='grant', named=None, family=list('ABC'),
                            fallback=[[]] * 4, verified=True)
        order = dict(A='33.34', B='33.33', C='33.34')
        rows = [dict(payee_ref=k, amount=v, payment_ref=k, parent_ref='batch',
                     settled=True, full_payment=True) for k, v in order.items()]
        self.assertEqual(c.review_split40(shares, order, rows, verified=True), 'check_reference')

    def test_v03_march_receipt(self):
        def check(day, plan, initial=2, new=False):
            return c.review_march40(paid_on=date(2018, 3, day), plan=plan, initial=initial,
                                    requests=[] if new or initial == 3 else [(date(2018, 3, 31), 3)],
                                    new_member=new, verified=True)
        self.assertEqual(check(27, 2), 'review_article26')
        self.assertEqual(check(27, 3), 'review_old_plan')
        self.assertEqual(check(28, 3, 3, True), 'matched')
        self.assertEqual(check(31, 3, 3), 'review_plan')
        self.assertEqual(check(31, 3), 'review_plan')
        self.assertEqual(check(31, 2), 'matched')
        result = c.savings40(2, [(date(2018, 3, 31), 3)],
                             [(date(2018, 3, 31), [0]), (date(2018, 4, 1), [0])], date(2018, 4, 1))
        self.assertEqual(result['principal'], 200)

    def test_v03_receipt_ruling(self):
        from test_source_checks import ruling
        case = ruling(2, 10000)
        case['plan_register'] = dict(initial=2, requests=[(date(2018, 3, 31), 3)], complete=True)
        case['march_receipt'] = dict(paid_on=date(2018, 3, 31), new_member=False, verified=True)
        self.assertEqual(c.match_bonus40_rulings([case]), {'plans23', 'all'})
        case['march_receipt']['new_member'] = True
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([case])
        case['march_receipt']['new_member'] = False
        case['march_receipt']['paid_on'] = date(2018, 3, 27)
        with self.assertRaises(ValueError):
            c.match_bonus40_rulings([case])

    def test_b03_environment(self):
        for section in (33, 39):
            rows, vouchers = evidence(section)
            rows[3][0]['environment'] = 'uat'
            self.assertIsNone(review(rows, vouchers, section)['paid'])
            rows[0][0]['environment'] = 'production'
            with self.assertRaises(ValueError):
                review(rows, vouchers, section)

    def test_v04_payment_map(self):
        shares = c.shares40(c.AS_OF, '100.01', fund='grant', named=None, family=list('ABC'),
                            fallback=[[]] * 4, verified=True)
        order = dict(A='33.34', B='33.33', C='33.34')
        rows = [dict(payee_ref=k, amount=v, payment_ref=k, transaction_ref='id'+k,
                     settled=True, full_payment=True) for k, v in order.items()]
        refs = dict(A='C', B='B', C='A')
        self.assertEqual(c.review_split40(shares, order, rows, verified=True, payment_refs=refs),
                         'check_reference')
