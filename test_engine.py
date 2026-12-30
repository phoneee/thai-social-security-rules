import copy
import json
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

from old_age import calculate
from old_age.benefits import wage_limits
from old_age.checkpoints import pension_pct

CASES = Path(__file__).parent / "cases/old_age"
PUBLISHED = json.loads((CASES / "care-published.json").read_text())["cases"]
DEMO = json.loads((CASES / "care-transition.json").read_text())


def months(start, n):
    o = int(start[:4]) * 12 + int(start[5:]) - 1
    return [f"{i // 12:04}-{i % 12 + 1:02}" for i in range(o, o + n)]


def assumed(amount, start="1998-12", end="2040-12"):
    return dict(basis="assumed", source="test", periods=[dict(start=start, end=end, amount=amount)])


def flat(n, end, wage="15000", **extra):
    """n งวดติดกัน จบที่ end และครบ 55 ปีก่อนหน้านั้นแล้ว"""
    o = int(end[:4]) * 12 + int(end[5:]) - n
    first = f"{o // 12:04}-{o % 12 + 1:02}"
    return dict(dict(first_claim=True, history=[dict(start=first, end=end, section=33, wage=wage)],
                     december_1998=False, age55_month="2010-01", insurance_end_month=end), **extra)


def one(case):
    row, = calculate(case)["results"]
    return row


class TestPublishedExamples(unittest.TestCase):
    """ผลที่คาดมาจากเอกสารเผยแพร่ ไม่ได้สร้างจากเครื่องคำนวณนี้"""

    def test_rate_and_amount(self):
        for c in PUBLISHED:
            pct = pension_pct(c["months"], "new")
            self.assertEqual(pct, F(c["care_pct"]), c["id"])
            self.assertEqual(round(c["care_base"] * pct / 100), c["care"], c["id"])

    def test_legacy_side_from_full_history(self):
        # นับ ธ.ค. 2541 เป็นงวดแรก จึงได้ทั้งจำนวนงวดและยอดตามเอกสาร
        for c in PUBLISHED[:4]:
            ms = months("1998-12", c["months"])
            history = []
            for i, m in enumerate(ms):
                if c["first_wage"] is None:
                    wage = wage_limits(m)["max"]
                elif m >= c.get("switch", "9999-12"):
                    wage = c["after"]
                else:
                    wage = f"{c['first_wage'] * 1.003 ** i:.2f}"
                history.append(dict(month=m, section=33, wage=wage))
            r = one(dict(first_claim=True, history=history[1:], december_1998=True,
                         december_1998_base=history[0]["wage"], age55_month="2010-01",
                         insurance_end_month=ms[-1]))
            self.assertEqual(r["months"], c["months"])
            self.assertEqual(round(F(r["legacy"]["monthly"]["exact"])), c["legacy"], c["id"])

    def test_blend(self):
        c = PUBLISHED[3]
        self.assertEqual(round(F(c["legacy"] * 80 + c["care"] * 20, 100)), c["final"])


