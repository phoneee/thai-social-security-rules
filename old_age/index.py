"""ค้นชื่อเรื่องจาก metadata รายเดือนของ Open Law Data Thailand ทีละบรรทัด"""

from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

FIELDS = [
    "id",
    "publishDate",
    "bookNo",
    "section",
    "category",
    "pageNo",
    "pdf_file",
    "source_url",
    "topic",
    "review_status",
    "doctitle",
]


def topic(t):
    if t.startswith("พระราชบัญญัติประกันสังคม"):
        return "act"
    if t.startswith("พระราชกฤษฎีกา") and (
        ("สมัคร" in t and "ประกันตน" in t) or "ผู้ประกันตนซึ่งมิใช่ลูกจ้าง" in t
    ):
        return "section40"
    if "ชราภาพ" not in t or not t.startswith(
        (
            "พระราชบัญญัติ",
            "พระราชกฤษฎีกา",
            "กฎกระทรวง",
            "ประกาศสำนักงานประกันสังคม",
            "ระเบียบสำนักงานประกันสังคม",
        )
    ):
        return None
    if "ตอบแทน" in t:
        return "returns"
    if "ยกเลิกบำนาญ" in t or "กองทุนการออมแห่งชาติ" in t:
        return "transfer_refund"
    if "เป็นการเฉพาะ" in t:
        return "grant_adjustment"
    if "อัตราเงินสมทบ" in t or "จัดเก็บ" in t:
        return "collection"
    return "old_age"


def extract(folder):
    records, seen = [], set()
    digest = sha256()
    for n in range(1990 * 12 + 8, 2027 * 12):
        month = f"{n // 12}-{n % 12 + 1:02}"
        candidates = [
            folder / f"ssm{month}",
            folder / f"{month}.jsonl",
            folder / month[:4] / f"{month}.jsonl",
        ]
        p = next((p for p in candidates if p.is_file()), None)
        if p is None or not p.stat().st_size:
            raise FileNotFoundError(month)
        content = p.read_bytes()
        digest.update(content)
        for line in content.decode("utf-8-sig").splitlines():
            if (
                "ชราภาพ" not in line
                and "ประกันตน" not in line
                and "ประกันสังคม" not in line
                and "สมัคร" not in line
            ):
                continue
            record = json.loads(line)
            tag = topic(record["doctitle"])
            if not tag or record["is_test"]:
                continue
            key = record["id"] or record["pdf_file"]
            if not key or key in seen:
                raise ValueError(record["id"])
            seen.add(key)
            records.append(dict(record, topic=tag, review_status="title_only"))
    return sorted(
        records, key=lambda r: (r["publishDate"], r["id"] or r["pdf_file"])
    ), digest.hexdigest()


if __name__ == "__main__":
    rows, fingerprint = extract(Path(sys.argv[1]))
    with (
        Path(__file__)
        .with_name("gazette.csv")
        .open("w", encoding="utf8", newline="") as out
    ):
        writer = csv.DictWriter(out, FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), Counter(x["topic"] for x in rows))
    print("sha256 (concatenated monthly inputs)", fingerprint)
