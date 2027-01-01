"""Run the pipeline on the made-up demo data: python -m license_pipeline.run"""
import argparse
import datetime
import logging
from pathlib import Path

from . import importer, mail, registry, tracker

log = logging.getLogger("license_pipeline")
DEMO = Path(__file__).parents[1] / "demo"
CITIES = ["Riverton", "Lakeside", "Fairview"]


class LocalRegistry:
    """Serves saved pages in place of a live registry website."""

    def __init__(self, folder):
        self.folder = Path(folder)

    def search(self, last_name):
        page = self.folder / f"search_{last_name.lower()}.html"
        return page.read_text(encoding="utf-8") if page.exists() else ""

    def detail(self, license_id):
        return (self.folder / f"detail_{license_id}.html").read_text(encoding="utf-8")


def check(row, source):
    """Result fields for one person. Anything uncertain goes to a human."""
    candidates = registry.parse_search(source.search(row["last_name"]))
    match, reason = registry.pick_candidate(candidates, row["first_name"], row["city"])
    if match is None:
        return {"result": "Review", "broker": "", "reason": reason}
    detail = registry.parse_detail(source.detail(match["license_id"]))
    if detail["status"] != "LICENSED":
        return {"result": "Review", "broker": "",
                "reason": f"license status is {detail['status'] or 'unknown'}"}
    return {"result": "Yes" if detail["broker"] else "No",
            "broker": detail["broker"], "reason": ""}


def run(list_path, tracker_path, source, today, cities=CITIES):
    """Import new people, check unresolved ones and return the summary email."""
    rows = tracker.read(tracker_path)
    listed = importer.in_scope(importer.load(list_path), cities)
    fresh = importer.only_new(listed, rows)
    rows += [{**r, "added": today} for r in fresh]
    log.info("In scope: %d. New: %d. Repeats skipped: %d.",
             len(listed), len(fresh), len(listed) - len(fresh))

    checked = []
    for number, row in enumerate(rows, 1):
        if tracker.needs_check(row):
            row.update(check(row, source))
            checked.append(row)
            # Row numbers only: names never go in the log.
            log.info("Row %d: %s", number, row["result"])
    tracker.write(tracker_path, rows)

    counts = {k: sum(r["result"] == k for r in checked) for k in ("Yes", "No", "Review")}
    lines = [f"New people: {len(fresh)}", f"Checked: {len(checked)}",
             "With a broker: {Yes}. Without: {No}. Needs review: {Review}.".format(**counts)]
    lines += [f"  Review: {r['first_name']} {r['last_name']} ({r['reason']})"
              for r in checked if r["result"] == "Review"]
    return mail.build(f"Weekly license import ({today})", "\n".join(lines),
                      "team@example.com", test_recipient="tester@example.com")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", type=Path, default=DEMO / "weekly_list.csv")
    ap.add_argument("--registry", type=Path, default=DEMO / "registry")
    ap.add_argument("--tracker", type=Path, default=Path("output/tracker.csv"))
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    message = run(args.list, args.tracker, LocalRegistry(args.registry),
                  datetime.date.today().isoformat())
    print(f"\nTo: {message['To']}\nSubject: {message['Subject']}\n\n{message.get_content()}")


if __name__ == "__main__":
    main()
