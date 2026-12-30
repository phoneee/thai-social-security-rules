"""ตัวเลขและการจัดคนในแฟ้มนี้เป็นข้อมูลสังเคราะห์ทั้งหมด"""
from datetime import date
import unittest

import coverage_rules as c
import test_payment_trace as fixtures
from test_five_checks import special
from payment_trace import review_returns


def samples(section=33, vector=('1.25', '6.32', '1.27')):
    uat = [dict(r, section=section, kind='uat', result_ref='TEST', probe=name, accepted=True,
                stage='acceptance', benefit='lump_sum', expected_return=value,
                verified_interval=True, return_scope='interval', release='synthetic', observed_return=value)
           for name, r, value in zip('ABC', c.return_probes(), vector)]
    sheets, orders, bank, reports = fixtures.PaymentTrace().report_examples(section)
    amounts = [(600, 30, '1.25', '601.25'), (18250, 5, '6.32', '18256.32'), (36500, 10, '25.30', '36525.30')]
    for i, (principal, day, value, total) in enumerate(amounts):
        sheets[i].update(start='2024-07-01', entitlement=f'2024-07-{day:02d}', principal=principal,
                         observed_return=value, return_scope='interval')
        orders[i]['ordered'] = bank[i]['transfer'] = reports[i]['amount'] = total
    return [uat, sheets, orders, bank, reports]


def compare(rows, section=33):
    return review_returns(*rows, section=section, release='synthetic')


def mixed(first):
    rows = [(c.shift(date(2012, 1, 1), i), first if not i else 2 if i < 75 else 3)
            for i in range(180)]
    return c.bonus40_bounds(rows, at=c.AS_OF, final_plan=3, complete=True)


def audit(total, amounts, order='ABC'):
    shares = c.shares40(c.AS_OF, total, fund='grant', named=None, family=list('ABC'),
                        fallback=[[]] * 4, verified=True)
    return c.observed_remainder(shares, dict(zip('ABC', amounts.split())),
                                register=list('ABC'), entry=list(order))


class Review(unittest.TestCase):
    def test_b03_consistent(self):
        for section in (33, 39):
            result = compare(samples(section), section)
            self.assertEqual(result['common'], {('days_fixed', 'ROUND_HALF_EVEN')})
            self.assertEqual(result['status'], 'one_candidate')

    def test_b03_one_satang_conflict(self):
        result = compare(samples(vector=('1.25', '6.33', '1.27')))
        self.assertEqual(result['uat'], {('days_fixed', 'ROUND_HALF_UP')})
        self.assertEqual(result['paid'], {('days_fixed', 'ROUND_HALF_EVEN')})
        self.assertEqual(result['common'], set())
        self.assertEqual(result['status'], 'conflict')

    def test_b03_no_silent_skip(self):
        for i in (1, 2, 3, 4):
            rows = samples()
            rows[i].pop()
            self.assertEqual(compare(rows)['status'], 'incomplete_payment')
        rows = samples()
        rows[1][0]['observed_return'] = None
        self.assertIsNone(compare(rows)['paid'])

    def test_b03_one_side(self):
        rows = samples()
        for parts in [[[], *rows[1:]], [rows[0], [], [], [], []]]:
            self.assertEqual(compare(parts)['status'], 'missing_evidence')
            self.assertIsNone(compare(parts)['common'])

    def test_b03_wrong_scope(self):
        for change in [dict(kind='paid'), dict(release='next'), dict(section=39), dict(result_ref=' '),
                       dict(return_scope='total'), dict(accepted=False), dict(observed_return='1.265'),
                       dict(annual_source_id='RET2024'), dict(probe='B')]:
            rows = samples()
            rows[0][0].update(change)
            with self.assertRaises(ValueError):
                compare(rows)

    def test_b03_ambiguous(self):
        rows = samples()
        r = compare([group[:1] for group in rows])
        self.assertEqual(r['status'], 'ambiguous')
        self.assertEqual(len(r['common']), 2)

    def test_b03_different_rates(self):
        rows = samples()
        for row in rows[0]:
            row.update(start='2024-01-01', entitlement='2024-02-29')
        with self.assertRaises(ValueError):
            compare(rows)

    def test_v03_paired_histories(self):
        a, b = mixed(2), mixed(1)
        self.assertEqual(a['scenarios'], dict(plan3=0, plans23=10000, all=10000))
        self.assertEqual(b['scenarios'], dict(plan3=0, plans23=0, all=10000))
        self.assertEqual((a['old_age_months'], b['old_age_months']), (180, 179))
        for r in (a, b):
            self.assertEqual((r['all_months'], r['plan3_only']), (180, 105))
            self.assertIsNone(r['bonus'])

    def test_v03_no_bonus(self):
        r = c.bonus40_bounds([(date(2026, 1, 1), 3)], at=c.AS_OF, final_plan=3, complete=True)
        self.assertEqual(set(r['scenarios'].values()), {0})
        self.assertEqual(r['bonus'], 0)

    def test_b06_direction(self):
        rows = c.agreement_evidence('KR')['evidence']
        self.assertEqual({r['scope'] for r in rows},
                         {'application_channel', 'technical_mou', 'foreign_reciprocity'})
        self.assertEqual(c.agreement_evidence('JP')['evidence'][0]['scope'], 'preliminary')

    def test_b06_context_alone(self):
        for ref in [' kr69 ', 'JPSTAT', 'NL02', 'DOEMOU', 'MFA67']:
            with self.assertRaises(ValueError):
                special(180, agreement_ref=ref, agreement_verified=True)

    def test_b06_no_inference(self):
        for country in ('CH', 'JP', 'KH', 'KR', 'LA', 'MY', 'NL', 'PH', 'MM', 'VN'):
            result = c.agreement_evidence(country)
            self.assertIsNone(result['agreement_verified'])
            self.assertEqual(result['status'], 'review_scope_and_date')
        self.assertEqual(c.agreement_evidence('ZZ')['status'], 'no_record')
        for invalid in ['TH', '', 'jp', '123', None]:
            with self.assertRaises(ValueError):
                c.agreement_evidence(invalid)

    def test_v04_permutation(self):
        a = audit(100, '33.34 33.33 33.33')
        b = audit(100, '33.34 33.33 33.33', 'BAC')
        self.assertEqual(a['consistent'], {'register_first', 'entry_first'})
        self.assertEqual(a['consistent'] & b['consistent'], {'register_first'})
        self.assertEqual(b['status'], 'remainder_review')

    def test_v04_two_satang(self):
        r = audit(200, '66.67 66.66 66.67')
        self.assertEqual(r['recipients'], {'A', 'C'})
        self.assertEqual(r['consistent'], set())
        self.assertEqual(r['status'], 'remainder_review')

    def test_v04_validate_first(self):
        for amount, split, status in [(99, '33 33 33', 'exact'), (100, '34 33 33', 'split_mismatch'),
                                      (100, '33.33 33.33 33.33', 'total_mismatch')]:
            r = audit(amount, split)
            self.assertEqual(r['status'], status)
            self.assertIsNone(r['consistent'])
        with self.assertRaises(ValueError):
            audit(100, '33.34 33.33 33.33', 'ABA')
