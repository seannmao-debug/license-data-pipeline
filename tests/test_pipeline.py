import logging
from pathlib import Path

import pytest

from license_pipeline import importer, mail, registry, run, tracker

DEMO = Path(__file__).parents[1] / "demo"


def person(first="Ana", last="Example", zip_code="00001"):
    return {"first_name": first, "last_name": last, "city": "Riverton",
            "zip": zip_code, "exam_type": "Salesperson"}


def candidate(name, city="RIVERTON", license_id="1"):
    return {"license_id": license_id, "name": name, "city": city}


def demo(tmp_path):
    path = tmp_path / "tracker.csv"
    message = run.run(DEMO / "weekly_list.csv", path, run.LocalRegistry(DEMO / "registry"),
                      "2027-01-04")
    return path, message


def test_null_padding_is_removed_before_filtering():
    row = {**person(), "city": importer.clean("Riverton\x00")}
    assert importer.in_scope([row], ["riverton"]) == [row]


def test_missing_column_stops_the_import(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("first_name,last_name\nAna,Example\n")
    with pytest.raises(ValueError, match="zip"):
        importer.load(bad)


def test_dedupe_uses_name_and_zip():
    rows = [person(), person("ANA "), person(zip_code="00002")]
    assert importer.only_new(rows, []) == [rows[0], rows[2]]
    assert importer.only_new(rows[:1], [person()]) == []


@pytest.mark.parametrize("candidates, reason", [
    ([], "not in the registry yet"),
    ([candidate("EXAMPLE, ANABEL")], "no exact first-name match"),
    ([candidate("EXAMPLE, ANA", "FARAWAY")], "name matches, but the city differs"),
    ([candidate("EXAMPLE, ANA"), candidate("EXAMPLE, ANA", license_id="2")],
     "2 matches in the same city"),
])
def test_uncertain_matches_are_rejected_with_a_reason(candidates, reason):
    assert registry.pick_candidate(candidates, "Ana", "Riverton") == (None, reason)


def test_exact_local_match_survives_prefix_noise():
    found = [candidate("EXAMPLE, ANABEL"), candidate("EXAMPLE, ANA", license_id="2")]
    assert registry.pick_candidate(found, "Ana", "riverton") == (found[1], None)


def test_punctuation_in_names_is_ignored():
    found = [candidate("SAMPLE, MARYJO")]
    assert registry.pick_candidate(found, "Mary-Jo", "Riverton") == (found[0], None)


def test_blank_first_name_never_matches():
    assert registry.pick_candidate([candidate("EXAMPLE")], "", "Riverton")[0] is None


def test_broker_name_stops_at_the_next_label():
    page = (DEMO / "registry/detail_10000001.html").read_text()
    assert registry.parse_detail(page) == {"status": "LICENSED", "broker": "Demo Realty & Co"}


def test_demo_results(tmp_path):
    path, message = demo(tmp_path)
    assert {r["last_name"]: r["result"] for r in tracker.read(path)} == {
        "Example": "Yes", "Sample": "No", "Placeholder": "Review",
        "Testcase": "Review", "Fictional": "Review"}
    assert "New people: 5" in message.get_content()


def test_second_run_adds_nobody_and_rechecks_only_review_rows(tmp_path):
    demo(tmp_path)
    path, message = demo(tmp_path)
    assert len(tracker.read(path)) == 5
    assert "New people: 0\nChecked: 3" in message.get_content()


def test_logs_never_contain_names(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    path, _ = demo(tmp_path)
    assert caplog.text
    for row in tracker.read(path):
        assert row["first_name"] not in caplog.text and row["last_name"] not in caplog.text


def test_mail_is_redirected_unless_live():
    options = {"test_recipient": "tester@example.com"}
    test = mail.build("Hi", "Body", "real@example.com", **options)
    assert (test["To"], test["Subject"]) == ("tester@example.com", "[TEST] Hi")
    assert mail.build("Hi", "Body", "real@example.com", live="false", **options)["To"] == "tester@example.com"
    assert mail.build("Hi", "Body", "real@example.com", live=True, **options)["To"] == "real@example.com"
