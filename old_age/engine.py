"""ต่อสูตรบำนาญชราภาพ ม.33/39 ตั้งแต่กฎปี 2550 ถึง CARE และบทเปลี่ยนผ่านในทางเดียว

รับประวัติที่ตรวจแล้วของผู้มีชีวิตซึ่งขอครั้งแรก คืนผลรายขั้นพร้อมข้ออ้างอิง
ไม่อนุมัติสิทธิและไม่ตัดสินวิธีปัดเศษ ขาดค่าจ้างอ้างอิงจะไม่เดาค่าแทน
"""

import argparse
import json
from fractions import Fraction as F
from pathlib import Path

from .benefits import (
    FIRST, MINIMUM, NEW_RULE, first_pension, pension_credits, pension_start, wage_limits,
)
from .checkpoints import PARAM, care, money, ordinal, transition
from rules import MONTHS

VERSION = "old-age-engine-1"
KEYS = {
    "first_claim", "history", "december_1998", "december_1998_base",
    "age55_month", "insurance_end_month", "reference_wages",
}
RE_KEYS = {"basis", "source", "monthly", "periods"}
CARE_END = "2032-09"


def _span(start, end):
    lo, hi = ordinal(start), ordinal(end)
    if hi < lo:
        raise ValueError("ช่วงเดือนกลับลำดับ")
    return [f"{i // 12:04}-{i % 12 + 1:02}" for i in range(lo, hi + 1)]


def _reference(spec):
    """ค่าจ้าง ม.33 ทั้งระบบตาม P69 ข้อ 3 ระบุเสมอว่าเป็นค่าประกาศหรือสมมุติ"""
    if spec is None:
        return None, {}
    if spec.keys() - RE_KEYS or spec.get("basis") not in ("official", "assumed"):
        raise ValueError("reference_wages ต้องระบุ basis เป็น official หรือ assumed")
    if not isinstance(spec.get("source"), str) or not spec["source"].strip():
        raise ValueError("ระบุที่มาของค่าจ้างอ้างอิง")
    values = {}
    for p in spec.get("periods", []):
        for m in _span(p["start"], p["end"]):
            if m in values:
                raise ValueError(f"ค่าจ้างอ้างอิงซ้อนกัน {m}")
            values[m] = p["amount"]
    for m, amount in spec.get("monthly", {}).items():
        ordinal(m)
        if m in values:
            raise ValueError(f"ค่าจ้างอ้างอิงซ้อนกัน {m}")
        values[m] = amount
    if any(not money(v) for v in values.values()):
        raise ValueError("ค่าจ้างอ้างอิงต้องมากกว่าศูนย์")
    return spec["basis"], values


def _amount(value):
    """ค่าเต็มเป็นเศษส่วน ส่วน display ใช้อ่านเท่านั้น ยังไม่ใช่ยอดสั่งจ่าย"""
    value = F(value)
    satang = (value * 100 + F(1, 2)) // 1
    return {"exact": str(value), "display": f"{satang // 100}.{satang % 100:02}"}


