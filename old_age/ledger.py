"""สอบทานงวดชราภาพ ม.33/39 ต่อคน เมื่อทราบช่วงทะเบียนและงวดค่าจ้างแล้ว

ใช้ select_history เป็นจุดเดียวสำหรับตัดซ้ำ รวมฐาน จำกัดเพดาน และเลือก 60 งวด
การเปลี่ยนรายการย้อนหลังต้องมีรหัสใหม่ และอ้างถึงรายการเดิมที่ถูกแทน
"""

import csv
from collections import defaultdict
from datetime import date
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from .checkpoints import money, ordinal, select_history, PARAM

ROOT = Path(__file__).resolve().parents[1]
VERSION = "s33-s39-audit-1"
THRESHOLD = PARAM["legacy"]["months"]


@lru_cache(maxsize=1)
def calendar():
    with (ROOT / "outputs/monthly.csv").open(encoding="utf-8-sig") as f:
        return {row["month"]: row for row in csv.DictReader(f)}


def months(start, end):
    lo, hi = ordinal(start), ordinal(end)
    if hi < lo:
        raise ValueError("reversed period")
    return [f"{i // 12:04}-{1 + i % 12:02}" for i in range(lo, hi + 1)]


def _day(d):
    if not isinstance(d, str) or date.fromisoformat(d).isoformat() != d:
        raise ValueError("expected YYYY-MM-DD")
    return d


def _ref(x):
    return isinstance(x, str) and bool(x.strip())


def _slot(r):
    return r["month"], r["section"], r["payer"]


def _snapshot(events, as_of):
    """อ่านเฉพาะรุ่นที่ทราบในวันนั้น ไม่ให้การแก้ภายหลังเปลี่ยนผลเดิม"""
    visible, replaced = {}, {}
    for e in events:
        if _day(e["recorded"]) > as_of:
            continue
        rid = e["id"]
        if not _ref(rid) or not _ref(e["payer"]) or not _ref(e["state"]):
            raise ValueError("missing event key, state or payer")
        if type(e["section"]) is not int:
            raise ValueError("section must be an integer")
        ordinal(e["month"])
        if rid in visible and visible[rid] != e:
            raise ValueError(f"conflicting versions of {rid}")
        visible[rid] = e
    for rid, e in sorted(visible.items()):
        parent = e.get("supersedes")
        if parent is None and e["state"] != "void":
            continue
        if parent not in visible or parent in replaced or not _ref(e.get("proof")):
            raise ValueError(f"missing, branched or undocumented correction at {rid}")
        prev = visible[parent]
        if prev["recorded"] >= e["recorded"] or _slot(prev) != _slot(e):
            raise ValueError(f"invalid time or changed slot at {rid}")
        replaced[parent] = rid
    return [e for rid, e in sorted(visible.items()) if rid not in replaced], replaced


def _expected(periods, as_of):
    slots = set()
    self_months = set()
    for p in periods:
        if (
            type(p["section"]) is not int
            or p["section"] not in (33, 39)
            or not _ref(p.get("proof"))
            or not _ref(p.get("payer"))
        ):
            raise ValueError("require verified 33/39 membership and payer")
        if p["end"] > as_of[:7]:
            raise ValueError("membership extract extends beyond as_of")
        for m in months(p["start"], p["end"]):
            slot = (m, p["section"], p["payer"])
            if slot in slots:
                raise ValueError(f"overlapping period for {slot}")
            if p["section"] == 39:
                if m in self_months:
                    raise ValueError("multiple section 39 memberships in one month")
                self_months.add(m)
            slots.add(slot)
    if not slots:
        raise ValueError("membership extract required")
    return slots


def _check_39(slots, paid, gaps, problem):
    """ม.41(4)(5) เตือนให้ทวนทะเบียนและวันสิ้นสภาพ ไม่อนุมานการขาดจากแถวที่หาย"""
    history = []
    for m in sorted({m for m, s, _ in slots if s == 39}):
        if history and ordinal(m) != ordinal(history[-1]) + 1:
            history = []
        history.append(m)
        if len(history) >= 3 and set(history[-3:]) <= gaps:
            problem(history[-3], "s39_three_unpaid", m)
        if len(history) >= 12:
            window = set(history[-12:])
            if window <= paid | gaps and len(window & paid) < 9:
                problem(m, "s39_under_nine", history[-12])


