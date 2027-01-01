"""Parse registry pages and decide whether a result is really our person."""
import html
import re

from .importer import clean, norm

_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.I | re.S)
_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_ID = re.compile(r"license_id=(\d+)", re.I)
_LABELS = "License ID|Name|City|License Status|Responsible Broker|Comment"


def _text(fragment):
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", fragment))).strip()


def parse_search(page):
    """[{license_id, name, city}, ...] from a search results page."""
    found = []
    for row in _ROW.findall(page):
        license_id = _ID.search(row)
        cells = [_text(c) for c in _CELL.findall(row)]
        if license_id and len(cells) >= 3:
            found.append({"license_id": license_id.group(1),
                          "name": cells[1], "city": cells[2]})
    return found


def parse_detail(page):
    """{status, broker} from a license detail page. Broker is '' if there is none."""
    text = _text(page)

    def field(label):
        match = re.search(rf"{label}\s*:\s*(.*?)\s*(?=(?:{_LABELS})\s*:|$)", text, re.I)
        return match.group(1) if match else ""

    broker = field("Responsible Broker")
    return {"status": field("License Status").upper(),
            "broker": "" if norm(broker) == "NONE" else broker}


def name_key(value):
    """Ignore hyphens, periods, apostrophes, case and extra spaces."""
    return re.sub(r"\s+", " ", re.sub(r"[-.']", "", norm(value))).strip()


def pick_candidate(candidates, first_name, city):
    """Return (match, None), or (None, reason) when no single match is certain.

    Registry searches match name prefixes, so "Ana" also returns "Anabel". The
    first name must match exactly, and the city must match too: one person with
    the same name in another city is the most likely false positive.
    """
    first_word = clean(first_name).split()[:1]
    keys = {name_key(first_name), name_key(first_word[0] if first_word else "")} - {""}
    exact = [c for c in candidates if name_key(c["name"].partition(",")[2]) in keys]
    local = [c for c in exact if norm(c["city"]) == norm(city)]
    if len(local) == 1:
        return local[0], None
    if not candidates:
        return None, "not in the registry yet"
    if not exact:
        return None, "no exact first-name match"
    if not local:
        return None, "name matches, but the city differs"
    return None, f"{len(local)} matches in the same city"
