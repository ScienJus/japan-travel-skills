"""JR West Mydia station selection and query echo. Never follow a page-supplied URL."""
from collections import defaultdict
import datetime as dt
from html.parser import HTMLParser
import re

from transit_source import TransitError, changed, decode, text_key


SEAT_CODES = {"reserved": "3", "non-reserved": "9", "green": "1", "gran-class": "7"}
_PACES = {"standard": "1", "slow": "2", "slower": "3"}
_CHECKBOXES = ("sprexprs", "sprnzmdsp", "utrexprs", "unewrapid", "urapid", "localonly")
_RADIOS = ("basis", "seat", "changetime", "kbest")
_TIMES = {"yearmonthday": "%Y年%m月%d日", "hour": "%H時", "minute": "%M分"}
_STATIONS = {"dep_node", "arv_node"}
_MISSING_STATION = re.compile(r"(出発|到着)駅が見つかりませんでした。\s*\[[0-9]{4}\]")
_FIXED = {"MODE": "3", "FUNC": "0", "COMPANY_CODE": "401", "taxview": "6", "tax": "0",
          "trtime": "2.0", "trkinsyo": "2", "kinsyo": "1"}


def conditions(args):
    """Native values for both submission and validation, including unchecked boxes."""
    if args.mode != "departure":
        raise TransitError("unsupported_mode", "Mydia only supports departure searches here.")
    hour, minute = args.time.split(":")
    return {
        "basis": "0", "yearmonthday": args.date.replace("-", ""),
        "hour": str(int(hour)), "minute": str(int(minute)),
        "seat": SEAT_CODES[args.seat], "changetime": _PACES[args.transfer_pace], "kbest": "3",
        "sprexprs": "0" if args.no_shinkansen else "1",
        "sprnzmdsp": "1" if args.exclude_nozomi_mizuho else "0",
        "utrexprs": "0" if args.no_limited_express else "1",
        "unewrapid": "1", "urapid": "1", "localonly": "0",
        "via_moji": "", "via2_moji": "", "via3_moji": "",
    }


class _Form(HTMLParser):
    """Read only input1. The results page also has unrelated forms for each route."""

    def __init__(self, raw, page):
        super().__init__()
        self.titles = []
        self.in_title = self.inside = self.seen = False
        self.select = self.option = None
        self.inputs = defaultdict(list)
        self.options = {}
        self.invisible = False
        self.notice = []
        self.missing = set()
        self.feed(decode(raw))
        self.close()
        # A Mydia station error can replace the entire selection form. Only the
        # explicitly named endpoint failed. The other list was never returned.
        if page == "検索条件入力" and not self.seen:
            self.missing = set(_MISSING_STATION.findall(" ".join(self.notice)))
            if self.missing:
                return
        if (self.titles != [f"マイ・ダイヤ｜{page}：JRおでかけネット"] or self.in_title
                or not self.seen or self.inside or self.select is not None):
            changed("Expected one complete Mydia search form on the requested page.")

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.invisible = True
        if tag == "title":
            self.in_title = True
            self.titles.append("")
        if tag not in ("form", "input", "option", "select"):
            return
        attributes = dict(attrs)
        name = attributes.get("name")
        if tag == "form":
            if self.inside:
                changed("Nested Mydia search forms.")
            if name != "input1":
                return
            if (self.seen or attributes.get("action") != "/cgi-bin/mydia.cgi"
                    or (attributes.get("method") or "").lower() != "post"):
                changed("Unexpected Mydia search action.")
            self.seen = self.inside = True
        if not self.inside:
            return
        if len(attrs) != len(attributes) or "disabled" in attributes or "form" in attributes:
            changed("Ambiguous or disabled Mydia search control.")
        if tag == "input":
            self.inputs[name].append((attributes.get("type", "text"), attributes.get("value"),
                                      "checked" in attributes))
        elif tag == "select":
            if self.select is not None or not name or name in self.options or "multiple" in attributes:
                changed("Ambiguous Mydia option list.")
            self.select = name
            self.options[name] = []
        elif tag == "option":
            if self.select is None or self.option is not None:
                changed("Malformed Mydia search option.")
            self.option = attributes
            self.label = ""

    def handle_data(self, data):
        if self.in_title:
            self.titles[-1] += data
        elif not self.seen and not self.invisible:
            self.notice.append(data)
        if self.option is not None:
            self.label += data

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.invisible = False
        if tag == "title":
            self.in_title = False
        if not self.inside:
            return
        if tag == "option" and self.option is not None:
            label = self.label.strip()
            value = self.option.get("value", label)
            if self.select in _STATIONS:
                if not label or value != label or len(label) > 100 or not text_key(label).isprintable():
                    changed("Unrecognized Mydia station option.")
            elif self.select in _TIMES:
                _check_time(self.select, value, label)
            self.options[self.select].append((value, "selected" in self.option))
            self.option = None
        elif tag == "select":
            if self.option is not None:
                changed("Incomplete Mydia option.")
            self.select = None
        elif tag == "form":
            self.inside = False

    def value(self, name, kind="hidden"):
        rows = self.inputs[name]
        if (name in self.options or len(rows) != 1 or rows[0][0] != kind
                or not isinstance(rows[0][1], str)):
            changed("Missing or ambiguous Mydia input field.")
        return rows[0][1]

    def choices(self, name):
        if name not in self.options or name in self.inputs:
            changed("Missing or ambiguous Mydia option list.")
        return self.options[name]

    def check(self, fields, echo=False):
        for name in _TIMES:
            options = self.choices(name)
            values = [value for value, _ in options]
            if not values or len(values) != len(set(values)):
                changed("Missing or duplicate Mydia time options.")
            if not echo and name == "yearmonthday" and fields[name] not in values:
                raise TransitError("date_unavailable", "Requested date not offered by Mydia.")
            if fields[name] not in values or (echo and [v for v, s in options if s] != [fields[name]]):
                changed("Mydia did not confirm the requested date and time.")
        for name in _RADIOS:
            rows = self.inputs[name]
            choices = [v for kind, v, _ in rows if kind == "radio"]
            if (name in self.options or len(rows) != len(set(choices)) or fields[name] not in choices
                    or (echo and [v for _, v, checked in rows if checked] != [fields[name]])):
                changed("Mydia did not confirm the requested search conditions.")
        for name in _CHECKBOXES:
            if self.value(name, "checkbox") != "1" or (echo and self.inputs[name][0][2] != (fields[name] == "1")):
                changed("Mydia did not confirm the requested train types.")
        for name in ("via_moji", "via2_moji", "via3_moji"):
            if self.value(name, "text") != fields[name]:
                changed("Unexpected intermediate station in Mydia form.")