def audit(case, as_of, *, peer=None):
    """ตรวจหนึ่งบุคคลหนึ่งชุดทะเบียนที่ตรึงไว้ ณ สองวันได้

    peer คือฐานบำนาญรายเดือนที่จำกัดเพดานแล้วของอีกระบบ ณ วันเดียวกัน
    observed_count มีไว้ไล่ข้อมูล เฉพาะ count ที่ไม่เป็น null จึงใช้ตรวจเกณฑ์ต่อได้
    """
    _day(as_of)
    if not _ref(case["subject"]):
        raise ValueError("use a synthetic subject key")
    if peer is not None and not isinstance(peer, dict):
        raise ValueError("peer must map month to base")
    for group in ("events", "periods"):
        if not isinstance(case[group], list) or any(
            not isinstance(row, dict)
            or row.get("subject", case["subject"]) != case["subject"]
            for row in case[group]
        ):
            raise ValueError("expected one subject per ledger")
    active, replaced = _snapshot(case["events"], as_of)
    slots = _expected(case["periods"], as_of)
    rules = calendar()
    entries = defaultdict(list)
    issues = []
    excluded = {}
    seen = set()
    gaps = set()
    rows = []
    caps = {}
    by_id = {r["id"]: r for r in active}

    def problem(m, code, ref):
        issues.append({"month": m, "code": code, "ref": ref})

    if case.get("full_history") is not True:
        problem(None, "incomplete_scope", case["subject"])
    for e in active:
        rid = e["id"]
        m, s, payer = _slot(e)
        state = e["state"]
        entries[m].append(e)
        if s == 40:
            excluded[rid] = "separate_40"
            continue
        if state == "void":
            excluded[rid] = "void"
            continue
        if (m, s, payer) not in slots:
            problem(m, "outside_membership", rid)
            continue
        seen.add((m, s, payer))
        if e["recorded"][:7] < m:
            problem(m, "early_record", rid)
            continue
        if not _ref(e.get("proof")):
            problem(m, "missing_evidence", rid)
            continue
        if m <= "1998-12" or m not in rules:
            problem(m, "outside_calendar", rid)
            continue
        limits = rules[m]
        caps[m] = limits["cap_thb"]
        base = e.get("base")
        if state == "gap39" and s == 39 and base is None:
            # ใช้วันครบกำหนดจริงหลังขยายเวลาและหลักฐานตรวจไม่พบการชำระ
            if (
                not e.get("due")
                or _day(e["due"]) >= as_of
                or e["due"][:7] <= m
                or e["recorded"] <= e["due"]
            ):
                problem(m, "check_due_date", rid)
            else:
                gaps.add(m)
                excluded[rid] = "confirmed_gap39"
            continue
        if state not in {"paid", "assessed", "zero", "duplicate"}:
            problem(m, "unverified_state", rid)
            continue
        if base is None:
            problem(m, "missing_base", rid)
            continue
        b = money(base)
        if (b * 100).denominator != 1:
            raise ValueError("base must be in baht to at most two decimals")
        if state == "zero" and s == 33 and b == 0:
            excluded[rid] = "zero"
            continue
        if not b or state == "zero":
            problem(m, "unverified_zero", rid)
            continue
        if s == 39 and b != 4800:
            problem(m, "check_s39_base", rid)
            continue
        if s == 33 and b < money(limits["min_thb"]):
            problem(m, "base_below_min", rid)
            continue
        if state == "assessed" and (
            s != 33
            or not _ref(e.get("wage_report"))
            or not _ref(e.get("assessment_id"))
        ):
            problem(m, "missing_debt_evidence", rid)
            continue
        rows.append(dict(e, base=b, state="valid" if state == "paid" else state))
    for m, s, payer in sorted(slots - seen):
        problem(m, "missing_record", f"{s}/{payer}")
    # ศูนย์หรือขาดชำระขัดกับแถวที่ยืนยันในเดือนและแหล่งเดียวกัน
    positives = {_slot(e) for e in rows}
    zero_slots = set()
    for rid, why in excluded.items():
        if why in ("zero", "confirmed_gap39"):
            key = _slot(by_id[rid])
            if key in positives or key in zero_slots:
                problem(key[0], "conflicting_state", rid)
            zero_slots.add(key)
    result = select_history(rows, caps, max(m for m, s, p in slots))
    ledger = result["ledger"]
    excluded.update(result["excluded"])
    for ref, code in result["issues"]:
        problem(ref if code == "missing_cap" else by_id[ref]["month"], code, ref)
    paid39 = {
        m for m, v in ledger.items() if any(by_id[i]["section"] == 39 for i in v["ids"])
    }
    _check_39(slots, paid39, gaps, problem)
    # กลับเข้า ม.33 แล้วแต่ยังมี ม.39 ต่อเนื่อง ต้องตรวจเหตุเข้าหรือออกใหม่
    both = {m for m, s, _ in slots if s == 39} & {m for m, s, _ in slots if s == 33}
    for m in sorted(both):
        if any(
            p["section"] == 39 and p["start"] < m < p["end"] for p in case["periods"]
        ) or any(ordinal(m) - ordinal(other) == 1 for other in both):
            problem(m, "overlap_status", "33/39")
    if peer is not None:
        for m in sorted(peer.keys() | ledger.keys()):
            ordinal(m)
            if (
                m not in ledger
                or peer.get(m) is None
                or ledger[m]["base"] != money(peer[m])
            ):
                problem(m, "source_mismatch", "peer")
    issues.sort(key=lambda x: (x["month"] or "", x["code"], x["ref"]))
    conflicts = {x["month"] for x in issues}
    window = None if issues else result["window"]
    trace = {}
    for m in sorted(set(entries) | {m for m, s, p in slots} | set(peer or {})):
        item = ledger.get(m)
        trace[m] = dict(
            decision="review" if m in conflicts else "count" if item else "exclude",
            rows=[
                dict(
                    e,
                    reason=excluded.get(e["id"])
                    or ("credit" if item and e["id"] in item["ids"] else "review"),
                )
                for e in entries[m]
            ],
            subtotal=item["sum"] if item else None,
            base=item["base"] if item else None,
            ceiling=item["cap"] if item else None,
            cap_ref=rules.get(m, {}).get("base_ref"),
            peer=None if peer is None else peer.get(m),
            in_last_60=None if window is None else m in window,
        )
    count = None if issues else len(ledger)
    return dict(
        subject=case["subject"],
        as_of=as_of,
        version=VERSION,
        periods=case["periods"],
        status="review" if issues else "checked",
        observed_count=len(ledger),
        count=count,
        meets_180=None if issues else count >= THRESHOLD,
        month_180=list(ledger)[THRESHOLD - 1] if count and count >= THRESHOLD else None,
        window=window,
        mean=None if issues else result["mean"],
        peer_checked=peer is not None,
        issues=issues,
        replaced=replaced,
        trace=trace,
    )


