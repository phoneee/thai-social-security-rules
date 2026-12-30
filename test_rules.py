import unittest
from rules import MONTHS, REGIONS, SOURCES, monthly, explain, contribution, gap_rows, D


class TestRules(unittest.TestCase):
    def test_coverage(self):
        rows = [monthly(m) for m in MONTHS]
        self.assertEqual(len(set(MONTHS)), 432)
        self.assertEqual(sum(bool(r['employee_pct']) for r in rows), 429)
        self.assertEqual(sum(bool(r['gap']) for r in rows), 66)
        self.assertEqual(len(set(REGIONS[0]['provinces'])), 55)

    def test_research_refs(self):
        rows = list(gap_rows(monthly(m) for m in MONTHS))
        refs = {r['month']: r['research_refs'] for r in rows if r['research_refs']}
        self.assertEqual(len(refs), 50)
        self.assertEqual(sum(v == 'NAT35' for v in refs.values()), 48)
        self.assertEqual(refs['1995-03'], 'F38 RF38 J43')
        self.assertEqual(refs['1998-12'], 'CU42B SWU45')
        for r in rows:
            self.assertTrue(set(r['research_refs'].split()) <= SOURCES.keys())
            self.assertFalse({'NAT35', 'SWU45', 'SSO68C'} & set(r['source_ids'].split()))

    def test_early_law(self):
        self.assertEqual(monthly('1991-02')['evidence'], 'pre_collection')
        self.assertEqual(monthly('1995-02')['daily_cap_thb'], 500)
        self.assertEqual(monthly('1995-03')['cap_thb'], '')
        self.assertEqual(monthly('1995-04')['cap_thb'], '15000')
        for month in MONTHS[2:84]:
            row = monthly(month)
            self.assertEqual(row['employee_pct'], '1.5')
            self.assertIn('R34', row['source_ids'])
            if month < '1995-04':
                self.assertEqual(row['employee_at_cap_thb'], '')
                if month == '1995-03':
                    with self.assertRaises(ValueError):
                        explain(month, 15000, 'general')
                else:
                    result = explain(month, 16000, 'general')
                    self.assertIn('OCS35', row['source_ids'].split())
                    self.assertEqual(result['divisor_days'], 30)
                    self.assertEqual(result['base'], 15000)
                    self.assertEqual(result['employee']['raw'], 225)
                    self.assertIsNone(result['employee']['payable'])
                    self.assertEqual(explain(month, '10000.01', 'general')['employee']['raw'],
                                     D('150.00015'))
            else:
                self.assertEqual(explain(month, 15000, 'general')['employee']['payable'], 225)

    def test_daily(self):
        import calendar
        for m in MONTHS[2:50]:
            days = calendar.monthrange(*map(int, m.split('-')))[1]
            a = explain(m, [600, 400] + [0]*(days-2), 'general')
            self.assertEqual(a['base'], 900)
            self.assertEqual(a['employee']['raw'], D('13.50'))
            self.assertIsNone(a['employee']['payable'])
            b = explain(m, [500, 500] + [0]*(days-2), 'general')
            self.assertEqual(b['employer']['raw'], 15)
        for bad in [[0]*28, [-1]*29, ['0.001']*29]:
            with self.assertRaises(ValueError):
                explain('1992-02', bad, 'general')
        for m in ('1995-03', '1998-12'):
            self.assertIn('F38', monthly(m)['source_ids'])
            with self.assertRaises(ValueError):
                explain(m, [500]*31, 'general')

    def test_historical_schedules(self):
        for start, end, rule, government, employee in [
            ('1998-01', '1998-11', 'R41', '1', '1'),
            ('1999-01', '1999-03', 'R41C', '2', '2'),
            ('1999-04', '1999-12', 'R42', '2', '2'),
            ('2000-01', '2000-12', 'R42', '2', '3'),
            ('2001-01', '2002-12', 'R43', '2', '3'),
            ('2003-01', '2003-12', 'R45', '2', '4'),
        ]:
            for month in MONTHS[MONTHS.index(start):MONTHS.index(end)+1]:
                row = monthly(month)
                self.assertIn(rule, row['rate_refs'].split())
                self.assertEqual(row['government_pct'], government)
                result = explain(month, 20000, 'general')
                for party in ('employer', 'employee'):
                    self.assertEqual(result[party]['payable'], 150 * int(employee))
                    self.assertEqual(sum(result[party]['allocation_raw'].values()), result[party]['raw'])
        december = monthly('1998-12')
        self.assertEqual(december['four_employee_pct'], '1')
        self.assertEqual(december['child_old_employee_pct'], '1')
        self.assertEqual(december['employee_pct'], '')
        self.assertIn('CAB42', december['source_ids'])
        self.assertIn('F42', december['source_ids'].split())
        self.assertNotIn('F42', december['base_ref'].split())
        self.assertIn('RF38', monthly('1995-03')['source_ids'].split())
        for month in ('1995-03', '1998-12'):
            self.assertIn('J43', monthly(month)['source_ids'].split())
        self.assertNotIn('G42', monthly('1999-03')['act'])
        self.assertIn('G42', monthly('1999-04')['act'])

    def test_boundary(self):
        for m, amount in [('2003-01',600),('2004-01',750),('2009-07',450),
                          ('2010-01',750),('2012-06',450),('2012-07',600),
                          ('2013-12',600),('2014-01',750),('2020-03',150),
                          ('2020-09',300),('2021-01',450),('2021-02',75),
                          ('2021-06',375),('2021-09',375),('2022-10',450),
                          ('2025-12',750),('2026-01',875)]:
            self.assertEqual(explain(m,20000,'general')['employee']['payable'],amount,m)

    def test_reduction(self):
        r = explain('2022-06',20000,'general')
        self.assertEqual(r['base'],15000)
        for p in ('employee','employer'):
            self.assertEqual(r[p]['payable'],150)
            self.assertEqual(r[p]['allocation_raw']['child_old'],D('7.50'))
        # AR63 PDF 38–40 และอัตรารวมตาม C63A/C63B ที่ฐาน 15,000 บาท
        for m, party, parts in [('2020-04','employee',('15','120','15')),
                                ('2020-04','employer',('75','450','75')),
                                ('2020-10','employee',('75','75','150')),
                                ('2020-10','employer',('75','75','150'))]:
            r = explain(m,20000,'general')[party]
            self.assertEqual(tuple(r['allocation_raw'].values()), tuple(map(D,parts)))
            self.assertEqual(sum(r['allocation_raw'].values()), r['raw'])
        for m, government in [('2020-03',('1.5','1','0.25')), ('2020-11',('0.5','1','1.25'))]:
            row = monthly(m)
            self.assertEqual(row['evidence'],'reported_split')
            self.assertIn('AR63',row['source_ids'].split())
            self.assertEqual(tuple(row[g+'_government_pct'] for g in ('four','child_old','unemployment')), government)
        self.assertEqual(explain('2020-04',20000,'general')['employer']['payable'],600)

    def test_relief(self):
        seen = set()
        for rule in REGIONS:
            for m in MONTHS:
                for province in rule['provinces']:
                    if not rule['from'] <= m <= rule['through']:
                        continue
                    self.assertNotIn((m, province), seen)
                    seen.add((m, province))
                    r = explain(m, 20000, province)
                    self.assertIn(rule['source'], r['schedule'])
                    for p in ('employer', 'employee'):
                        self.assertEqual(r[p]['payable'], 525 if m >= '2026-01' else 450)
                        parts = r[p]['allocation_raw']
                        if rule['source'] == 'D60':
                            self.assertIsNone(parts)
                            continue
                        # มติบอร์ด 13/2567, 18/2567 และ 27/2568 ให้สองกรณีต่างกันแม้ฝ่ายละ 3% เท่ากัน
                        expected = D('2.90') if rule['source'] == 'D69' else D('1.45')
                        self.assertEqual(parts['child_old'], r['base']*expected/100)
                        self.assertEqual(sum(parts.values()), r[p]['raw'])
        self.assertEqual(len(seen), 12*3 + 55*6 + 3*6 + 9*6)
        for m, province in [('2016-12','ระนอง'), ('2017-04','ระนอง'),
                            ('2024-10','ปัตตานี'), ('2025-05','ปัตตานี'),
                            ('2025-11','สงขลา'), ('2026-06','สงขลา')]:
            with self.assertRaises(ValueError):
                explain(m, 20000, province)
        self.assertEqual(explain('2026-01', 20000, 'general')['employee']['payable'], 875)
        self.assertEqual(explain('2026-01', 1000, 'สงขลา')['employee']['payable'], 50)

    def test_relief_sources(self):
        self.assertIn('ของ D60', monthly('2017-02')['gap'])
        for m, refs in [('2024-10',{'BR1367'}), ('2024-12',{'BR1367','BR1867'}), ('2026-05',{'BR2768'})]:
            row = monthly(m)
            self.assertLessEqual(refs, set(row['source_ids'].split()))
            self.assertNotIn('การจัดสรร', row['gap'])
        # ผู้ที่ไม่เข้าเงื่อนไขพื้นที่ยังใช้อัตราทั่วไป
        self.assertEqual(explain('2024-12',15000,'general')['employee']['allocation_raw']['child_old'], 450)

    def test_filing(self):
        self.assertEqual(monthly('1998-12')['form_refs'], 'F38')
        self.assertEqual(monthly('1999-01')['form_refs'], 'F38 F42')
        self.assertEqual(monthly('2018-12')['form_refs'], 'F58 F61')
        self.assertEqual(monthly('2026-01')['form_refs'], 'F61 F68')
        self.assertEqual(explain('2004-03', 1000, 'general')['base'], 1650)
        self.assertIn('X68S', monthly('2025-11')['filing_refs'])
        self.assertEqual(monthly('2026-05')['filing_refs'], 'EP67')
        self.assertEqual(monthly('2024-11')['filing_refs'], 'EP66 X67 X68')
        self.assertNotIn('F68', monthly('2025-12')['source_ids'].split())
        self.assertIn('F68', monthly('2026-01')['source_ids'].split())
        self.assertEqual(explain('2026-12', 1000, 'general')['employee']['payable'], 83)

    def test_guardrails(self):
        for m,w,s in [('1995-03',20000,'general'),('1998-12',20000,'general'),
                      ('2026-06',20000,'สงขลา'),('2026-06',0,'general')]:
            with self.assertRaises(ValueError):
                explain(m,w,s)
        self.assertEqual(explain('2024-10',20000,'เชียงราย')['employee']['payable'],450)
        self.assertEqual(contribution(1650,5),83)
        self.assertEqual(contribution(1669,5),83)


if __name__ == '__main__':
    unittest.main()
