"""Anonymous JR West マイ・ダイヤ departure queries. No account or ticket actions."""
import datetime as dt
from collections import deque
from html.parser import HTMLParser
import re

from mydia_fares import FareCell, add_fares, read_amounts, seat_fields
from mydia_form import search_fields, station_selection, validate_echo
from transit_source import JST, TransitError, changed, decode, json_value, text_key


SOURCE = {"name": "JR西日本 マイ・ダイヤ", "url": "https://www.jr-odekake.net/railroad/mydia/"}
COVERAGE = "https://mydia.jr-odekake.net/mydia/info/about.html"
NO_MATCH = "ご指定の条件では乗車になれる列車が見つかりません。 [0804]"


class _NoMatchPage(HTMLParser):
    """Mydia replaces the result heading and query form with a separate notice page."""

    _NOTICE_PATH = ["#odekakeContents", "center", "b", "font"]

    def __init__(self, html):
        super().__init__()
        self.titles = []
        self.notices = []
        self.stack = []
        self.feed(html)
        self.close()
        if self.stack or self.titles != ["JRおでかけネット - マイ・ダイヤ -"] or self.notices != [NO_MATCH]:
            changed("Mydia returned neither a recognized itinerary nor a confirmed no-match notice.")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("name") == "input1":
            changed("Unexpected search form on a Mydia notice page.")
        if tag not in ("title", "div", "center", "b", "font", "script", "style", "template", "noscript"):
            return
        node = "#odekakeContents" if tag == "div" and attrs.get("id") == "odekakeContents" else tag
        if ("hidden" in attrs or attrs.get("aria-hidden") == "true" or tag in ("script", "style", "template", "noscript")
                or (self.stack and self.stack[-1][1] is None)):
            node = None
        self.stack.append((tag, node))
        if tag == "title":
            self.titles.append("")

    def handle_endtag(self, tag):
        if self.stack and tag == self.stack[-1][0]:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1][1] == "title":
            self.titles[-1] += data.strip()
        elif data.strip() and [node for _, node in self.stack[-4:]] == self._NOTICE_PATH:
            self.notices.append(" ".join(data.split()))


class Results(HTMLParser):
    """Read route fields and fare annotations. Ignore forms, scripts and ticket controls."""

    def __init__(self):
        super().__init__()
        self.headings = []
        self.routes = []
        self.fares = []
        self.fee = None
        self.train_cell = False
        self.starts_here = None
        self.tables = []
        self.summary = False
        self.capture = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        field = None
        if tag == "p" and attrs.get("id") == "txt_result":
            field = "heading"
        elif tag == "table":
            kind = "other"
            if "result_list" in classes:
                if self.tables or attrs.get("id") != f"result_list{len(self.routes)}":
                    changed("Unexpected Mydia result order.")
                kind = "route"
                self.routes.append(deque())
                self.fares.append([])
            elif "result_mydia" in classes:
                if self.tables != ["route"]:
                    changed("Unexpected Mydia itinerary table.")
                kind = "legs"
                self.routes[-1].append(("legs", ""))
            if self.tables or kind == "route":
                self.tables.append(kind)
        elif self.tables == ["route"]:
            if tag == "dl" and "result_case" in classes:
                self.summary = True
            elif self.summary and tag in ("dt", "dd"):
                field = tag
        elif self.tables and "legs" in self.tables:
            if tag == "td" and "bracket_none" in classes and self.tables == ["route", "legs"]:
                self.fee = FareCell()
                self.fares[-1].append(self.fee)
            elif self.fee:
                self.fee.start(tag, attrs)
            elif tag == "td" and "train_name" in classes:
                self.train_cell = True
            elif tag == "td" and "time" in classes:
                field = "time"
            elif tag == "td" and "first" in classes:
                field = "ride_minutes"
            elif tag == "span" and "station_txt" in classes:
                field = "station"
            elif tag == "span" and "train_txt" in classes:
                field = "train"
            elif tag == "strong" and "__seat_data" in attrs:
                field = "seat"
                self.seat_data = json_value(attrs["__seat_data"])
                if not isinstance(self.seat_data, dict):
                    changed("Mydia seat choices are missing.")
        if field:
            if self.capture:
                changed("Overlapping Mydia fields.")
            self.capture = (tag, field)
            self.parts = []
        elif tag == "br" and self.capture:
            self.parts.append(" ")

    def handle_data(self, data):
        if self.capture:
            self.parts.append(data)
        elif self.train_cell and text_key(data) == "<当駅始発>":
            self.starts_here = True
        elif self.fee:
            self.fee.text(data)

    def handle_endtag(self, tag):
        if tag == "td":
            self.train_cell = False
            self.starts_here = None
            self.fee = None
        elif tag == "option" and self.fee:
            self.fee.end_option()
        if self.capture and self.capture[0] == tag:
            field = self.capture[1]
            value = " ".join("".join(self.parts).split())
            if not value or len(value) > 300:
                changed("Missing or invalid Mydia result text.")
            if field == "seat":
                value = (value, self.seat_data)
            elif field == "train":
                value = (value, self.starts_here)
            if field == "heading":
                self.headings.append(value)
            else:
                self.routes[-1].append((field, value))
            self.capture = None
        if tag == "dl":
            self.summary = False
        if tag == "table" and self.tables:
            self.tables.pop()