def compare(before, after):
    """เทียบงวดที่พบบนข้อมูลสองรุ่น การข้ามเกณฑ์จะแสดงเมื่อทั้งสองรุ่นตรวจผ่าน"""
    if before["subject"] != after["subject"] or before["as_of"] > after["as_of"]:
        raise ValueError("require same subject and ordered snapshots")
    a, b = before["trace"], after["trace"]

    def counted(t):
        return {m for m, item in t.items() if item["base"] is not None}

    left, right = counted(a), counted(b)

    def content(t, m):
        return {
            k: v for k, v in t.get(m, {}).items() if k not in ("in_last_60", "peer")
        }

    ok = before["count"] is not None and after["count"] is not None
    return dict(
        observed_counts=[len(left), len(right)],
        added=sorted(right - left),
        removed=sorted(left - right),
        changed=[m for m in sorted(left & right) if a[m]["base"] != b[m]["base"]],
        touched=[
            m for m in sorted(a.keys() | b.keys()) if content(a, m) != content(b, m)
        ],
        net=len(right) - len(left) if ok else None,
        crossed_180=(before["meets_180"] != after["meets_180"]) if ok else None,
        window_added=sorted(set(after["window"]) - set(before["window"]))
        if ok
        else None,
        window_removed=sorted(set(before["window"]) - set(after["window"]))
        if ok
        else None,
    )


def exact(value):
    """JSON ใช้เศษส่วนแบบสตริงสำหรับผลหารที่ไม่ลงตัว"""
    if isinstance(value, Fraction):
        return str(value)
    raise TypeError(type(value).__name__)
