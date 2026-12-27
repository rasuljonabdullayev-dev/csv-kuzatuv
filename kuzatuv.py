"""CSV Kuzatuv — CSV faylni o‘zgartirmasdan sifatini tekshirish.

python kuzatuv.py --demo
python kuzatuv.py data.csv
python kuzatuv.py data.csv --delimiter ";"
python kuzatuv.py --test

Bo‘sh joylar chetlardan olib tashlanadi. Takrorlar birinchi nusxadan
keyin sanaladi. Sonli ustunlar uchun kasr ajratgichi nuqta.
"""

import argparse
import csv
import io
from decimal import Decimal, InvalidOperation
from pathlib import Path

DEMO = """shahar,harorat,namlik
Toshkent,23.4,45
Namangan,21.2,
Toshkent,23.4,45
Samarqand,,57
"""


def inspect_csv(stream, delimiter=","):
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    headers = [name.strip() for name in next(reader, [])]
    if not headers or not all(headers):
        raise ValueError("Ustun nomi bo‘sh yoki fayl bo‘sh.")
    seen = set()
    total = duplicates = 0
    columns = [dict(name=name, missing=0, low=None, high=None, numeric=True)
               for name in headers]
    for raw in reader:
        if not raw:
            continue
        if len(raw) != len(headers):
            raise ValueError(f"{reader.line_num}-qatorda {len(raw)} ta qiymat bor, "
                             f"{len(headers)} ta kutilgan.")
        row = tuple(cell.strip() for cell in raw)
        total += 1
        if row in seen:
            duplicates += 1
        seen.add(row)
        for stat, value in zip(columns, row):
            if not value:
                stat["missing"] += 1
                continue
            if not stat["numeric"]:
                continue
            try:
                num = Decimal(value)
            except InvalidOperation:
                stat["numeric"] = False
                continue
            if not num.is_finite():
                stat["numeric"] = False
                continue
            if stat["low"] is None or num < stat["low"]:
                stat["low"] = num
            if stat["high"] is None or num > stat["high"]:
                stat["high"] = num
    return total, duplicates, columns


def report(total, duplicates, columns):
    print(f"Qatorlar: {total} | Ustunlar: {len(columns)} | Takrorlar: {duplicates}")
    for i, stat in enumerate(columns, 1):
        missing = stat["missing"]
        percent = missing / total if total else 0
        line = f"{i}. {stat['name']} — bo‘sh: {missing} ({percent:.1%})"
        if stat["numeric"] and stat["low"] is not None:
            line += f" | min: {stat['low']} | max: {stat['high']}"
        print(line)


def test():
    total, duplicates, stats = inspect_csv(io.StringIO(DEMO))
    assert (total, duplicates) == (4, 1)
    assert stats[1]["low"] == Decimal("21.2")
    assert stats[2]["missing"] == 1 and stats[2]["high"] == 57
    assert not stats[0]["numeric"]
    assert inspect_csv(io.StringIO('a;b\n"x;y";1\n'), ";")[0] == 1
    assert inspect_csv(io.StringIO("name\n"))[0] == 0
    try:
        inspect_csv(io.StringIO("a,b\n1\n"))
    except ValueError:
        pass
    else:
        raise AssertionError("Malformed row accepted")
    print("OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("file", type=Path, nargs="?")
    modes.add_argument("--demo", action="store_true")
    modes.add_argument("--test", action="store_true")
    parser.add_argument("--delimiter", default=",", help="Ustun ajratgichi")
    args = parser.parse_args()
    if args.test:
        return test()
    if args.demo:
        return report(*inspect_csv(io.StringIO(DEMO)))
    if len(args.delimiter) != 1:
        parser.error("Ajratgich bitta belgi bo‘lsin.")
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as stream:
            report(*inspect_csv(stream, args.delimiter))
    except (OSError, csv.Error, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