class TestEngine(unittest.TestCase):
    def test_section39_history_across_formulas(self):
        out = calculate(DEMO)
        r, = out["results"]
        # 180 งวดที่ 15,000 และ 72 งวดที่ 4,800 เมื่อ RE คงที่ ฐาน CARE คือค่าเฉลี่ยทั้งประวัติ
        self.assertEqual((out["start"], r["months"]), ("2029-01", 252))
        self.assertEqual(r["legacy"]["monthly"]["display"], "1392.00")
        base = F(180 * 15000 + 72 * 4800, 252)
        self.assertEqual(F(r["care"]["base"]["exact"]), base)
        self.assertEqual(F(r["from_2027_09"]["monthly"]["exact"]), base * 29 / 100)
        self.assertEqual(r["from_2027_09"]["selected"], "care")
        self.assertLessEqual({"reference_wages_assumed", "section39_base_assumed_4800",
                              "projected_history"}, set(out["notes"]))

    def test_transition_boundaries(self):
        # สูตรเดิม 2,000 บาท ส่วน RE สูงในอดีตทำให้ CARE ต่ำกว่า จึงเห็นน้ำหนักแต่ละปี
        for end, weight in [("2027-07", 100), ("2027-08", 100), ("2028-07", 100), ("2028-08", 80),
                            ("2029-08", 60), ("2030-08", 40), ("2031-08", 20), ("2032-07", 20),
                            ("2032-08", None)]:
            case = flat(180, end, "10000", reference_wages=assumed("20000"))
            case["reference_wages"]["periods"] = [
                dict(start="1998-12", end="2020-12", amount="20000"),
                dict(start="2021-01", end="2040-12", amount="10000")]
            r = one(case)
            new = F(r["care"]["monthly"]["exact"])
            self.assertLess(new, 2000)
            self.assertEqual(r["from_2027_09"]["legacy_weight_pct"], weight, end)
            w = weight or 0
            self.assertEqual(F(r["from_2027_09"]["monthly"]["exact"]),
                             (2000 * w + new * (100 - w)) / 100)
            self.assertEqual("until_2027_08" in r, end == "2027-07")
            self.assertEqual("legacy" in r, weight is not None)

    def test_existing_pensioner_keeps_original_window(self):
        # ข้อ 16 ใช้ข้อ 4 ซึ่งอ้างเดือนที่มีสิทธิ ค่าหลังเกิดสิทธิเดิมจึงต้องไม่มีผล
        case = flat(200, "2020-12", "9000", reference_wages=assumed("12000", end="2020-12"))
        a = one(case)
        case["reference_wages"]["periods"].append(dict(start="2021-01", end="2027-08", amount="90000"))
        self.assertEqual(a, one(case))
        self.assertEqual(a["from_2027_09"]["rule"], "P69 ข้อ 16")
        self.assertEqual(F(a["from_2027_09"]["monthly"]["exact"]), 9000 * F("22.5") / 100)

    def test_enacted_ceilings(self):
        for m, cap in [("2026-12", 17500), ("2028-12", 17500), ("2029-01", 20000),
                       ("2031-12", 20000), ("2032-01", 23000), ("2050-01", 23000)]:
            self.assertEqual(int(wage_limits(m)["max"]), cap)
        r = one(flat(240, "2032-12", "50000", reference_wages=dict(
            basis="assumed", source="test", periods=[
                dict(start="2013-01", end="2027-12", amount="10000"),
                dict(start="2028-01", end="2032-12", amount="15000")])))
        self.assertTrue(r["care"]["capped"])
        self.assertEqual(F(r["care"]["base"]["exact"]), F(12 * 17500 + 36 * 20000 + 12 * 23000, 60))

    def test_missing_reference_gives_bound_not_guess(self):
        # ฐานเดิมคิดมือ 60 งวดท้ายใต้เพดาน 15,000 และ 17,500 เช่น จบ ธ.ค. 2571
        # (24 × 15,000 + 36 × 17,500) ÷ 60 × 20% × 80% + 720 × 20% = 2,784
        for end, least in [("2020-12", 3000), ("2027-12", 3200), ("2028-12", 2784), ("2033-12", 720)]:
            case = flat(180, end, "17500")
            r = one(case)
            self.assertEqual(r["status"], "review")
            self.assertNotIn("care", r)
            self.assertTrue(any(x.startswith("RE:") for x in r["missing"]))
            self.assertEqual(F(r["from_2027_09"]["at_least"]["exact"]), least)
            full = one(dict(case, reference_wages=assumed("40000")))
            self.assertGreaterEqual(F(full["from_2027_09"]["monthly"]["exact"]), least)

    def test_december_1998_changes_route(self):
        case = flat(179, "2013-11")
        case["december_1998"] = None
        out = calculate(case)
        self.assertEqual([r["status"] for r in out["results"]], ["lump_sum", "review"])
        self.assertIn("december_1998_unconfirmed", out["notes"])
        self.assertIn("base:1998-12", out["results"][1]["missing"])
        self.assertEqual(out["results"][1]["until_2027_08"]["display"], "3000.00")

    def test_lump_sum_rule_by_date(self):
        for end, rule in [("2005-01", "P42"), ("2020-01", "P50 ข้อ 6–7"), ("2027-09", "P69 ข้อ 9–10")]:
            case = flat(24, end, age55_month="2005-01")
            self.assertEqual((one(case)["status"], one(case)["rule"]), ("lump_sum", rule))

    def test_rejects_unsafe_input(self):
        good = flat(180, "2027-09", reference_wages=assumed("15000"))
        changes = [dict(first_claim=False), dict(nickname="x"), dict(december_1998="yes"),
                   dict(december_1998_base="9000"),
                   dict(reference_wages=dict(basis="official", source="")),
                   dict(reference_wages=dict(basis="assumed", source="t", monthly={"2027-09": "0"}))]
        for change in changes:
            with self.assertRaises(ValueError):
                calculate(dict(copy.deepcopy(good), **change))
        good["history"][0]["wage"] = 15000.1
        with self.assertRaises(ValueError):
            calculate(good)

    def test_command_line(self):
        run = subprocess.run([sys.executable, "-m", "old_age.engine", str(CASES / "care-transition.json")],
                             capture_output=True, text=True, cwd=Path(__file__).parent)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), calculate(DEMO))


if __name__ == "__main__":
    unittest.main()
