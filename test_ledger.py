"""Acceptance tests จากข้อค้นพบจริง ใช้ประวัติสมมุติและเฉลยที่ตั้งแยกจากโปรแกรม"""

from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import random
import unittest

from old_age.ledger import audit, compare, months
from old_age.scenarios import (
    BEFORE,
    AFTER,
    RESTORED,
    SCENARIOS,
    sample,
    period,
    record,
    run,
    illustration,
)

END = "2025-03-31"
M = "2024-12"


def account(*events, coverage=None):
    return dict(
        subject="TEST",
        full_history=True,
        periods=coverage or [period(M, M)],
        events=list(events),
    )


def sixty_one():
    # 1/2563 ถึง 1/2568 งวดแรกกับงวดท้ายต่างจากงวดกลาง
    span = months("2020-01", "2025-01")
    return account(
        *(record(m, 10000) for m in span), coverage=[period(span[0], span[-1])]
    )


def codes(report):
    return [x["code"] for x in report["issues"]]


class AuditAcceptance(unittest.TestCase):
    def test_OA_AUD_LAST(self):
        """2566 น.34 ข้อ 2(1), 2567 น.30 ข้อ 1"""
        case = sixty_one()
        case["events"][0]["base"] = 7000
        case["events"][-1]["base"] = 14800
        r = audit(case, END)
        self.assertEqual(r["count"], 61)
        self.assertEqual(
            r["window"],
            [f"{y}-{m:02}" for y in range(2020, 2025) for m in range(1, 13)][1:]
            + ["2025-01"],
        )
        self.assertEqual(r["mean"], 10080)

    def test_OA_AUD_ZERO(self):
        """2566 น.34 ข้อ 2(2)"""
        case = sixty_one()
        case["events"][0]["base"] = 7000
        case["events"][-2].update(base=0, state="zero")
        r = audit(case, END)
        self.assertEqual(r["count"], 60)
        self.assertEqual(r["window"][0], "2020-01")
        self.assertNotIn(M, r["window"])
        self.assertEqual(r["mean"], 9950)
        self.assertEqual(r["trace"][M]["rows"][0]["reason"], "zero")
        case["events"][-2]["base"] = None
        self.assertIsNone(audit(case, END)["count"])

    def test_OA_AUD_DUP(self):
        """2566 น.34 ข้อ 2(3), 2567 น.30 ข้อ 2"""
        original = record(M, 4800, section=39, payer="SELF")
        copy = dict(
            original,
            id="D",
            proof="match-D",
            state="duplicate",
            duplicate_of=original["id"],
        )
        case = account(original, copy, coverage=[period(M, M, 39, "SELF")])
        r = audit(case, END)
        self.assertEqual((r["count"], r["trace"][M]["base"]), (1, 4800))
        self.assertEqual(r["trace"][M]["rows"][0]["reason"], "duplicate")
        copy["duplicate_of"] = "missing"
        self.assertIn("unproven_duplicate", codes(audit(case, END)))

    def test_OA_AUD_DEBT(self):
        """2567 น.30 ข้อ 3 ตรวจหนี้ประเมินกับแบบค่าจ้าง"""
        e = record(
            M, 9100, state="assessed", assessment_id="ASSESS-7", wage_report="WAGE-7"
        )
        case = account(e)
        r = audit(case, END)
        self.assertEqual((r["count"], r["trace"][M]["base"]), (1, 9100))
        for key in ["assessment_id", "wage_report", "proof"]:
            bad = deepcopy(case)
            del bad["events"][0][key]
            self.assertIsNone(audit(bad, END)["count"])
        case["events"].append(
            record(M, 9100, recorded="2025-01-15", rid="REC", supersedes=e["id"])
        )
        self.assertEqual(audit(case, END)["count"], 1)

    def test_OA_AUD_EMP_DUP(self):
        """2567 น.30 ข้อ 4 แยกส่งซ้ำกับทำงานสองแห่ง"""
        original = record(M, 6000)
        other = record(M, 6000, payer="B")
        dup = dict(
            original,
            id="copy",
            proof="match",
            state="duplicate",
            duplicate_of=original["id"],
        )
        case = account(
            original, other, dup, coverage=[period(M, M), period(M, M, 33, "B")]
        )
        r = audit(case, END)
        self.assertEqual((r["count"], r["trace"][M]["base"]), (1, 12000))
        dup.update(state="paid")
        self.assertIn("unresolved_same_payer", codes(audit(case, END)))

    def test_OA_AUD_EXIT(self):
        """2567 น.30 ข้อ 5 ตรวจถึงนายจ้างแต่ละราย แม้คนยังมีงานอีกแห่ง"""
        a = record("2024-11", recorded="2025-02-18")
        b = record(M, payer="B")
        case = account(
            a, b, coverage=[period("2024-11", "2024-11"), period(M, M, 33, "B")]
        )
        self.assertEqual(audit(case, END)["count"], 2)
        case["events"].append(record(M))
        r = audit(case, END)
        self.assertEqual(codes(r), ["outside_membership"])
        self.assertEqual(r["issues"][0]["ref"], "A-2024-12")
        self.assertIsNone(r["count"])

    def test_OA_AUD_RECON(self):
        """2568 น.33 ยอดรวมเท่ากัน แต่สลับฐานและงวดขาดคนละเดือน"""
        case = account(
            record("2024-11", 11000), record(M, 9000), coverage=[period("2024-11", M)]
        )
        for peer in ({"2024-11": 9000, M: 11000}, {"2024-10": 11000, M: 9000}):
            r = audit(case, END, peer=peer)
            self.assertEqual(codes(r), ["source_mismatch"] * 2)
            self.assertEqual(r["status"], "review")
            self.assertIsNone(r["count"])
            self.assertIsNone(r["meets_180"])
            self.assertIsNone(r["window"])
        self.assertEqual(audit(case, END, peer={"2024-11": 11000, M: 9000})["count"], 2)


