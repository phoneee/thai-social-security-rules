"""Expected results are stored separately from implementation inputs."""

from fractions import Fraction as F
import json
from pathlib import Path
import unittest

from old_age.checkpoints import (
    first_route,
    grant_supplement,
    legacy_amount,
    care,
    m40_components,
    monthly_amount,
    pension_pct,
    select_history,
    short_grant,
    transition,
    PARAM,
)
from rules import explain

ROOT = Path(__file__).parent
CASES = ROOT / "cases" / "old_age"


def read(name):
    return json.loads((CASES / (name + ".json")).read_text(encoding="utf8"))


def sequence(year, n):
    return [f"{year + i // 12:04}-{1 + i % 12:02}" for i in range(n)]


def history(name):
    # ชุดจำลองจากลักษณะข้อผิดพลาด ยอดและเดือนเป็นข้อมูลตั้งขึ้น
    months = sequence(2020, 61)
    caps = dict.fromkeys(months, 15000)
    end = months[-1]

    def entry(rid, base, section=33, payer="X", state="valid", month=end, **kwargs):
        return dict(
            id=rid,
            month=month,
            section=section,
            payer=payer,
            state=state,
            base=base,
            **kwargs,
        )

    peer = None
    if name in ("last", "zero"):
        rows = [entry(m, 10000, month=m) for m in months]
        rows[-1]["base"] = 15000
        rows[1]["base"] = 11000
        rows[0]["base"] = 11000
        if name == "zero":
            rows[-2].update(base=0, id="b")
            rows[1].update(base=10000)
    elif name in ("duplicate_39", "duplicate_33"):
        s, b = (39, 4800) if name.endswith("39") else (33, 6000)
        rows = [entry("a", b, s), entry("b", b, s, state="duplicate", duplicate_of="a")]
    elif name == "assessed":
        rows = [entry("a", 9000, state="assessed", assessment_id="mock")]
    elif name == "exit":
        rows = [entry("a", 6000)]
        end = months[-2]
    elif name == "peer":
        rows, peer = [entry("a", 6000)], {end: 7000}
    elif name == "mix":
        rows = [entry("a", 12000), entry("b", None, 40), entry("c", 4800, 39)]
    elif name == "two":
        rows = [entry("a", 6000), entry("b", 8000, payer="Y")]
    elif name == "unconfirmed":
        rows = [entry("a", 6000), entry("b", 6000)]
    elif name == "unknown":
        rows = [entry("a", None)]
    else:
        raise ValueError(name)
    return rows, caps, end, peer


