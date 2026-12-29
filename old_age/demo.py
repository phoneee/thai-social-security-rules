"""ประวัติสังเคราะห์เพื่อสาธิตการเทียบรายการสองชุด ไม่มีข้อมูลบุคคลจริง"""

from .checkpoints import first_route, select_history


def compare(before, after, caps, *, age55, exit_month):
    """เฉพาะ ม.33 ปกติ สิ้นสภาพแล้ว นำเข้า 2 snapshot ซึ่งผู้เรียกตรวจความครบแล้ว"""
    if any(r["section"] != 33 for r in before + after):
        raise ValueError("demo only supports section 33")
    a, b = (select_history(rows, caps, exit_month) for rows in (before, after))
    if any(r["status"] != "selected" for r in (a, b)):
        return dict(status="review", before=a["issues"], after=b["issues"])
    x, y = a["ledger"], b["ledger"]

    def route(result):
        return first_route(
            33, result["months"], age55, exit_month, ordinary=True, active=False
        )

    return dict(
        status="synthetic",
        added=sorted(y.keys() - x.keys()),
        removed=sorted(x.keys() - y.keys()),
        changed=sorted(m for m in x.keys() & y.keys() if x[m] != y[m]),
        counts=[len(x), len(y)],
        routes=[route(a), route(b)],
    )


def example():
    months = [f"{2010 + i // 12}-{1 + i % 12:02}" for i in range(181)]
    caps = dict.fromkeys(months, 15000)
    rows = [
        dict(id="R" + m, month=m, section=33, state="valid", payer="X", base=12000)
        for m in months
    ]
    before = [r for i, r in enumerate(rows) if i not in (3, 4, 5)]
    # เหตุการณ์ A เพิ่ม 3 งวด เหตุการณ์ B เพิ่ม 4 และเอาออก 1 งวด
    extra = dict(rows[-1], id="R2025-02", month="2025-02")
    caps["2025-02"] = 15000
    return [
        compare(before, current, caps, age55="2025-04", exit_month="2025-02")
        for current in (rows, rows[1:] + [extra])
    ]


if __name__ == "__main__":
    import json

    print(json.dumps(example(), ensure_ascii=False, indent=2))
