"""Synthetic controls. The audits contain findings, not individual payment ledgers."""
import csv
import unittest
from decimal import Decimal as D, ROUND_HALF_EVEN
from itertools import product

from payment_trace import CASES, COUNTS, ROOT, ledger, ledger_differences, paid_methods, payment_gate, simulate
from payment_trace import maintenance_followup, order_alerts
from payment_trace import check_sources, display_example, review_month, source_ledger
from payment_trace import reconcile_lump_report, linked_paid_methods, reconcile_order, refund_10188
from payment_trace import gsb_batch_2558, pension_offset_2557
from old_age import first_pension, lump_sum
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
                    self.assertEqual(row['changes'], {case['month']: {-1:'missing', 0:'changed', 1:'extra'}[change]})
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
        self.assertEqual(ledger_differences(ref, altered), {'2025-06':'changed', '2025-07':'changed'})
        self.assertEqual(ledger_differences(ref, ref), {})
        self.assertEqual(ledger_differences({'2025-01':None}, {'2025-01':None}), {'2025-01':'unknown'})
        self.assertEqual(ledger_differences({}, {'2025-01':0}), {'2025-01':'extra'})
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

    def samples(self, section=33):
        sample = dict(kind='paid', section=section, settlement='settled', verified_interval=True,
                      benefit='lump_sum', single_final_payment=True, release='synthetic',
                      fee=0, adjustment=0, start='2024-01-01', entitlement='2024-02-29', accrued=0)
        return [sample | dict(payment_ref=base, principal=base, observed_return=value, transfer=total)
                for base, value, total in [('5550', '31.57', '5581.57'), ('5018.75', '28.54', '5047.29'),
                                           ('5642.50', '32.09', '5674.59')]]

    def test_partial_decision_is_not_a_bank_payment(self):
        rows = list(refund_10188())
        self.assertEqual([r['month'] for r in rows], [f'2005-{i:02}' for i in range(1, 13)])
        self.assertEqual([sum(r[k] for r in rows) for k in ('requested', 'initial_order',
                                                          'additional_judgment')], [9000, 6000, 3000])
        for i, row in enumerate(rows):
            self.assertEqual(row['additional_judgment'], 750 if i < 4 else 0)
            self.assertEqual(row['initial_order'] + row['additional_judgment'], row['requested'])
            self.assertIsNone(row['bank_settled'])
        self.assertIsNone(paid_methods(rows))

    def linked_examples(self, section=33):
        sheets, orders, bank = [], [], []
        for i, sample in enumerate(self.samples(section)):
            s = sample.copy()
            key = dict(order_ref=f'ord-{i}', payee_ref=f'p-{i}')
            payment = dict(payment_ref=s.pop('payment_ref'))
            amount = s.pop('transfer')
            bank.append(key | payment | dict(settlement=s.pop('settlement'), transfer=amount))
            orders.append(key | payment | dict(approved=True, finance_approved=True, ordered=amount,
                                               benefit='lump_sum', section=section))
            sheets.append(s | key | dict(kind='calculation'))
        return sheets, orders, bank

    def report_examples(self, section=33):
        sheets, orders, bank = self.linked_examples(section)
        rows = []
        for i, (s, o, b) in enumerate(zip(sheets, orders, bank)):
            s['account_ref'] = o['account_ref'] = b['account_ref'] = f'a{i}'
            rows.append({k: o[k] for k in ('order_ref', 'payment_ref', 'payee_ref', 'account_ref')}
                        | dict(report_code='SPDLR02006', amount=o['ordered'],
                               report_level='transaction', hold_status='clear'))
        return sheets, orders, bank, rows

    def test_simulated_four_way_match(self):
        for section in (33, 39):
            s, o, b, rows = self.report_examples(section)
            self.assertEqual(linked_paid_methods(s, o, b, sso_reports=reversed(rows)),
                             {('days_fixed', ROUND_HALF_EVEN)})
            self.assertIsNone(linked_paid_methods(s, o, b, sso_reports=[]))
            self.assertIsNone(linked_paid_methods(s, o, [], sso_reports=rows))
            self.assertIsNone(linked_paid_methods(s, o, rows, sso_reports=rows))

    def test_failure_or_summary_cannot_confirm_success(self):
        s, o, b, rows = self.report_examples()
        for code in ('SPDLR02005', 'SPDLR02007', 'SPDLR02008', 'SPDR02009', ''):
            reports = [r | dict(report_code=code) for r in rows]
            self.assertIsNone(linked_paid_methods(s, o, b, sso_reports=reports))
        failure = rows[0] | dict(report_code='SPDLR02008')
        self.assertEqual(reconcile_lump_report(o[0], [failure], b), 'review_failed')
        for extra in [failure, rows[0]]:
            self.assertEqual(reconcile_lump_report(o[0], rows + [extra], b), 'review_history')

    def test_same_amount_other_person_account_or_attempt(self):
        s, o, b, rows = self.report_examples()
        for change in [dict(payee_ref='x'), dict(account_ref='x'), dict(order_ref='x'),
                       dict(payment_ref='x'), dict(section=39), dict(benefit='pension'),
                       dict(report_level='summary'), dict(amount='5581.56')]:
            self.assertIsNone(linked_paid_methods(s[:1], o, b, sso_reports=[rows[0] | change]))
        self.assertIsNone(linked_paid_methods([s[0] | dict(account_ref='x')], o, b, sso_reports=rows))

    def test_conflicting_section_or_reversal_stops_reconciliation(self):
        s, o, b, rows = self.report_examples()
        self.assertIsNone(linked_paid_methods(s[:1], o, [b[0] | dict(section=39)], sso_reports=rows))
        self.assertIsNone(linked_paid_methods(s[:1], o, b, sso_reports=[rows[0] | dict(settlement='returned')]))
        self.assertIsNone(linked_paid_methods(s[:1], o, b + [b[0] | dict(hold_status='held')], sso_reports=rows))

    def test_report_needs_separate_hold_review(self):
        s, o, b, rows = self.report_examples()
        del rows[0]['hold_status']
        for change in [{}, dict(hold_status='held'), dict(hold_status='unknown')]:
            self.assertEqual(reconcile_lump_report(o[0], [rows[0] | change], b), 'review_hold')

    def test_later_hold_invalidates_paid_sample(self):
        s, o, b, rows = self.report_examples(39)
        for part in [s, o, b, rows]:
            part[0]['hold_status'] = 'held'
            self.assertIsNone(linked_paid_methods(s[:1], o, b, sso_reports=rows))
            part[0]['hold_status'] = 'clear'
        self.assertIsNone(paid_methods([self.samples()[0] | dict(hold_status='held')]))

    def test_matching_reports_still_need_isolated_return(self):
        s, o, b, rows = self.report_examples()
        for change in [dict(observed_return=None), dict(return_scope='aggregate'),
                       dict(verified_interval=False), dict(return_total='31.56')]:
            self.assertIsNone(linked_paid_methods([s[0] | change], o, b, sso_reports=rows))

    def test_internal_reports_are_not_individual_bank_confirmations(self):
        sheets, orders, bank = self.linked_examples()
        with (ROOT/'data/bank-reports.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len({r['report'] for r in rows}))
        for r in rows:
            self.assertIn(r['source_id'], SOURCES)
            self.assertIsNone(paid_methods([self.samples()[0] | dict(report_code=r['report'])]))
            b = bank[0] | dict(report_code=r['report'])
            self.assertIsNone(linked_paid_methods(sheets, orders, [b]))
        self.assertIsNone(linked_paid_methods(sheets, orders, [bank[0] | dict(report_level='summary')]))

    def test_changed_account_requires_matching_bank_result(self):
        sheets, orders, bank = self.linked_examples()
        order = orders[0] | dict(account_ref='new')
        for account in ('old', None, ''):
            b = bank[0] | dict(account_ref=account)
            self.assertEqual(reconcile_order(order, [b]), 'check_reference')
            self.assertIsNone(linked_paid_methods(sheets, [order], [b]))
        b = bank[0] | dict(account_ref='new')
        self.assertEqual(reconcile_order(order, [b]), 'matched')

    def test_total_return_cannot_stand_in_for_final_interval(self):
        sheets, orders, bank = self.linked_examples()
        sheet = sheets[0] | dict(principal=5500, accrued=50, return_total='81.57', return_scope='interval')
        self.assertTrue(linked_paid_methods([sheet], orders, bank))
        for change in [dict(return_total='81.58'), dict(return_scope='aggregate'),
                       dict(return_scope=None), dict(observed_return=None)]:
            self.assertIsNone(linked_paid_methods([sheet | change], orders, bank))

    def test_bank_result_must_match_the_same_payment_and_payee(self):
        sheets, orders, bank = self.linked_examples()
        self.assertEqual(reconcile_order(orders[0], []), 'await_bank')
        self.assertEqual(reconcile_order(orders[0], bank[1:]), 'await_bank')
        for change, status in [(dict(payment_ref='wrong'), 'check_reference'),
                               (dict(order_ref='wrong'), 'check_reference'),
                               (dict(payee_ref='wrong'), 'check_reference'),
                               (dict(transfer='5581.56'), 'check_amount'),
                               (dict(settlement='returned'), 'reconcile_bank')]:
            with self.subTest(change=change):
                reports = bank + [bank[0] | change]
                self.assertEqual(reconcile_order(orders[0], reports), status)
                self.assertIsNone(linked_paid_methods(sheets[:1], orders, reports))

    def test_approval_is_not_settlement(self):
        sheets, orders, bank = self.linked_examples()
        for change, status in [(dict(approved=False), 'check_decision'),
                               (dict(finance_approved='true'), 'check_finance'),
                               (dict(ordered=None), 'check_amount'),
                               (dict(payment_ref=' '), 'check_reference')]:
            o = orders[0] | change
            self.assertEqual(reconcile_order(o, bank), status)
            self.assertIsNone(linked_paid_methods(sheets, [o], bank))
        self.assertIsNone(linked_paid_methods(sheets, orders, []))

    def test_matching_totals_do_not_prove_an_isolated_return(self):
        sheets, orders, bank = self.linked_examples()
        for change in [dict(kind='application'), dict(benefit='contribution_refund'),
                       dict(verified_interval=False), dict(observed_return=None),
                       dict(section=39), dict(payee_ref='p-2'), dict(order_ref='unknown'),
                       dict(payment_ref='other'), dict(settlement='returned'),
                       dict(transfer='5581.56'), dict(principal='5549.99')]:
            self.assertIsNone(linked_paid_methods([sheets[0] | change], orders, bank))
        refund = orders[0] | dict(benefit='contribution_refund')
        self.assertEqual(reconcile_order(refund, bank), 'matched')
        self.assertIsNone(linked_paid_methods(sheets, [refund], bank))

    def test_order_or_sheet_revision_needs_reconciliation(self):
        sheets, orders, bank = self.linked_examples()
        for c, o in [(sheets*2, orders), (sheets, orders*2),
                     (sheets, [orders[0], orders[1] | dict(payment_ref=' 5550 ')])]:
            with self.assertRaises(ValueError):
                linked_paid_methods(c, o, bank)

    def test_duplicated_bank_callback_not_a_second_payment(self):
        for section in (33, 39):
            sheets, orders, bank = self.linked_examples(section)
            self.assertEqual(linked_paid_methods(sheets, reversed(orders), bank*2),
                             {('days_fixed', ROUND_HALF_EVEN)})

    def test_refund_applications_cannot_identify_last_interval(self):
        for section, source, requested in [(33, 'RS33', 8250), (39, 'RS39', 432)]:
            # แม้ยอดบวกลงตัวและช่องอื่นดูเหมือนข้อมูลจ่ายจริง ก็ต้องตรวจชนิดเอกสารและสิทธิ
            row = self.samples(section)[0] | dict(source_id=source, transfer=requested,
                                                  principal=requested-1, observed_return=1)
            self.assertIsNone(paid_methods([row | dict(kind='application')]))
            self.assertIsNone(paid_methods([row | dict(benefit='contribution_refund')]))

    def test_verified_interval_gate_and_common_methods_on_synthetic_data(self):
        for section in (33, 39):
            rows = self.samples(section)
            self.assertEqual(paid_methods(rows), {('days_fixed', ROUND_HALF_EVEN)})
            for change in [dict(kind='adjudicated'), dict(section=40), dict(verified_interval=False),
                           dict(settlement='returned'), dict(settlement='sent'), dict(entitlement=None),
                           dict(illustration_rate_id='RET2025'), dict(benefit='pension'),
                           dict(single_final_payment=False), dict(payment_ref=''), dict(fee=5),
                           dict(adjustment=None), dict(adjustment=-1), dict(transfer=None),
                           dict(observed_return=None), dict(release=None)]:
                with self.subTest(change=change):
                    self.assertIsNone(paid_methods([r | change for r in rows]))
            self.assertEqual(paid_methods([rows[0] | dict(observed_return='0.01', transfer='5550.01')]), set())

    def test_reconcile_components_before_inferring_rounding(self):
        row = self.samples()[0]
        self.assertIsNone(paid_methods([row | dict(transfer='5581.56')]))
        self.assertIsNone(paid_methods([row | dict(accrued='1')]))
        self.assertEqual(paid_methods([row | dict(principal='5500', accrued='50')]), paid_methods([row]))
        for amount in ['NaN', '5581.575', 5581.57]:
            with self.assertRaises(ValueError):
                paid_methods([row | dict(transfer=amount)])

    def test_separate_regimes_and_no_reused_payment(self):
        a, b, _ = self.samples()
        for other in [a, b | dict(release='v2'), b | dict(section=39)]:
            with self.assertRaises(ValueError):
                paid_methods([a, other])

    def test_unlinked_jobs_are_not_evidence_of_root_cause(self):
        with (ROOT/'outputs/ma68-trace.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r['id'] for r in rows], [c['id'] for c in CASES])
        for r, c in zip(rows, CASES):
            self.assertEqual(r['audit_pdf'], '|'.join(c['audit']))
            self.assertEqual(r['discriminate'], c['discriminate'])
            self.assertIn(r['related_control'].split(':')[0], SOURCES)
            for field in ('job_id', 'request_id', 'estimated_days', 'plan_104', 'acceptance_ref',
                          'work_months', 'report_617', 'service_report_9',
                          'diagram_612', 'release', 'root_cause'):
                self.assertEqual(r[field], '')

    def test_reported_family_totals_cannot_identify_last_interval(self):
        with (ROOT/'data/reported-old-age.csv').open(encoding='utf8') as f:
            a, b = list(csv.DictReader(f))
        self.assertEqual((a['section'], b['section']), ('39', '33'))
        self.assertEqual(a['returns_through'], '2023-10-07')
        self.assertEqual(D(a['lump_reported']) + D(a['returns_reported']), D('155113'))
        self.assertEqual(D(a['reported_total']) - D(a['death_aid']) - D(a['funeral']), D('155113'))
        self.assertEqual(D(b['reported_total']) - D(b['section40']) - D(b['funeral']), D('16219.30'))
        self.assertEqual(b['returns_reported'], '')
        for r in (a, b):
            self.assertIn(r['source_id'], SOURCES)
            self.assertIsNone(paid_methods([r | dict(section=int(r['section']))]))

    def test_return_reusing_reference_invalidates_previous_payment(self):
        r = self.samples()[0]
        with self.assertRaises(ValueError):
            paid_methods([r, r | dict(settlement='returned')])


class MaintenanceEvidence(unittest.TestCase):
    def test_plan_is_triggered_by_estimate_not_month_count(self):
        def follow(days, first='2025-01-31', through='2025-02-01'):
            return maintenance_followup(first=first, through=through, estimated_days=days)
        self.assertEqual(follow(30), dict(work_months=['2025-01', '2025-02'], plan_104=False,
                                         check_contract=False))
        self.assertTrue(follow(31, '2025-03-01', '2025-03-31')['plan_104'])
        self.assertIsNone(follow(None, '2025-10-01', '2025-12-31')['plan_104'])
        self.assertTrue(follow(31, '2025-12-31', '2026-01-01')['check_contract'])
        for invalid in [-1, 1.5, True]:
            with self.assertRaises(ValueError):
                follow(invalid)
        with self.assertRaises(ValueError):
            follow(1, '2025-10-01', '2025-09-30')

    def test_meeting_references_have_distinct_evidence(self):
        with (ROOT/'data/ma68-meetings.csv').open(encoding='utf8') as f:
            meetings = list(csv.DictReader(f))
        self.assertEqual(len({r['meeting_date'] for r in meetings}), 9)
        self.assertEqual([r['meeting_no'] for r in meetings if r['committee']=='board'],
                         list('1234679'))
        for r in meetings:
            self.assertEqual(bool(r['source_id']), r['committee']=='board')
            self.assertIn(r['source_id'] or r['tracker'].split(':')[0], SOURCES)

    def test_reported_receipts_are_not_isolated_returns(self):
        with (ROOT/'data/paid-old-age.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r['section'], r['reported_paid'], r['received_on']) for r in rows],
                         [('33','30714.67','2018-10-03'), ('39','86480.00','2019-08-28'),
                          ('39','67124.96',''), ('39','46421.25',''),
                          ('33','22541.31',''), ('33','',''), ('33','3879.14',''), ('39','59003.52','')])
        self.assertEqual([r['amount_only'] for r in rows if r['kind']=='reported_amount'], ['153589.59'])
        self.assertEqual(sum(r['kind']=='reported_paid' for r in rows), 7)
        self.assertTrue(all(bool(r['amount_only']) != bool(r['reported_paid']) for r in rows))
        for r in rows:
            self.assertIn(r['source_id'], SOURCES)
            self.assertFalse(any(r[k] for k in ('entitlement','principal','accrued','observed_return','settlement')))
            self.assertIsNone(paid_methods([r | dict(section=int(r['section']))]))

    def test_one_satang_conflict_with_reported_total(self):
        r = PaymentTrace().samples()[0]
        self.assertIsNone(paid_methods([r | dict(reported_paid='5581.56')]))
        self.assertTrue(paid_methods([r | dict(reported_paid='5581.57')]))

    def test_alert_even_when_wrong_months_cancel(self):
        base = ledger(180, False)
        result = order_alerts(base, base | {'2025-07': D(12000), '2025-06': D(6000)},
                              award=2366, proposed=2366, transfers=[])
        self.assertEqual(result['flags'], {'basis_review'})
        self.assertEqual(len(result['changes']), 2)

    def test_duplicate_and_excess_are_separate(self):
        base = {'2025-01': D('12000')}
        def check(proposed, *rows):
            return order_alerts(base, base, award=100, proposed=proposed, transfers=rows)
        a = ('a','settled',60)
        b = ('b','settled',40)
        self.assertEqual(check(40, a, a)['flags'], set())
        self.assertEqual(check('40.01', a)['flags'], {'excess'})
        self.assertEqual(check(0, a, b)['remaining'], 0)
        self.assertEqual(check(100, a, b)['flags'], {'duplicate_risk','excess'})
        self.assertEqual(check(0, a, ('c','settled',60))['remaining'], -20)
        for row in [('a','settled',61), ('a','returned',60), ('b','sent',40), ('b','unknown',40)]:
            outcome = check(40, a, row)
            self.assertEqual(outcome['flags'], {'reconcile_bank'})
            self.assertIsNone(outcome['remaining'])
        for value in ['0.001', 'NaN', -1, True, 'x']:
            with self.assertRaises(ValueError):
                check(value)


class DisplayEvidence(unittest.TestCase):
    def test_rate_change_is_not_a_lost_month(self):
        months = ['2022-05', '2022-06', '2022-07']
        rows = [display_example(m) for m in months]
        self.assertEqual(sum(D(r['delta']) for r in rows), -2655)
        for r in rows:
            self.assertEqual([r[k] for k in ('employee','employer','reduced_display','conditional_extra','pension_base')],
                             ['7.50','7.50','15.00','442.50','15000'])
        for m in ['2022-04', '2022-08']:
            with self.assertRaises(ValueError):
                display_example(m)

    def test_extra_depends_on_full_history_not_the_display(self):
        reduced = {m:dict(employee='7.50', employer='7.50', wage=15000)
                   for m in ('2022-05','2022-06','2022-07')}
        other = {f'2023-{i:02}':dict(employee=450, employer=450) for i in range(1, 10)}
        eleven = lump_sum(reduced | dict(list(other.items())[:8]), entitlement='2023-11-01')
        twelve = lump_sum(reduced | other, entitlement='2023-11-01')
        self.assertEqual(eleven['extra_raw'], 0)
        self.assertEqual(eleven['total_raw'], D('3622.50'))
        self.assertEqual(twelve['extra_raw'], D('1327.50'))
        self.assertEqual(twelve['employee'] + twelve['employer'], D('8145'))
        self.assertIsNone(twelve['total_raw'])

    def test_ceiling_hides_lost_employer_and_mixed_section(self):
        for extra in [('2022-05',33,'second',6000), ('2022-05',39,'voluntary',None)]:
            first = [('2022-05',33,'first',15000)]
            result = check_sources(first+[extra], first, award=2000, proposed=2000, transfers=[])
            self.assertEqual(result['changes'], {})
            self.assertEqual(result['missing_sources'], [extra[:3]])
            self.assertEqual(result['flags'], {'source_review'})

    def test_two_employers_and_reversal_without_total_change(self):
        a = [('2022-05',33,'a',6000), ('2022-05',33,'b',6000)]
        b = [('2022-05',33,'a',7000), ('2022-05',33,'b',5000)]
        for other, count in [(a[::-1],0),(b,2)]:
            r = check_sources(a, other, award=1000, proposed=1000, transfers=[])
            self.assertEqual(r['changes'], {})
            self.assertEqual(len(r['changed_sources']), count)
            self.assertEqual(bool(r['flags']), bool(count))
        self.assertEqual(source_ledger(a+[('2022-05',39,'c',None)])[1], {'2022-05':15000})

    def test_duplicate_input_is_not_an_extra_month(self):
        for rows in [[('2022-05',33,'a',6000)]*2,
                     [('2022-05',39,'a',None), ('2022-05',39,'b',None)],
                     [('2022-05',33,'a',None)], [('2022-05',33,'  ',6000)]]:
            with self.assertRaises(ValueError):
                source_ledger(rows)


class MonthReview(unittest.TestCase):
    def test_round_employee_share_separately_before_combining_wages(self):
        employers = [('A', 6010, 'general'), ('B', 6010, 'general')]
        r = review_month('2025-12', employers, m39='none')
        self.assertEqual(r['employee33'], {'A': 301, 'B': 301})  # รวมก่อนปัดจะได้ 601
        self.assertEqual(r['credits'], {'2025-12': 12020})
        self.assertEqual(r['review_forms'], [])
        self.assertEqual(review_month('2025-12', reversed(employers), m39='none'), r)

    def test_cap_change_does_not_remove_second_employer(self):
        for month, cap in [('2025-12', 15000), ('2026-01', 17500)]:
            r = review_month(month, [('A', 12000, 'general'), ('B', 8000, 'general')], m39='none')
            self.assertEqual(r['employee33'], {'A': 600, 'B': 400})
            self.assertEqual(r['credits'], {month: cap})
            self.assertEqual(r['review_forms'], ['1-23/2'])

    def test_mixed_month_requires_an_explicit_finding(self):
        employers = [('A', 6000, 'general')]
        for status, base, checks in [('pending', None, []), ('confirmed', 10800, []),
                                     ('after_end', 6000, ['1-23/3'])]:
            r = review_month('2025-12', employers, m39=status)
            self.assertEqual(r['credits'], None if base is None else {'2025-12': base})
            self.assertEqual(r['review_forms'], checks)
        # ชนเพดานแม้ไม่มี ม.39 ก็ต้องรอตรวจ
        r = review_month('2025-12', [('A', 15000, 'general')], m39='pending')
        self.assertIsNone(r['credits'])

    def test_duplicate_receipt_retains_one_valid_credit(self):
        for status, expected in [('confirmed_with_duplicate', {'2026-11': 4800}), ('after_end', {})]:
            r = review_month('2026-11', [], m39=status)
            self.assertEqual(r['credits'], expected)
            self.assertEqual(r['review_forms'], ['1-23/3'])

    def test_mixed_sources_change_amount_but_never_cross_180_twice(self):
        for count in (179, 180):
            history = ledger(count, False)
            del history['2025-12']
            for status, expected in [('confirmed', 2352), ('confirmed_with_duplicate', 2352),
                                     ('after_end', 2336)]:
                r = review_month('2025-12', [('A', 6000, 'general')], m39=status)
                credits = history | r['credits']
                self.assertEqual(len(credits), count)
                pension, = first_pension(credits, insurance_end_month='2025-12',
                                         age55_month='2026-02', december_1998=False)
                self.assertEqual(pension['monthly_raw'], expected if count == 180 else None)

    def test_two_refund_checks_are_independent(self):
        r = review_month('2025-12', [('A', 9000, 'general'), ('B', 9000, 'general')],
                         m39='confirmed_with_duplicate')
        self.assertEqual(r['review_forms'], ['1-23/2', '1-23/3'])
        self.assertEqual(r['credits'], {'2025-12': 15000})
        r = review_month('2025-12', [('A', 12000, 'general')], m39='confirmed')
        self.assertEqual(r['review_forms'], [])
        self.assertEqual(r['credits'], {'2025-12': 15000})

    def test_zero_and_unresolved_are_distinct(self):
        r = review_month('2025-12', [('A', 0, 'general')], m39='none')
        self.assertEqual(r['credits'], {})
        self.assertEqual(r['employee33'], {})
        for employers, status in [([], 'none'), ([], None), ([('A', None, 'general')], 'pending'),
                                  ([('A', 5000, 'general'), (' A', 5000, 'general')], 'pending')]:
            with self.assertRaises(ValueError):
                review_month('2025-12', employers, m39=status)
        with self.assertRaises(ValueError):
            review_month('2025-13', [], m39='pending')


class HistoricalBankFlow(unittest.TestCase):
    a = ('tx1', 'p1', 'ac1', '3000.50')
    b = ('tx2', 'p2', 'ac2', '1250.25')

    def test_gsb_monthly_fee_is_a_separate_expense(self):
        r = gsb_batch_2558([self.a, self.b], [self.a], [self.b], returned_to_fund='1250.25')
        self.assertEqual((r['credited'], r['failed'], r['admin_fee'], r['return_gap']),
                         (D('3000.50'), D('1250.25'), 4, 0))
        r = gsb_batch_2558([self.a, self.b], [self.b, self.a], [])
        self.assertEqual((r['credited'], r['failed'], r['admin_fee']), (D('4250.75'), 0, 8))

    def test_failed_payment_is_distinct_from_money_returned(self):
        for returned, gap in [(None, None), (0, D('1250.25')), ('1250.24', D('.01')),
                              ('1250.26', D('-.01'))]:
            r = gsb_batch_2558([self.b], [], [self.b], returned_to_fund=returned)
            self.assertEqual((r['credited'], r['admin_fee'], r['return_gap']), (0, 0, gap))

    def test_same_amount_with_wrong_recipient_or_account(self):
        for bad in [('tx2', 'p1', 'ac2', '1250.25'), ('tx2', 'p2', 'ac1', '1250.25'),
                    ('tx2', 'p2', 'ac2', '1250.24')]:
            r = gsb_batch_2558([self.a, self.b], [self.a], [bad])
            self.assertEqual(r['mismatch'], ['tx2'])
            self.assertIsNone(r['admin_fee'])
            self.assertIsNone(r['credited'])

    def test_missing_and_extra_reports_do_not_cancel(self):
        r = gsb_batch_2558([self.a], [], [('unknown', *self.a[1:])])
        self.assertEqual((r['missing'], r['extra']), (['tx1'], ['unknown']))
        self.assertIsNone(r['failed'])
        self.assertIsNone(r['return_gap'])

    def test_ambiguous_and_invalid_batches(self):
        for ok, failed in [([self.a], [self.a]), ([self.a]*2, []),
                           ([], [('', *self.a[1:])]), ([(*self.a[:3], -1)], [])]:
            with self.assertRaises(ValueError):
                gsb_batch_2558([self.a], ok, failed)
        with self.assertRaises(ValueError):
            gsb_batch_2558([self.a], [self.a], [], returned_to_fund=-1)

    def test_offset_and_payment_are_separate_in_2557(self):
        for w, net, debt in [(0, 3000, 0), ('2999.99', D('.01'), 0),
                             (3000, 0, 0), ('3000.01', 0, D('.01'))]:
            row = pension_offset_2557(3000, w)
            self.assertEqual(row['route'], 'office' if w else 'central')
            self.assertEqual(row['net_benefit'], net)
            self.assertEqual(row['remaining_debt'], debt)
            self.assertEqual(row['offset'] + net, 3000)
            self.assertEqual(row['offset'] + debt, D(w))
        for bad in [None, -1, '1.005']:
            with self.assertRaises(ValueError):
                pension_offset_2557(3000, bad)