class Safety(unittest.TestCase):
    def test_scope_and_caps(self):
        for month, cap in [("2025-12", 15000), ("2026-01", 17500)]:
            case = account(
                record(month, 14000),
                record(month, 4800, payer="SELF", section=39),
                record(month, 500, payer="other", section=40),
                coverage=[period(month, month), period(month, month, 39, "SELF")],
            )
            r = audit(case, AFTER)
            self.assertEqual(r["count"], 1)
            self.assertEqual(r["trace"][month]["subtotal"], 18800)
            self.assertEqual(r["trace"][month]["base"], cap)
            self.assertEqual(r["trace"][month]["rows"][-1]["reason"], "separate_40")

    def test_missing_is_not_zero(self):
        for e in [
            record(M, 0),
            record(M, None),
            record(M, 1000),
            record(M, state="pending"),
            dict(record(M), proof=None),
        ]:
            self.assertIsNone(audit(account(e), END)["count"])
        self.assertIn("missing_record", codes(audit(account(), END)))
        self.assertIsNone(
            audit(dict(account(record(M)), full_history=False), END)["count"]
        )
        self.assertIn(
            "outside_calendar",
            codes(
                audit(
                    account(record("1998-12"), coverage=[period("1998-12", "1998-12")]),
                    END,
                )
            ),
        )

    def test_idempotent_void_and_replacement(self):
        orig = record(M)
        void = record(
            M, None, state="void", rid="X", supersedes=orig["id"], recorded="2025-01-01"
        )
        new = record(M, 8000, rid="Y", recorded="2025-02-01")
        case = account(new, void, orig, deepcopy(orig))
        a = audit(case, "2024-12-31")
        self.assertEqual(a, audit(account(orig), "2024-12-31"))
        self.assertIn("missing_record", codes(audit(case, "2025-01-31")))
        b = audit(case, END)
        self.assertEqual(b["count"], 1)
        self.assertEqual(b["trace"][M]["base"], 8000)
        self.assertEqual(compare(a, b)["changed"], [M])
        self.assertEqual(compare(a, b)["net"], 0)
        self.assertEqual(b["replaced"], {orig["id"]: "X"})
        for corrupt in [
            dict(orig, base=34),
            dict(void, id="fork"),
            dict(void, id="missing", supersedes="z"),
            dict(void, id="self", supersedes="self"),
        ]:
            with self.assertRaises(ValueError):
                audit(account(orig, void, corrupt), END)

    def test_s39_screen(self):
        def check(missing):
            rows = []
            for i in range(1, 13):
                m = f"2023-{i:02}"
                if i in missing:
                    rows.append(
                        record(
                            m,
                            None,
                            section=39,
                            payer="S",
                            state="gap39",
                            due=f"{2023 + i // 12}-{i % 12 + 1:02}-15",
                            recorded="2024-02-01",
                        )
                    )
                else:
                    rows.append(record(m, 4800, section=39, payer="S"))
            return account(*rows, coverage=[period("2023-01", "2023-12", 39, "S")])

        self.assertEqual(audit(check([1, 2]), END)["count"], 10)
        self.assertEqual(audit(check([1, 4, 7]), END)["count"], 9)
        self.assertEqual(codes(audit(check([1, 4, 7, 10]), END)), ["s39_under_nine"])
        three = check([2, 3, 4])
        r = audit(three, END)
        self.assertEqual(
            r["issues"], [dict(month="2023-02", code="s39_three_unpaid", ref="2023-04")]
        )
        three["events"][1]["due"] = "2025-04-15"
        self.assertEqual(codes(audit(three, END)), ["check_due_date"])
        three["events"].pop(1)
        self.assertEqual(codes(audit(three, END)), ["missing_record"])

    def test_boundaries_and_noncontinuous(self):
        for n in (178, 179, 180, 181):
            span = months("2009-01", "2024-12")[: n + 1]
            rows = [record(m) for m in span]
            rows[2].update(state="zero", base=0)
            r = audit(account(*rows, coverage=[period(span[0], span[-1])]), AFTER)
            self.assertEqual(r["count"], n)
            self.assertEqual(r["meets_180"], n >= 180)
            self.assertEqual(r["month_180"], "2024-01" if n >= 180 else None)

    def test_scenarios(self):
        expected = {
            "assessed": (178, 181),
            "section39": (None, 181),
            "reversal": (178, 181),
            "duplicate": (178, 178),
            "overlap": (None, 178),
            "gap39": (None, None),
            "exit": (178, None),
            "peer": (178, None),
        }
        self.assertEqual(set(expected), set(SCENARIOS))
        for name, counts in expected.items():
            case = sample(name)
            result = run(case, BEFORE, AFTER)
            a, b, d = result["before"], result["after"], result["diff"]
            self.assertEqual((a["count"], b["count"]), counts)
            self.assertEqual(a["observed_count"], 178)
            if None in counts:
                self.assertIsNone(d["crossed_180"])
            if counts[-1] == 181:
                self.assertEqual(b["month_180"], "2023-11")
            if name in ("section39", "assessed", "peer"):
                self.assertEqual(d["added"], RESTORED)
            if name == "assessed":
                self.assertEqual(d["window_added"], [])
                self.assertEqual(d["net"], 3)
                self.assertTrue(d["crossed_180"])
            if name == "peer":
                self.assertEqual(b["observed_count"], 181)
                self.assertEqual(codes(b), ["source_mismatch"] * 3)
            if name == "reversal":
                self.assertEqual(d["removed"], ["2018-05"])
                self.assertEqual(d["added"], RESTORED + ["2018-04"])
            random.Random(4).shuffle(case["events"])
            self.assertEqual(run(case, BEFORE, AFTER), result)

    def test_same_delta_is_not_a_causal_match(self):
        obs = json.loads(
            (Path(__file__).parent / "cases/old_age/observations.json").read_text()
        )
        observed = next(x for x in obs if x["id"] == "OA-OBS-178")
        result = run(sample("reversal"), BEFORE, AFTER)
        parts = illustration(result)
        self.assertEqual(
            [x["delta"] for x in parts.values()], [108] * 4 + [F("-889.50")]
        )
        self.assertEqual(
            sum(x["delta"] for x in parts.values()),
            F(observed["after"][1]) - F(observed["before"][1]),
        )
        self.assertEqual(observed["status"], "display_only")
        self.assertNotIn("claimed_amount", result)


