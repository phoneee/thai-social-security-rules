"""จุดตรวจ ม.33/39 หลังอนุมัติ นอกจากฎีกา 3307/2567 ใช้ตัวเลขจำลอง"""
import unittest
from decimal import Decimal as D

from after_award import death_award, disability, life_check, resume, section56


class AfterAward(unittest.TestCase):
    def test_s01_court_3307(self):
        row = resume(reentry='2014-03-03', resume_due='2019-03-01',
                     previous_pension='2644.40', previous_base=13222, new_months=60)
        self.assertEqual(row['stop_month'], '2014-03')
        self.assertEqual(row['monthly_raw'], D('3636.05'))

    def test_s01_old_does_not_carry_remainders(self):
        case = dict(reentry='2024-01-29', resume_due='2026-01-01',
                    previous_pension=3000, previous_base=15000)
        for count, expected in [(0, 3000), (11, 3000), (12, 3225), (23, 3225), (24, 3450)]:
            self.assertEqual(resume(**case, new_months=count)['monthly_raw'], expected)
        with self.assertRaises(ValueError):
            resume(**case, new_months=25)

    def test_s01_care_protected_base(self):
        case = dict(reentry='2027-08-01', resume_due='2027-09-01',
                    previous_pension=3000, previous_base=15000, new_months=1)
        self.assertIsNone(resume(**case)['monthly_raw'])
        for recalculated, expected in [(4800, '3018.75'), (15000, '3018.75'), (16000, '3220')]:
            row = resume(**case, previous_months=180, care_base=recalculated)
            self.assertEqual(row['rate'], D('.20125'))
            self.assertEqual(row['monthly_raw'], D(expected))
        self.assertEqual(resume(**case, previous_months=191, care_base=15000)['monthly_raw'], 3225)

    def test_s02_before_first(self):
        base = dict(first_due='2026-02-01', death='2026-02-02', received_months=0,
                    employee=50000, employer=50000)
        self.assertIsNone(death_award(**base, before_first=True)['total_raw'])
        self.assertEqual(death_award(**base, before_first=True, returns=12000)['total_raw'], 112000)
        with self.assertRaises(ValueError):
            death_award(**base)
        with self.assertRaises(ValueError):
            death_award(**base, before_first=True, last_pension=3000)

    def test_s02_month_boundaries(self):
        for n, amount in [(49, 33000), (50, 30000), (51, 27000), (59, 3000), (60, 0), (61, 0)]:
            month = 4 + n - 1  # เริ่ม พ.ค. 2565
            died = f'{2022 + month//12}-{month%12 + 1:02}-15'
            row = death_award(first_due='2022-05-01', death=died, received_months=n, last_pension=3000)
            self.assertEqual(row['total_raw'], amount)

    def test_s02_transition_and_gaps(self):
        case = dict(first_due='2018-01-01', last_pension=3000)
        self.assertEqual(death_award(**case, death='2022-11-30', received_months=59)['total_raw'], 30000)
        with self.assertRaises(ValueError):
            death_award(**case, death='2022-12-01', received_months=59)
        self.assertEqual(death_award(**case, death='2022-12-01', received_months=60)['route'],
                         'review_transition')
        self.assertEqual(death_award(**case, death='2023-01-01', received_months=61)['total_raw'], 0)

    def test_s03_suspended(self):
        case = dict(first_due='2022-05-01', reentry='2023-05-17', death='2025-06-01',
                    received_months=12, last_pension=3000, employee=1100)
        row = death_award(**case, new_months=11)
        self.assertEqual((row['factor'], row['total_raw']), (48, 145100))
        self.assertIsNone(death_award(**case, new_months=12, employer=1100)['total_raw'])
        self.assertEqual(death_award(**case, new_months=12, employer=1100, returns=40)['total_raw'], 146240)
        with self.assertRaises(ValueError):
            death_award(**case, new_months=11, employer=1100)
        with self.assertRaises(ValueError):
            death_award(**case, new_months=27)

    def test_s03_transition(self):
        case = dict(first_due='2018-01-01', reentry='2022-04-01',
                    received_months=51, last_pension=3000, employee=100, new_months=1)
        for died in ['2022-04-28', '2022-04-29']:
            self.assertEqual(death_award(**case, death=died)['total_raw'], 30100)
        case.update(first_due='2022-05-01', reentry='2027-05-01', received_months=60)
        self.assertEqual(death_award(**case, death='2027-06-01')['total_raw'], 100)
        case.update(reentry='2027-06-01', received_months=61)
        self.assertIsNone(death_award(**case, death='2027-06-30')['total_raw'])

    def test_s03_care_under_twelve(self):
        case = dict(first_due='2027-09-01', reentry='2027-10-01', death='2027-11-30',
                    received_months=1, last_pension=3000, employee=100, employer=100, new_months=1)
        self.assertIsNone(death_award(**case)['total_raw'])
        self.assertEqual(death_award(**case, returns=2)['total_raw'], 177202)

    def test_s05_disability(self):
        same = disability(concurrent=True, pension_paid_before=0, gross_lump=100000)
        self.assertEqual((same['offset'], same['net_raw']), (0, 100000))
        with self.assertRaises(ValueError):
            disability(concurrent=True, pension_paid_before=3000, gross_lump=100000)
        case = dict(concurrent=False, pension_paid_before=12000, covered_from='2026-01-01',
                    covered_until='2026-06-30', onset='2026-06-30')
        self.assertEqual(disability(**case, gross_lump=100000)['net_raw'], 88000)
        self.assertEqual(disability(**case, gross_lump=12000)['net_raw'], 0)
        self.assertIsNone(disability(**case, gross_lump=11999)['net_raw'])
        self.assertIsNone(disability(**case, gross_lump=None)['net_raw'])
        for day in ('2025-12-31', '2026-07-01', None):
            self.assertEqual(disability(**(case | dict(onset=day)), gross_lump=100000)['route'],
                             'review_section38')

    def test_s06_life(self):
        case = dict(residence='thai', registry_ok=False, received='2024-02-01')
        self.assertEqual(life_check(**case, as_of='2024-03-02')['status'], 'await_proof')
        self.assertEqual(life_check(**case, as_of='2024-03-03')['status'], 'review_overdue')
        self.assertEqual(life_check(residence='thai', as_of='2025-11-01')['status'], 'request_proof')
        self.assertEqual(life_check(residence='thai', registry_ok=True, as_of='2025-11-01')['status'], 'verified')

    def test_s06_october(self):
        for residence in ('foreign_in', 'foreign_out'):
            self.assertEqual(life_check(residence=residence, as_of='2026-10-31')['status'], 'await_proof')
            self.assertEqual(life_check(residence=residence, as_of='2026-11-01')['status'], 'review_overdue')
            self.assertEqual(life_check(residence=residence, as_of='2027-09-01')['status'], 'review_P69_registry')
            self.assertEqual(life_check(residence=residence, as_of='2027-01-02', review_year=2026)['status'],
                             'review_overdue')

    def test_s06_two_clocks(self):
        self.assertEqual(section56(stage='claim', start='2002-03-01', checked_on='2004-01-01')['status'],
                         'review_transition')
        case = dict(start='2024-02-29', checked_on='2026-03-01')
        self.assertEqual(section56(stage='claim', **case)['status'], 'refer_secretary')
        self.assertEqual(section56(stage='collect', **case)['status'], 'review_fund')
        self.assertEqual(section56(stage='collect', start=None, checked_on='2026-01-01')['status'], 'missing_start')
        self.assertEqual(section56(stage='claim', start='2024-01-01', checked_on='2026-01-01')['status'], 'within_window')
        self.assertEqual(section56(stage='claim', start='2014-01-01', checked_on='2019-03-10')['status'], 'review_transition')
