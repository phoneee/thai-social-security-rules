"""Synthetic controls. The audits contain findings, not individual payment ledgers."""
import csv
import unittest
from decimal import Decimal as D, ROUND_HALF_EVEN
from itertools import product

from payment_trace import CASES, COUNTS, ROOT, ledger, paid_methods, payment_gate, simulate
from rules import SOURCES


class PaymentTrace(unittest.TestCase):
    def test_reference_and_all_single_faults(self):
        self.assertEqual([c['id'] for c in CASES], [f'A{i}' for i in range(1, 8)])
        for case in CASES:
            self.assertEqual(len(case['paths']), 3)
            for evidence in case['audit']:
                self.assertIn(evidence.split(':')[0], SOURCES)
        for n, falling in product(COUNTS, (False, True)):
            for case, change in zip(CASES, [-1, 1, 0, -1, 0, 1, 0]):
                with self.subTest(n=n, falling=falling, case=case['id']):
                    row = simulate(case, n, falling)
                    self.assertEqual(row['after']['count'], n+change)
                    self.assertEqual(row['before']['count'], n)
                    self.assertEqual(len(row['entered']), abs(change))
                    self.assertEqual(len(row['left']), abs(change))
                    self.assertEqual(row['after']['raw'] is None, n+change < 180)

    def test_false_thresholds_both_ways(self):
        for i in (0, 3):
            self.assertIsNone(simulate(CASES[i], 180, False)['after']['rate'])
            self.assertEqual(D(simulate(CASES[i], 192, False)['after']['rate']), D(20))
        for i in (1, 5):
            self.assertEqual(D(simulate(CASES[i], 179, False)['after']['rate']), D(20))
            self.assertEqual(D(simulate(CASES[i], 191, False)['after']['rate']), D('21.5'))

    def test_totals_can_hide_wrong_months(self):
        row = simulate(CASES[5], 180, False)
        self.assertEqual(row['before']['raw'], row['after']['raw'])
        self.assertEqual(row['entered'], ['2026-01'])
        # A5 และ A7 หักล้างยอดกัน รายการต้นทางยังผิดทั้งสองเดือน
        ref = ledger(180, False)
        altered = ref | {'2025-07': D(12000), '2025-06': D(6000)}
        self.assertEqual(sum(ref.values()), sum(altered.values()))
        self.assertNotEqual(ref, altered)
        self.assertEqual(payment_gate(reconciled=ref == altered, current=True,
                                      approved=True, status='draft'), 'hold')

    def test_amounts_and_reverse_wage_trend(self):
        for i, expected in [(1, 2326), (2, 2382), (4, 2386), (6, 2346)]:
            out = simulate(CASES[i], 180, False)
            self.assertEqual(D(out['after']['raw']), D(expected))
            self.assertEqual(D(out['before']['raw']), D(2366))
        for falling, expected in [(False, -30), (True, 30)]:
            out = simulate(CASES[0], 181, falling)
            self.assertEqual(D(out['after']['raw']) - D(out['before']['raw']), D(expected))

    def test_payment_recovery_never_replays_the_order(self):
        for approved, current, reconciled in product((False, True), repeat=3):
            def gate(status):
                return payment_gate(approved=approved, current=current,
                                    reconciled=reconciled, status=status)
            self.assertEqual(gate('sent'), 'reconcile_bank')
            self.assertEqual(gate('unknown'), 'reconcile_bank')
            self.assertEqual(gate('returned'), 'review_return')
            ok = approved and current and reconciled
            self.assertEqual(gate('settled'), 'closed' if ok else 'review_difference')
            self.assertEqual(gate('draft') == 'review_order', ok)
        with self.assertRaises(ValueError):
            payment_gate(reconciled=True, current=True, approved='false', status='draft')

    def test_no_verified_current_isolated_transfer_in_published_comparisons(self):
        with (ROOT/'data/return-comparisons.csv').open(encoding='utf8') as f:
            self.assertIsNone(paid_methods(csv.DictReader(f)))

    def test_verified_interval_gate_and_common_methods_on_synthetic_data(self):
        sample = dict(kind='paid', section=33, settlement='settled', verified_interval=True,
                      start='2024-01-01', entitlement='2024-02-29', accrued=0)
        rows = [sample | dict(principal=base, observed_return=value) for base, value in
                [('5550', '31.57'), ('5018.75', '28.54'), ('5642.50', '32.09')]]
        self.assertEqual(paid_methods(rows), {('days_fixed', ROUND_HALF_EVEN)})
        for change in [dict(kind='adjudicated'), dict(section=40), dict(verified_interval=False),
                       dict(settlement='returned'), dict(settlement='sent'), dict(entitlement=None),
                       dict(illustration_rate_id='RET2025')]:
            self.assertIsNone(paid_methods([r | change for r in rows]))
        self.assertEqual(paid_methods(rows + [rows[0] | dict(observed_return='0.01')]), set())