class Integration(unittest.TestCase):
    def test_disallow_mixed_people(self):
        for group in ("events", "periods"):
            data = account(record(M))
            data[group][0]["subject"] = "OTHER"
            with self.assertRaises(ValueError):
                audit(data, END)

    def test_pension_from_checked_history(self):
        from old_age import first_pension

        result = run(sample("assessed"), BEFORE, AFTER)
        for when in ("before", "after"):
            r = result[when]
            self.assertEqual(r["status"], "checked")
            credits = {
                m: int(t["base"])
                for m, t in r["trace"].items()
                if t["base"] is not None
            }
            benefit = first_pension(
                credits,
                age55_month="2024-03",
                insurance_end_month="2023-12",
                december_1998=False,
            )[0]
            self.assertEqual(benefit["months"], r["count"])
            if when == "before":
                self.assertIsNone(benefit["monthly_raw"])
            else:
                self.assertEqual(benefit["start"], "2024-04")
                self.assertEqual(benefit["pct"], 20)
                self.assertEqual(benefit["monthly_raw"], 2400)
                self.assertEqual(benefit["basis_months"], r["window"])

    def test_report_in_sync(self):
        from old_age.review import ROOT, build

        html = build()
        self.assertEqual(html.count('type="radio"'), 8)
        self.assertEqual(html.count('<article id="c'), 8)
        self.assertEqual(html, (ROOT / "outputs/month-audit.html").read_text())

    def test_cli_roundtrip(self):
        import subprocess
        import sys
        import tempfile

        def call(*args):
            return subprocess.run(
                [sys.executable, "-m", "old_age.audit", *args],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.json"
            for key, expected in (("assessed", 0), ("peer", 1)):
                source = call("--example", key, "--export")
                self.assertEqual(source.returncode, 0)
                path.write_text(source.stdout)
                check = call(
                    "--input",
                    str(path),
                    "--before",
                    BEFORE,
                    "--as-of",
                    AFTER,
                    "--summary",
                )
                self.assertEqual(check.returncode, expected, check.stderr)
                self.assertEqual(
                    json.loads(check.stdout)["diff"]["observed_counts"], [178, 181]
                )
            path.write_text('{"subject":"X","subject":"Y"}')
            self.assertEqual(call("--input", str(path), "--as-of", AFTER).returncode, 2)
