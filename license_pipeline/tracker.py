"""A CSV tracker. Writes go to a temporary file first, so a crash cannot leave
a half-written tracker behind."""
import csv
import os
from pathlib import Path

from .importer import COLUMNS

FIELDS = COLUMNS + ["added", "result", "broker", "reason"]


def read(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    with open(temp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, FIELDS, restval="")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def needs_check(row):
    """Yes and No are final. Blank and Review rows are tried again each run."""
    return row.get("result", "") in ("", "Review")