def _weight(start):
    """น้ำหนักสูตรเดิมตาม P69 ข้อ 17 คืน None เมื่อพ้นห้าปีแรก"""
    if start < NEW_RULE:
        return 100
    if start >= CARE_END:
        return None
    return PARAM["new"]["legacy_weight_pct"][(ordinal(start) - ordinal(NEW_RULE)) // 12]


def _lump_rule(month):
    if month >= NEW_RULE:
        return "P69 ข้อ 9–10"
    if month > "2007-09":
        return "P50 ข้อ 6–7"
    return "P42" if month < "2007-09" else "P42 หรือ P50 ตามวันเกิดสิทธิ"


def _case(old, credits, december_base, reference, start, entitlement):
    credited = old["december_1998"]
    row = {"december_1998": credited, "months": old["months"], "missing": []}
    if not old["pension_months_met"]:
        row.update(status="lump_sum", rule=_lump_rule(entitlement), next="old_age.lump_sum")
        return row
    if old["monthly_raw"] is None:
        row.update(status="review", missing=["base:" + m for m in old["missing_bases"]])
        return row
    before = start < NEW_RULE
    legacy = F(old["monthly_raw"])
    window = old["basis_months"]
    weight = _weight(start)
    if weight is not None:
        row["legacy"] = {
            "rule": "P50 ข้อ 2 และ 4", "pct": str(old["pct"]),
            "window": [window[0], window[-1]],
            "base": _amount(sum(F(credits[m]) for m in window) / len(window)),
            "monthly": _amount(legacy),
        }
        if before:
            row["until_2027_08"] = row["legacy"]["monthly"]
    bases = {m: None if b is None else str(b) for m, b in credits.items()}
    if credited:
        bases[FIRST] = december_base
    missing = ["base:" + m for m, b in sorted(bases.items()) if b is None]
    if not missing:
        t = ordinal(start)
        prior = [f"{j // 12:04}-{j % 12 + 1:02}" for j in range(t - PARAM["new"]["window"], t)]
        caps = {m: wage_limits(m)["max"] for m in set(prior) | set(bases)}
        new = care(bases, reference, caps, start, receiving_before=before)
        missing = new.get("missing", [])
    clause = "ข้อ 16" if before else "ข้อ 4 และ 7" if weight is None else "ข้อ 17"
    if missing:
        row.update(status="review", missing=missing)
        # ยอดใหม่ไม่ต่ำกว่า 720 บาท จึงบอกขอบล่างได้โดยไม่ต้องรู้ RE
        floor = F(str(MINIMUM))
        least = floor if weight is None else max(
            floor, legacy if before else (legacy * weight + floor * (100 - weight)) / 100)
        row["from_2027_09"] = {"rule": "P69 " + clause, "at_least": _amount(least)}
        return row
    row["care"] = {
        "rule": "P69 ข้อ 3–4 และ 7", "pct": str(new["pct"]), "average_score": str(new["avg"]),
        "system_average": _amount(new["system"]), "ceiling_average": _amount(new["limit"]),
        "capped": new["avg"] * new["system"] > new["limit"],
        "base": _amount(new["base"]), "monthly": _amount(new["amount"]),
    }
    final = new["amount"] if weight is None else transition(
        start, legacy, new["amount"], receiving_before=before)
    row.update(status="calculated", from_2027_09={
        "rule": "P69 " + clause, "legacy_weight_pct": weight,
        "selected": "care" if final == new["amount"] else "legacy" if weight == 100 else "blend",
        "monthly": _amount(final),
    })
    return row


def calculate(case):
    """คำนวณหนึ่งประวัติ คืน dict ที่แปลงเป็น JSON ได้ ดูรูปแบบใน docs/engine.md"""
    if not isinstance(case, dict) or case.keys() - KEYS:
        raise ValueError(f"มีช่องที่ไม่รู้จัก {sorted(set(case) - KEYS)}")
    if case.get("first_claim") is not True:
        raise ValueError("รองรับเฉพาะผู้มีชีวิตที่ขอครั้งแรกและยังไม่เคยกลับเข้าประกันตน")
    records = []
    for r in case["history"]:
        # float เพี้ยนได้และรูปแบบช่วงช่วยให้ไฟล์ตัวอย่างสั้น
        if isinstance(r.get("wage"), float):
            raise ValueError("ใส่ค่าจ้างเป็นจำนวนเต็มหรือข้อความ")
        for m in _span(r["start"], r["end"]) if "start" in r else [r["month"]]:
            records.append((m, r["section"], r.get("wage")))
    credits = pension_credits(records, projected=True)
    basis, reference = _reference(case.get("reference_wages"))
    december = case["december_1998"]
    december_base = case.get("december_1998_base")
    if december_base is not None:
        limits = wage_limits(FIRST)
        if december is False or not money(limits["min"]) <= money(december_base) <= money(limits["max"]):
            raise ValueError("ตรวจฐาน ธ.ค. 2541")
    age55, end = case["age55_month"], case["insurance_end_month"]
    start = pension_start(age55, end)
    results = [
        _case(old, credits, december_base, reference, start, max(age55, end))
        for old in first_pension(
            credits, age55_month=age55, insurance_end_month=end,
            december_1998=december, p69_comparison=True)
    ]
    notes = ["rounding_unconfirmed"]
    if december is None:
        notes.append("december_1998_unconfirmed")
    if start < NEW_RULE and any("from_2027_09" in r for r in results):
        notes.append("clause16_original_window")
    if any(m > MONTHS[-1] for m in credits):
        notes.append("projected_history")
    if any(m > MONTHS[-1] and s == 39 for m, s, _ in records):
        notes.append("section39_base_assumed_4800")
    if basis == "assumed" and any("care" in r for r in results):
        notes.append("reference_wages_assumed")
    return {
        "version": VERSION, "start": start, "reference_basis": basis,
        "reference_source": (case.get("reference_wages") or {}).get("source"),
        "notes": notes, "results": results, "source_ids": "P42 P50 MIN56 B38 B39 B68 P69",
    }


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("ชื่อช่องซ้ำใน JSON")
    return out


def main():
    p = argparse.ArgumentParser(description="คำนวณบำนาญชราภาพ ม.33/39 จากไฟล์ JSON หนึ่งประวัติ")
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        out = calculate(json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique))
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as error:
        p.error(str(error))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if any(r["status"] == "review" for r in out["results"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
