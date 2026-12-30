"""เครื่องมือทดสอบรายขั้น คำนวณแบบเศษส่วน ยังไม่ปัดเป็นยอดสั่งจ่าย"""

from collections import defaultdict
from datetime import date
from fractions import Fraction as F
import json
from pathlib import Path

PARAM = json.loads(Path(__file__).with_name("parameters.json").read_text())


def ordinal(month):
    d = date.fromisoformat(month + "-01")
    if d.isoformat()[:7] != month:
        raise ValueError("expected YYYY-MM")
    return d.year * 12 + d.month - 1


def money(x):
    if type(x) not in (int, str, F) or F(x) < 0:
        raise ValueError("expected nonnegative integer or exact string")
    return F(x)


def months_count(n):
    if type(n) is not int or n <= 0:
        raise ValueError("expected positive integer months")
    return n


def pension_pct(months, version):
    """P50 ข้อ 2 หรือ P69 ข้อ 4 เลือกเวอร์ชันชัดเจน ใช้ได้เมื่อยืนยันสิทธิแล้ว"""
    p = PARAM[version]
    extra = months_count(months) - p["months"]
    if extra < 0:
        raise ValueError("below pension threshold")
    return F(p["base_pct"]) + (extra // p["step_months"]) * F(p["step_pct"])


def monthly_amount(base, pct):
    return money(base) * money(pct) / 100


def legacy_amount(mean, months, first):
    """P50 ข้อ 2,4 สำหรับช่วงที่ตรวจขั้นต่ำก่อน P69 เริ่มใช้ ไม่ปัดและไม่รวมกรณีกลับเข้าใหม่"""
    floor = PARAM["legacy"]["minimum"]
    if not ordinal(floor["start"]) <= ordinal(first) < ordinal(PARAM["new"]["start"]):
        raise ValueError("outside confirmed minimum window")
    if not money(mean):
        raise ValueError("missing positive mean")
    return max(monthly_amount(mean, pension_pct(months, "legacy")), F(floor["amount"]))


def short_grant(employee_shares):
    """P50 ข้อ 6(1) ยอดเฉพาะส่วนสงเคราะห์บุตรและชราภาพที่ยืนยันแล้ว"""
    if not 1 <= len(employee_shares) < 12:
        raise ValueError("requires separate benefit calculation")
    return sum(map(money, employee_shares))


def select_history(rows, caps, last, peer=None):
    """ทดลองใช้นโยบาย TOR หน้า 18 กับข้อมูลรายคนที่ตรวจสถานะแล้ว

    rows เป็นชุดข้อมูล ณ เวลาหนึ่ง ไม่รับข้อมูลบุคคลจริงหรือการแก้ไขแบบไม่มีคู่
    แต่ละฐานต้องผ่านการตรวจขั้นต่ำ/ประเภทมาก่อนและยังไม่ตัดเพดานรวม
    """
    ordinal(last)
    records, groups, excluded, issues = {}, defaultdict(list), {}, []
    for r in rows:
        rid, m = r["id"], r["month"]
        if rid in records:
            raise ValueError("duplicate record id")
        records[rid] = r
        ordinal(m)
    for rid, r in records.items():
        m, section, state = r["month"], r["section"], r["state"]
        if section == 40:
            excluded[rid] = "separate_40"
            continue
        if (
            section not in (33, 39)
            or m > last
            or state not in ("valid", "assessed", "duplicate")
        ):
            issues.append((rid, "scope_or_exit"))
            continue
        if state == "duplicate":
            original = records.get(r.get("duplicate_of"))
            if (
                not original
                or original["state"] not in ("valid", "assessed")
                or any(
                    original[k] != r[k] for k in ("month", "section", "payer", "base")
                )
            ):
                issues.append((rid, "unproven_duplicate"))
            else:
                excluded[rid] = "duplicate"
            continue
        if state == "assessed" and (section != 33 or not r.get("assessment_id")):
            issues.append((rid, "missing_assessment"))
            continue
        if r.get("base") is None:
            issues.append((rid, "missing_base"))
            continue
        if money(r["base"]) == 0:
            excluded[rid] = "zero"
            continue
        groups[m].append(r)
    ledger = {}
    for m, lines in sorted(groups.items()):
        keys = [
            (r["section"], r["payer"] if r["section"] == 33 else None) for r in lines
        ]
        conflicts = [r["id"] for r, key in zip(lines, keys) if keys.count(key) > 1]
        if conflicts:
            issues.extend((rid, "unresolved_same_payer") for rid in conflicts)
            continue
        if caps.get(m) is None or money(caps[m]) == 0:
            issues.append((m, "missing_cap"))
            continue
        subtotal = sum(money(r["base"]) for r in lines)
        ledger[m] = {
            "ids": sorted(r["id"] for r in lines),
            "sum": subtotal,
            "base": min(subtotal, money(caps[m])),
            "cap": money(caps[m]),
        }
    if peer is not None:
        for m in sorted(set(ledger) | set(peer)):
            if (
                m not in ledger
                or peer.get(m) is None
                or ledger[m]["base"] != money(peer[m])
            ):
                issues.append((m, "source_mismatch"))
    trace = {"excluded": excluded, "ledger": ledger, "issues": sorted(issues)}
    if issues:
        return dict(trace, status="review", months=None, window=None, mean=None)
    size = PARAM["legacy"]["window"]
    window = list(ledger)[-size:]
    mean = (
        sum(ledger[k]["base"] for k in window) / size if len(window) == size else None
    )
    return dict(trace, status="selected", months=len(ledger), window=window, mean=mean)


def care(bases, reference, caps, first, *, receiving_before=False):
    """P69 ข้อ 4,7 เฉพาะชุดฐานที่ยืนยันแล้ว ใช้เดือนก่อนเริ่มมีสิทธิ 60 เดือนปฏิทิน

    receiving_before=True สำหรับผู้รับเดิมตามข้อ 16 คง 60 เดือนก่อนเดือนเกิดสิทธิเดิม
    """
    p = PARAM["new"]
    t = ordinal(first)
    if (t < ordinal(p["start"])) != receiving_before or any(ordinal(m) >= t for m in bases):
        raise ValueError("outside first award scenario")
    prior = [f"{j // 12:04}-{j % 12 + 1:02}" for j in range(t - p["window"], t)]
    needed = set(prior) | set(bases)
    missing = sorted(
        "RE:" + m for m in needed if reference.get(m) is None or not money(reference[m])
    )
    missing += sorted(
        "cap:" + m for m in needed if caps.get(m) is None or not money(caps[m])
    )
    if missing:
        return {"status": "review", "missing": missing}
    if any(not money(b) or money(b) > money(caps[m]) for m, b in bases.items()):
        raise ValueError("supply validated monthly bases")
    rate = pension_pct(len(bases), "new")
    points = {m: money(b) / money(reference[m]) for m, b in bases.items()}
    avg = sum(points.values()) / len(points)
    system = sum(money(reference[m]) for m in prior) / len(prior)
    limit = sum(money(caps[m]) for m in prior) / len(prior)
    base = min(avg * system, limit)
    return dict(
        status="scenario",
        points=points,
        avg=avg,
        system=system,
        limit=limit,
        base=base,
        pct=rate,
        amount=max(base * rate / 100, F(p["floor"])),
    )


def transition(first, old, new, *, receiving_before):
    """P69 ข้อ 16–17 เฉพาะสองยอดที่ผ่านขั้นต่ำแต่ยังไม่ผสม"""
    policy = PARAM["new"]
    months = ordinal(first) - ordinal(policy["start"])
    if not isinstance(receiving_before, bool) or (months < 0) != receiving_before:
        raise ValueError("review prior recipient status")
    weights = policy["legacy_weight_pct"]
    weight = (
        100
        if receiving_before
        else weights[months // 12]
        if months < len(weights) * 12
        else 0
    )
    new = money(new)
    if new < F(policy["floor"]):
        raise ValueError("missing floor")
    if not weight:
        return new
    return max(new, (money(old) * weight + new * (100 - weight)) / 100)


def m40_components(option, months):
    """แยกองค์ประกอบตาม พ.ร.ฎ. 2561 ม.19–20 เฉพาะทางเลือกคงที่ ไม่มีออมเพิ่ม"""
    p = PARAM["m40_2561"]
    if option not in (2, 3):
        raise ValueError("outside supported plans")
    return (
        F(p[str(option)]) * months_count(months),
        F(p["bonus"]) if option == 3 and months >= p["bonus_after"] else F(0),
    )


def first_route(section, months, age55, exit_month, *, ordinary, active):
    """เลือกทางสำหรับผู้มีชีวิต ม.33/39 ครั้งแรก ตาม ม.77 ทวิ

    ผู้เรียกต้องยืนยันงวด วันครบอายุและสถานะ ณ วันพิจารณาแล้ว
    คืนเดือนเกิดสิทธิบำนาญตามเงื่อนไข ไม่ตัดสินการอนุมัติหรือวันโอนเงินจริง
    """
    if (
        section not in (33, 39)
        or ordinary is not True
        or type(active) is not bool
        or type(months) is not int
        or months <= 0
        or (active and exit_month)
    ):
        return "review", None
    if active:
        return "active", None
    if not exit_month or not age55:
        return "review", None
    t = max(ordinal(age55), ordinal(exit_month))
    if months < PARAM["legacy"]["months"]:
        return "grant_review", None
    t += 1
    return "pension_candidate", f"{t // 12:04}-{t % 12 + 1:02}"


def grant_supplement(month, base, *, clause, known_at):
    """เฉพาะส่วนเพิ่มงวด ม.33 ที่ยืนยันว่าเข้า P50 ข้อ 6(2) และได้ส่งจริงแล้ว"""
    ordinal(month)
    at = date.fromisoformat(known_at)
    rates = [p for p in PARAM["grant_supplements"] if p["start"] <= month <= p["end"]]
    if clause != "P50.6(2)" or not rates or base is None or not money(base):
        return {"status": "review", "amount": None}
    if len(rates) != 1 or date.fromisoformat(rates[0]["published"]) > at:
        return {"status": "review", "amount": None}
    return dict(
        status="component", amount=monthly_amount(base, rates[0]["pct"]), rule=rates[0]
    )