class OldAge(unittest.TestCase):
    def test_sources(self):
        refs = json.loads((ROOT / "old_age/sources.json").read_text())
        ids = {r["id"] for r in refs}
        self.assertEqual(len(refs), len(ids))
        self.assertTrue(all(r["url"].startswith("https://") for r in refs))
        all_cases = (
            read("examples")
            + read("observations")
            + read("history")
            + read("supplements")
        )
        self.assertEqual(len({x["id"] for x in all_cases}), len(all_cases))
        self.assertTrue(all(x["source"] in ids | {"user_redacted"} for x in all_cases))
        self.assertIn(PARAM["legacy"]["minimum"]["source"], ids)
        for p in ("legacy", "new", "m40_2561"):
            self.assertIn(PARAM[p]["source"], ids)

    def test_official_examples(self):
        for c in read("examples"):
            with self.subTest(case=c["id"]):
                x = c["input"]
                if c["stage"] == "short_grant":
                    value = short_grant([x["employee_share"]] * x["months"])
                elif c["stage"] == "amount":
                    value = monthly_amount(x["mean"], x["pct"])
                elif c["stage"] == "pct":
                    value = pension_pct(x["months"], "legacy")
                elif c["stage"] == "legacy":
                    rate = pension_pct(x["months"], "legacy")
                    self.assertEqual(rate, F(c["pct"]))
                    value = monthly_amount(x["mean"], rate)
                elif c["stage"] == "combined_allocation":
                    r = explain(x["month"], x["wage"], "general")
                    value = sum(
                        F(r[p]["allocation_raw"]["child_old"])
                        for p in ["employee", "employer"]
                    )
                else:
                    self.fail("unknown checkpoint")
                self.assertEqual(value, F(c["expected"]))

    def test_observations_are_partial_only(self):
        for c in read("observations"):
            with self.subTest(case=c["id"]):
                self.assertTrue(c["required"])
                self.assertNotIn("awarded_by_engine", c)
                if c["status"] == "components_only":
                    self.assertEqual(
                        sum(map(F, c["components"].values())), F(c["reported_total"])
                    )
                elif c["status"] == "display_only":
                    self.assertEqual(
                        [F(a) - F(b) for a, b in zip(c["after"], c["before"])],
                        list(map(F, c["delta"])),
                    )
                else:
                    self.assertEqual(c["status"], "missing_history")
                    self.assertIn("monthly_bases", c["required"])

    def test_history(self):
        for c in read("history"):
            with self.subTest(case=c["id"]):
                rows, caps, end, peer = history(c["scenario"])
                r = select_history(rows, caps, end, peer)
                self.assertEqual(r, select_history(rows[::-1], caps, end, peer))
                x = c["expected"]
                if "review" in x:
                    self.assertEqual(r["status"], "review")
                    self.assertIn(tuple(x["review"]), r["issues"])
                    self.assertIsNone(r["months"])
                    self.assertIsNone(r["mean"])
                    continue
                self.assertEqual(r["status"], "selected")
                self.assertEqual(r["months"], x["months"])
                for k in ("base", "sum"):
                    if k in x:
                        self.assertEqual(r["ledger"][end][k], F(x[k]))
                if "mean" in x:
                    self.assertEqual(r["mean"], F(x["mean"]))
                    self.assertEqual(len(r["window"]), 60)
                    self.assertEqual(r["window"][0], x["first"])
                    self.assertEqual(r["window"][-1], x.get("last", end))
                if "exclude" in x:
                    self.assertEqual(r["excluded"], {"b": x["exclude"]})

    def test_boundaries(self):
        for n, old, new in [
            (180, "20", "20"),
            (181, "20", "20.125"),
            (191, "20", "21.375"),
            (192, "21.5", "21.5"),
            (193, "21.5", "21.625"),
        ]:
            self.assertEqual(pension_pct(n, "legacy"), F(old))
            self.assertEqual(pension_pct(n, "new"), F(new))
        for v in ["new", "legacy"]:
            with self.assertRaises(ValueError):
                pension_pct(179, v)
        self.assertEqual(short_grant([300] * 11), 3300)
        with self.assertRaises(ValueError):
            short_grant([300] * 12)

    def test_care_synthetic_only(self):
        # ส่งครบ 180 เดือนแล้วหยุด มีช่องว่างก่อนเดือนเกิดสิทธิ
        months = sequence(2010, 212)  # 2010-01 ... 2027-08
        bases = dict.fromkeys(months[:180], 12000)
        ref = dict.fromkeys(months, 10000)
        caps = dict.fromkeys(months, 15000)
        r = care(bases, ref, caps, "2027-09")
        self.assertEqual((r["avg"], r["system"], r["amount"]), (F("1.2"), 10000, 2400))
        ref[months[-1]] = 16000
        self.assertEqual(care(bases, ref, caps, "2027-09")["amount"], 2424)
        ref = dict.fromkeys(months, 5000)
        ref.update(dict.fromkeys(months[-32:], 15000))
        self.assertEqual(care(bases, ref, caps, "2027-09")["amount"], 3000)
        low = dict.fromkeys(months[:180], 1650)
        self.assertEqual(
            care(low, dict.fromkeys(months, 10000), caps, "2027-09")["amount"], 720
        )
        del ref[months[-1]]
        self.assertEqual(care(bases, ref, caps, "2027-09")["missing"], ["RE:2027-08"])
        with self.assertRaises(ValueError):
            care(bases, ref, caps, "2027-08")

    def test_transition(self):
        for i, value in enumerate([4000, 3800, 3600, 3400, 3200, 3000]):
            for m in (f"{2027 + i}-09", f"{2028 + i}-08"):
                self.assertEqual(
                    transition(m, 4000, 3000, receiving_before=False), value
                )
                self.assertEqual(
                    transition(m, 3000, 4000, receiving_before=False), 4000
                )
        self.assertEqual(transition("2027-08", 4000, 3000, receiving_before=True), 4000)
        self.assertEqual(transition("2027-08", 3000, 4000, receiving_before=True), 4000)

    def test_s40_constant_plan_components(self):
        # ทดสอบสูตรรายส่วน ไม่อ้างว่ามีประวัติทางเลือก 3 รุ่น 2561 ครบ 180 งวดแล้ว
        self.assertEqual(m40_components(2, 180), (9000, 0))
        self.assertEqual(m40_components(3, 179), (26850, 0))
        self.assertEqual(m40_components(3, 180), (27000, 10000))
        with self.assertRaises(ValueError):
            m40_components(1, 180)

    def test_grant_supplements_are_not_contributions(self):
        for c in read("supplements"):
            r = grant_supplement(
                c["month"], c["base"], clause="P50.6(2)", known_at="2026-12-30"
            )
            self.assertEqual(r["amount"], F(c["expected"]))
            self.assertEqual(r["rule"]["source"], c["source"])
        for m, when, clause in [
            ("2021-01", "2022-03-24", "P50.6(2)"),
            ("2022-06", "2026-01-01", "P50.6(1)"),
            ("2022-08", "2026-01-01", "P50.6(2)"),
        ]:
            self.assertIsNone(
                grant_supplement(m, 15000, clause=clause, known_at=when)["amount"]
            )
        self.assertEqual(
            grant_supplement(
                "2021-01", 15000, clause="P50.6(2)", known_at="2022-03-25"
            )["amount"],
            F("67.5"),
        )

    def test_first_route_confirmed_facts_only(self):
        for s in (33, 39):
            for n in (178, 179, 180, 181):
                r = first_route(s, n, "2025-12", "2025-08", ordinary=True, active=False)
                self.assertEqual(
                    r,
                    ("grant_review", None)
                    if n < 180
                    else ("pension_candidate", "2026-01"),
                )
            self.assertEqual(
                first_route(s, 181, "2025-12", "2027-08", ordinary=True, active=False),
                ("pension_candidate", "2027-09"),
            )
            self.assertEqual(
                first_route(s, 181, "2025-12", None, ordinary=True, active=True),
                ("active", None),
            )
        for s, n, age, ordinary in [
            (40, 181, "2025-12", True),
            (33, None, "2025-12", True),
            (39, 181, None, True),
            (33, 181, "2025-12", False),
        ]:
            self.assertEqual(
                first_route(s, n, age, "2025-08", ordinary=ordinary, active=False),
                ("review", None),
            )

    def test_scope_links(self):
        import csv

        with (ROOT / "old_age/coverage.csv").open() as f:
            scope = list(csv.DictReader(f))
        self.assertEqual(len({x["rule_id"] for x in scope}), len(scope))
        ids = {
            c["id"]
            for n in ["examples", "history", "supplements", "observations"]
            for c in read(n)
        }
        sources = {
            r["id"] for r in json.loads((ROOT / "old_age/sources.json").read_text())
        }
        linked = set()
        for row in scope:
            self.assertNotIn(None, row)
            self.assertTrue(all(row.values()))
            self.assertTrue(set(row["source_ids"].split()) <= sources)
            for probe in row["probe"].split():
                if probe.startswith(("test_ledger.", "test_after_award.", "test_coverage_rules.", "test_five_checks.", "test_evidence_review.", "test_source_checks.", "test_transfer_trace.", "test_offset_evidence.", "test_claim_rule.")):
                    import importlib

                    module, cls, test = probe.split(".")
                    self.assertTrue(callable(getattr(getattr(importlib.import_module(module), cls), test)))
                elif probe.startswith("test_"):
                    self.assertTrue(callable(getattr(self, probe)))
                else:
                    self.assertNotEqual(probe, "none", row["rule_id"])
                    linked.add(probe)
        self.assertEqual(linked, ids)
        with (ROOT / "old_age/gazette.csv").open() as f:
            entries = list(csv.DictReader(f))
        self.assertEqual(len(entries), len({r["id"] or r["pdf_file"] for r in entries}))
        self.assertTrue(
            {"1998-008602.pdf", "2013-029632.pdf", "2026-12-04-00139891.pdf"}
            <= {r["pdf_file"] for r in entries}
        )

    def test_equal_deltas_can_hide_different_corrections(self):
        from old_age.demo import example

        a, b = example()
        for item in (a, b):
            self.assertEqual(item["counts"], [178, 181])
            self.assertEqual(
                item["routes"],
                [("grant_review", None), ("pension_candidate", "2025-05")],
            )
        self.assertEqual(a["added"], ["2010-04", "2010-05", "2010-06"])
        self.assertEqual(a["removed"], [])
        self.assertEqual(b["added"], a["added"] + ["2025-02"])
        self.assertEqual(b["removed"], ["2010-01"])

    def test_sso_example_on_a_synthetic_calendar(self):
        # เฉพาะความยาวและค่าจ้างมาจาก สปส. วันที่และรายการเหล่านี้สร้างเพื่อเชื่อมขั้น
        c = next(r for r in read("examples") if r["id"] == "OA-SSO-240")
        x = c["input"]
        months = sequence(2005, x["months"])
        rows = [
            dict(id=m, section=33, payer="X", month=m, base=x["mean"], state="valid")
            for m in months
        ]
        h = select_history(rows, dict.fromkeys(months, 15000), "2024-12")
        self.assertEqual(h["window"], months[-60:])
        route, first = first_route(
            33, h["months"], "2024-12", "2024-12", ordinary=True, active=False
        )
        self.assertEqual((route, first), ("pension_candidate", "2025-01"))
        self.assertEqual(legacy_amount(h["mean"], h["months"], first), F(c["expected"]))
        for month in ("2013-12", "2027-08"):
            self.assertEqual(legacy_amount(1650, 180, month), 720)
        for month in ("2013-11", "2027-09"):
            with self.assertRaises(ValueError):
                legacy_amount(1650, 180, month)
