"""ตรวจบัญชีงวดที่ใช้รหัสสมมุติในเครื่องเท่านั้น"""

import argparse
import json
from pathlib import Path

from .ledger import exact
from .scenarios import AFTER, BEFORE, SCENARIOS, replay, run, sample


def _unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate key {k}")
        obj[k] = v
    return obj


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group()
    source.add_argument("--input", type=Path, help="หนึ่งไฟล์ JSON ต่อหนึ่งคน")
    source.add_argument("--example", choices=SCENARIOS)
    p.add_argument("--export", action="store_true", help="พิมพ์อินพุตจำลอง")
    p.add_argument("--as-of", help="วันที่บันทึกล่าสุดที่นำมาพิจารณา YYYY-MM-DD")
    p.add_argument("--before", help="เทียบกับข้อมูล ณ สิ้นวันนี้ YYYY-MM-DD")
    p.add_argument("--summary", action="store_true", help="ไม่แสดงรายการรายงวด")
    args = p.parse_args()
    if args.input and (args.export or not args.as_of):
        p.error("--input requires --as-of and cannot be combined with --export")
    try:
        if args.input:
            case = json.loads(
                args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique
            )
        else:
            case = sample(args.example or "assessed")
        if args.export:
            out = case
            reports = []
        elif args.before or not args.as_of:
            out = run(case, args.before or BEFORE, args.as_of or AFTER)
            reports = [out["before"], out["after"]]
        else:
            out = replay(case, args.as_of)
            reports = [out]
        if args.summary:
            for report in reports:
                for key in ("trace", "replaced", "window"):
                    del report[key]
        print(
            json.dumps(
                out, default=exact, ensure_ascii=False, indent=2, allow_nan=False
            )
        )
        return 1 if any(x["status"] == "review" for x in reports) else 0
    except (
        KeyError,
        ValueError,
        TypeError,
        OSError,
        AttributeError,
        ZeroDivisionError,
    ) as error:
        p.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
