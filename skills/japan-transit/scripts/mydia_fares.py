"""Read Mydia seat choices and reconcile fare groups within a single itinerary."""
import json
import re

from mydia_form import SEAT_CODES
from transit_source import changed, text_key


def read_amounts(text):
    yen = r"([0-9]{1,3}(?:,[0-9]{3}){0,2})円"
    match = re.fullmatch(yen + "(?:こども" + yen + ")?", text_key(text))
    if not match:
        raise ValueError
    return int(match[1].replace(",", "")), int(match[2].replace(",", "")) if match[2] else None


def seat_kind(label):
    name = text_key(label or "")
    if re.fullmatch(r"グランクラス(?:\([^()]+\))?", name):
        return "gran-class"
    return {"自由席": "non-reserved", "普通車自由席": "non-reserved",
            "指定席": "reserved", "普通車指定席": "reserved",
            "グリーン席": "green", "グリーン車指定席": "green"}.get(name)


def matches(label, preference):
    actual = seat_kind(label)
    return actual == preference if actual else None


def seat_fields(service, label, data, preference):
    rows = data.get("seat", [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        changed("Mydia seat choices are missing.")
    labels = [row.get("seat") for row in rows]
    if any(not isinstance(s, str) or not s.strip() or len(s) > 100 for s in labels):
        changed("Invalid Mydia seat label.")
    if label is not None and label not in labels:
        changed("Mydia seat label conflicts with this train's seat choices.")
    if any("grade" in row for row in rows):
        try:
            by_grade(rows)
        except ValueError:
            # A duplicate or unrecognized preference code cannot establish other options.
            labels = [label]
    reserved = "全車指定席" in service or "全席指定席" in service
    free = any(seat_kind(s) == "non-reserved" for s in labels)
    if reserved and free:
        changed("Mydia reports an unreserved seat on a reserved-only train.")
    return {"seat_label_ja": label, "seat_options_ja": list(dict.fromkeys(labels)),
            "has_non_reserved": free if free or reserved else None,
            "reserved_only": reserved if free or reserved else None,
            "matches_seat_preference": matches(label, preference)}


class FareCell:
    """Amounts can be on transfer rows. Only native group numbers link them to trains."""

    def __init__(self):
        self.parts = []
        self.metadata = []
        self.options = []
        self.selected = []
        self.option_text = None
        self.valid = True

    def start(self, tag, attrs):
        if "__ryoukin_data" in attrs:
            self.metadata.append(attrs["__ryoukin_data"])
        if tag in ("select", "optgroup", "option") and "disabled" in attrs:
            self.valid = False
        if tag == "option":
            self.option_text = []
            self.options.append(attrs.get("value"))
            if "selected" in attrs:
                self.selected.append(attrs.get("value"))

    def text(self, data):
        if self.option_text is None:
            self.parts.append(data)
        else:
            self.option_text.append(data)

    def end_option(self):
        if self.option_text is None or SEAT_CODES.get(seat_kind("".join(self.option_text))) != self.options[-1]:
            self.valid = False
        self.option_text = None

    def amounts(self):
        if not self.valid or self.option_text is not None:
            raise ValueError
        text = "".join("".join(self.parts).split())
        if not text and not self.metadata and not self.options:
            return None  # A decorative bracket.
        if not text.startswith(("乗車券", "料金券")):
            raise ValueError
        return (text[:3], *read_amounts(text[3:]))


def group_number(data):
    number = data.get("group_no") if isinstance(data, dict) else None
    if type(number) is not int or number < 0:
        raise ValueError
    return number


def by_grade(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError
    mapped = {}
    for row in rows:
        grade = row.get("grade") if isinstance(row, dict) else None
        if grade not in SEAT_CODES.values() or grade in mapped:
            raise ValueError
        mapped[grade] = row
    return mapped


def read_group(cell, adult, child):
    raw, = cell.metadata
    selected, = cell.selected
    data = json.loads(raw)
    group = group_number(data)
    rows = by_grade(data.get("ryoukin"))
    if sorted(rows) != sorted(cell.options) or selected not in rows:
        raise ValueError
    prices = {}
    for grade, row in rows.items():
        a, c = row.get("a_charge"), row.get("c_charge")
        if (row.get("fdv") != grade or type(a) is not int or not 0 <= a < 10**9
                or (c is not None and (type(c) is not int or not 0 <= c < 10**9))):
            raise ValueError
        prices[grade] = (a, c)
    if prices[selected] != (adult, child):
        raise ValueError
    return group, selected, prices


def quote(preference, basis, labels, adult, child):
    checks = [matches(s, preference) for s in labels]
    matched = all(checks) if False in checks or None not in checks else None
    return {"preference": preference, "basis": basis, "total_jpy": adult, "child_total_jpy": child,
            "leg_seats_ja": labels, "matches_all_legs": matched}


def breakdown(cells, seats, legs, preference, total, child_total):
    """Only derive alternatives when the displayed charges reconcile with the published totals."""
    bases, groups = [], {}
    for cell in cells:
        amounts = cell.amounts()
        if not amounts:
            continue
        kind, adult, child = amounts
        if kind == "乗車券":
            if cell.metadata or cell.options:
                raise ValueError
            bases.append({"leg_numbers": list(range(1, len(seats) + 1)), "adult_jpy": adult, "child_jpy": child})
        else:
            number, selected, prices = read_group(cell, adult, child)
            if number in groups:
                raise ValueError
            groups[number] = (selected, prices, {"leg_numbers": [], "adult_jpy": adult, "child_jpy": child})

    # The page has no reliable leg mapping for multiple base tickets.
    base, = bases
    choices = []
    grades = set(SEAT_CODES.values())
    requested = SEAT_CODES[preference]
    for i, data in enumerate(seats):
        if not data:
            # A missing express seat record might hide part of a joint charge.
            if legs[i]["reserved_only"] or not legs[i]["service_ja"].startswith(("普通", "快速", "新快速")):
                raise ValueError
            choices.append({})
            continue
        number = group_number(data)
        if number not in groups:
            raise ValueError
        selected, prices, detail = groups[number]
        detail["leg_numbers"].append(i + 1)
        mapping = {grade: row["seat"] for grade, row in by_grade(data.get("seat")).items()}
        if mapping.get(selected) != legs[i]["seat_label_ja"]:
            raise ValueError
        if selected != requested and (requested in prices or mapping.get(requested) != mapping[selected]):
            raise ValueError
        grades.intersection_update(prices, mapping)
        choices.append(mapping)

    details = [detail for _, _, detail in groups.values()]
    if any(not d["leg_numbers"] for d in details):
        raise ValueError
    details.sort(key=lambda d: d["leg_numbers"][0])
    if sum(d["adult_jpy"] for d in bases + details) != total:
        raise ValueError
    children = [d["child_jpy"] for d in bases + details]
    if child_total is not None and (None in children or sum(children) != child_total):
        raise ValueError

    comparisons = []
    for pref, grade in SEAT_CODES.items():
        if pref == preference or grade not in grades or not groups:
            continue
        amounts = [(base["adult_jpy"], base["child_jpy"])] + [prices[grade] for _, prices, _ in groups.values()]
        adult = sum(a for a, _ in amounts)
        child = None if child_total is None or any(c is None for _, c in amounts) else sum(c for _, c in amounts)
        comparisons.append(quote(pref, "calculated", [m.get(grade) for m in choices], adult, child))
    return bases, details, comparisons


def add_fares(fare, legs, seats, cells, preference, detail):
    labels = [leg["seat_label_ja"] for leg in legs]
    fare["priced_seat_labels_ja"] = list(dict.fromkeys(s for s in labels if s))
    total, child = fare["total_jpy"], fare["child_total_jpy"]
    if detail:
        fare.update(base_fares=None, supplement_groups=None)
    if total is None:
        fare["seat_comparison"] = []
        return
    fare["seat_comparison"] = [quote(preference, "published", labels, total, child)]
    try:
        bases, groups, comparisons = breakdown(cells, seats, legs, preference, total, child)
    except (ValueError, TypeError, RecursionError):
        # Optional detail must never override the published whole-route quote.
        return
    fare["seat_comparison"].extend(comparisons)
    if detail:
        fare.update(base_fares=bases, supplement_groups=groups)