def require_match(pattern, value):
    match = re.fullmatch(pattern, text_key(value))
    if not match:
        changed("Unrecognized Mydia timetable field.")
    return match


def take(cells, field):
    if not cells or cells[0][0] != field:
        changed("Mydia result fields are missing or out of order.")
    return cells.popleft()[1]


def read_summary(cells):
    summary = {}
    while cells and cells[0][0] == "dt":
        key = text_key(take(cells, "dt")).rstrip(":")
        if key in summary:
            changed("Duplicate Mydia summary field.")
        summary[key] = "".join(take(cells, "dd").split())
    take(cells, "legs")
    duration = require_match(r"(?:(\d{1,2})時間)?([0-5]?\d)分", summary.get("所要時間", ""))
    minutes = int(duration[1] or 0) * 60 + int(duration[2])
    transfers = int(require_match(r"(\d{1,2})回", summary.get("乗換", ""))[1])
    # Mydia omits 合計金額 if it cannot price part of the journey.
    adult = child = None
    if "合計金額" in summary:
        try:
            adult, child = read_amounts(summary["合計金額"])
        except ValueError:
            changed("Unrecognized Mydia fare total.")
    return minutes, transfers, {"total_jpy": adult, "child_total_jpy": child}


def station(name):
    return {"name": name, "kind": "station"}


def clock(date, value):
    if re.fullmatch(r"(?:2[4-9]|3\d|4[0-7]):[0-5]\d", value):
        raise TransitError("date_boundary_unverified", "Mydia returned a time beyond the requested calendar day.")
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        changed("Unrecognized Mydia clock.")
    return dt.datetime.fromisoformat(date + "T" + value).replace(tzinfo=JST)


