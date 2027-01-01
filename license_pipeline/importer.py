"""Clean the weekly list and keep only people who are new to the tracker."""
import csv

COLUMNS = ["first_name", "last_name", "city", "zip", "exam_type"]


def clean(value):
    """Trim a cell. The real source padded values with NUL bytes, which survive
    strip() and silently break every comparison."""
    return (value or "").replace("\x00", "").strip()


def norm(value):
    return clean(value).upper()


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"List is missing expected columns: {missing}")
        return [{c: clean(row[c]) for c in COLUMNS} for row in reader]


def in_scope(rows, cities, exam_type="Salesperson"):
    wanted = {norm(c) for c in cities}
    return [r for r in rows
            if norm(r["exam_type"]) == norm(exam_type) and norm(r["city"]) in wanted]


def person_key(row):
    """Same name at a different ZIP is treated as a different person."""
    return norm(row["last_name"]), norm(row["first_name"]), norm(row["zip"])


def only_new(rows, existing):
    """Drop people already tracked, and repeats within this week's list."""
    seen = {person_key(r) for r in existing}
    fresh = []
    for row in rows:
        key = person_key(row)
        if key not in seen:
            seen.add(key)
            fresh.append(row)
    return fresh