def _check_time(name, value, label):
    try:
        parsed = dt.datetime.strptime(label, _TIMES[name])
    except ValueError:
        changed("Unrecognized Mydia date or time label.")
    expected = parsed.strftime("%Y%m%d") if name == "yearmonthday" else str(getattr(parsed, name))
    if value != expected:
        changed("Mydia date or time label disagrees with its value.")


def _station_options(options, query):
    # The selected item is a form default, not a confirmed station identity.
    if options is None:
        return {"query": query, "match": "unknown", "exact_name": None, "candidates": None}
    names = [name for name, _ in options]
    key = text_key(query)
    matches = [name for name in names if text_key(name) == key]
    exact = matches[0] if len(matches) == 1 else None
    return {"query": query, "match": "exact" if exact else "selection_required" if names else "no_match",
            "exact_name": exact, "candidates": [{"name": name} for name in names]}


def station_selection(raw: bytes, args):
    """Read both lists before resolving either endpoint. Keep form context private."""
    form = _Form(raw, "検索条件入力")
    if form.missing:
        return form, {"from": _station_options([] if "出発" in form.missing else None, args.origin),
                      "to": _station_options([] if "到着" in form.missing else None, args.destination)}
    if form.value("MODE") != "3" or form.value("FUNC") != "0":
        changed("Unexpected Mydia station selection form.")
    stations = {"from": _station_options(form.choices("dep_node"), args.origin),
                "to": _station_options(form.choices("arv_node"), args.destination)}
    return form, stations


def search_fields(raw: bytes, args) -> dict:
    form, stations = station_selection(raw, args)
    for side in stations.values():
        if side["match"] in ("no_match", "selection_required"):
            code = "station_not_found" if side["match"] == "no_match" else "station_selection_required"
            raise TransitError(code, "Use an exact native Mydia station name including any qualifier.",
                               query=side["query"], candidates=side["candidates"], stations=stations)
    fields = conditions(args)
    form.check(fields)
    fields["dep_node"] = stations["from"]["exact_name"]
    fields["arv_node"] = stations["to"]["exact_name"]
    if text_key(fields["dep_node"]) == text_key(fields["arv_node"]):
        raise TransitError("same_station", "Origin and destination refer to the same station.")
    if any(form.value(k) != v for k, v in _FIXED.items()):
        changed("Mydia changed the timetable lookup parameters.")
    fields.update(_FIXED)
    # Carry just the required opaque fields from this form to the second read.
    for name, pattern in (("GUID", r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"),
                          ("INDATE", r"[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}"),
                          ("server_datetime", r"[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}")):
        value = form.value(name)
        if not re.fullmatch(pattern, value):
            changed("Invalid Mydia search context.")
        fields[name] = value
    fields["submit1"] = "　検　索　"
    if set(form.inputs["submit1"]) != {("submit", fields["submit1"], False)}:
        changed("Unexpected Mydia search button.")
    return fields


def validate_echo(raw: bytes, fields: dict) -> None:
    form = _Form(raw, "検索結果一覧")
    for stem in ("dep", "arv"):
        station = fields[stem + "_node"]
        if form.value(stem + "_node") != station or form.value(stem + "_moji", "text") != station:
            changed("Mydia did not confirm the selected stations.")
    form.check(fields, echo=True)