def normalize(cells, fees, args, rank):
    minutes, transfers, fare = read_summary(cells)
    legs, waits, seats = [], [], []
    previous = clock(args.date, args.time)
    for index in range(transfers + 2):
        times = take(cells, "time").split()
        stop = station(take(cells, "station"))
        last = index == transfers + 1
        if len(times) != (1 if index == 0 or last else 2):
            changed("Missing or extra clock at a Mydia stop.")
        arrival, departure = clock(args.date, times[0]), clock(args.date, times[-1])
        if arrival < previous or departure < arrival:
            raise TransitError("date_boundary_unverified", "Mydia times move backwards. A change of date cannot be verified.")
        if index:
            if arrival == previous or arrival - previous != dt.timedelta(minutes=legs[-1]["duration_minutes"]):
                changed("Mydia ride duration does not match its stop times.")
            legs[-1].update(to=stop, arrival_at=arrival.isoformat())
            if not last:
                if departure == arrival:
                    raise TransitError("transfer_unverified", "A zero-minute transfer could not be verified.")
                waits.append({"station": stop, "minutes": (departure - arrival).seconds // 60})
        if last:
            break
        ride_minutes = int(require_match(r"\[(\d{1,4})分\]", take(cells, "ride_minutes"))[1])
        service, starts_here = take(cells, "train")
        if args.exclude_nozomi_mizuho and re.search("のぞみ|みずほ", service):
            changed("Mydia returned an excluded Shinkansen service.")
        if args.no_shinkansen and "新幹線" in service:
            changed("Mydia returned a Shinkansen despite its exclusion.")
        if args.no_limited_express and text_key(service).startswith(("特急", "急行")):
            changed("Mydia returned an excluded express train.")
        label, data = take(cells, "seat") if cells and cells[0][0] == "seat" else (None, {})
        seats.append(data)
        legs.append({"from": stop, "transport": "rail", "departure_at": departure.isoformat(),
                     "service_ja": service, "starts_here": starts_here, "duration_minutes": ride_minutes,
                     **seat_fields(service, label, data, args.seat),
                     "departure_platform_ja": None, "arrival_platform_ja": None})
        previous = departure
    if (cells or text_key(legs[0]["from"]["name"]) != text_key(args.origin)
            or text_key(stop["name"]) != text_key(args.destination)):
        changed("Mydia itinerary does not match the requested endpoints or transfer count.")
    elapsed = arrival - dt.datetime.fromisoformat(legs[0]["departure_at"])
    if not minutes or elapsed != dt.timedelta(minutes=minutes):
        changed("Mydia elapsed time does not match the timetable.")
    add_fares(fare, legs, seats, fees, args.seat, args.detail)
    return {"rank": rank, "departure_at": legs[0]["departure_at"], "arrival_at": arrival.isoformat(),
            "duration_minutes": minutes, "transfers": transfers, "fare": fare, "legs": legs,
            "connection_waits": waits, "modes_used": ["rail"]}


def _lookup(client, args):
    return client.post_mydia({"MODE": "2", "FUNC": "0", "dep_moji": args.origin, "arv_moji": args.destination})


def _source():
    return {**SOURCE, "retrieved_at": dt.datetime.now(JST).isoformat(timespec="seconds"),
            "coverage_url": COVERAGE, "url_kind": "search_form"}


def search_stations(client, args):
    _, stations = station_selection(_lookup(client, args), args)
    return {"status": "ok", "source": _source(), "stations": stations,
            "coverage": "Mydia suggestions for each input only. They do not establish route coverage or service."}


def search_route(client, args):
    fields = search_fields(_lookup(client, args), args)
    raw = client.post_mydia(fields)
    source = _source()
    query = {"date": args.date, "time": args.time, "timezone": "Asia/Tokyo", "mode": "departure",
             "from": station(fields["dep_node"]), "to": station(fields["arv_node"]), "transport": "rail",
             "ticket": "normal", "seat_preference": args.seat, "transfer_pace": args.transfer_pace,
             "shinkansen": not args.no_shinkansen, "limited_express": not args.no_limited_express,
             "exclude_nozomi_mizuho": args.exclude_nozomi_mizuho}
    html = decode(raw)
    page = Results()
    page.feed(html)
    page.close()
    if not page.routes and not page.headings and not page.capture:
        _NoMatchPage(html)
        source["notice_ja"] = NO_MATCH
        return {"status": "unavailable", "unavailable_reason": "no_matching_routes",
                "query": query, "source": source, "routes": [], "returned_routes": 0,
                "embedded_routes": 0, "filtered_routes": 0,
                "warnings": ["Mydia found no match for the submitted conditions. This does not establish no service."]}
    if page.tables or page.capture or not 1 <= len(page.routes) <= 3 or len(page.headings) != 1:
        changed("Incomplete or unexpected Mydia result layout.")
    validate_echo(raw, fields)
    date = dt.date.fromisoformat(args.date)
    ends = "".join(text_key(f"{args.origin}→{args.destination}").split())
    heading = rf"{re.escape(ends)}{date.year}年0?{date.month}月0?{date.day}日{args.time}出発"
    if not re.match(heading, "".join(text_key(page.headings[0]).split())):
        changed("Mydia result heading differs from the requested journey.")
    # Validate every returned alternative before applying the caller's display limit.
    routes = [normalize(cells, page.fares[rank - 1], args, rank) for rank, cells in enumerate(page.routes, 1)]
    return {"status": "ok", "query": query, "source": source,
            "routes": routes[:args.limit], "returned_routes": min(args.limit, len(routes)),
            "embedded_routes": len(routes), "filtered_routes": 0,
            "warnings": ["Published schedules only. Live operations, platform assignments and seat availability are unverified.",
                         "Limited coverage including some non-JR lines. Source-ranked alternatives are not exhaustive.",
                         "Undiscounted ticket estimates. Seat preference does not guarantee the priced category."]}
