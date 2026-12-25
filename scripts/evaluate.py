"""Measure how many planted bugs the reviewer catches.

Run from the project folder: python scripts/evaluate.py
Each case uses one API call.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.reviewer import review_code  # noqa: E402

# (name, code, line number that contains the bug)
CASES = [
    ("Divide by zero", "def average(nums):\n    return sum(nums) / len(nums)", 2),
    ("SQL injection", "def find(db, name):\n    db.execute(\"SELECT * FROM users WHERE name='\" + name + \"'\")", 2),
    ("Hardcoded password", "def login(pw):\n    return pw == 'admin123'", 2),
    ("Off-by-one", "def show(items):\n    for i in range(len(items) + 1):\n        print(items[i])", 2),
    ("Mutable default", "def add(item, bag=[]):\n    bag.append(item)\n    return bag", 1),
    ("Command injection", "import os\ndef ping(host):\n    os.system('ping ' + host)", 3),
    ("Unsafe eval", "def calc():\n    return eval(input('Sum: '))", 2),
    ("File never closed", "def read(path):\n    f = open(path)\n    return f.read()", 2),
    ("Errors hidden", "def save(db, row):\n    try:\n        db.insert(row)\n    except:\n        pass", 4),
    ("Wrong comparison", "def is_adult(age):\n    return age > 18  # 18 counts as adult", 2),
]


def main() -> None:
    caught = tested = 0
    for name, code, bug_line in CASES:
        try:
            issues = review_code(code, "python")["issues"]
        except RuntimeError as error:
            print(f"SKIPPED  {name}: {error}")
            continue
        # A catch means an issue was reported on or next to the bug's line.
        found = any(
            str(i.get("line", "")).isdigit() and abs(int(i["line"]) - bug_line) <= 1
            for i in issues)
        tested += 1
        caught += found
        print(f"{'CAUGHT ' if found else 'MISSED '}  {name}")
        for issue in issues:
            print(f"           line {issue.get('line')}: {issue.get('problem')}")
    print(f"\nCaught {caught} of {tested} planted bugs ({len(CASES) - tested} skipped).")


if __name__ == "__main__":
    main()
