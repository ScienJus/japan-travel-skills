"""Synthetic anonymous JR West timetable controls, including the result echo."""
import sys
import unittest
from datetime import date as calendar_date
from html import escape
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/japan-transit/scripts"))
from mydia_form import search_fields, validate_echo
from transit_source import TransitError


def form_html(origin="出発町", destination="到着町", date="2026-12-18", time="09:00", *,
              echo=False, seat="reserved", transfer_pace="standard", no_shinkansen=False,
              no_limited_express=False, exclude_nozomi_mizuho=False):
    title = "検索結果一覧" if echo else "検索条件入力"
    html = [f"<title>マイ・ダイヤ｜{title}：JRおでかけネット</title>",
            '<form name="input1" method="post" action="/cgi-bin/mydia.cgi">']
    for stem, name in (("dep", escape(origin)), ("arv", escape(destination))):
        if echo:
            html.append(f'<input name="{stem}_moji" value="{name}">'
                        f'<input name="{stem}_node" type="hidden" value="{name}">')
        else:
            html.append(f'<select name="{stem}_node"><option selected>別候補</option>'
                        f'<option>{name}</option></select>')
    day = calendar_date.fromisoformat(date)
    hour, minute = map(int, time.split(":"))
    for name, value, label in (("yearmonthday", day.strftime("%Y%m%d"), f"{day.year}年{day.month}月{day.day}日"),
                               ("hour", hour, f"{hour}時"), ("minute", minute, f"{minute}分")):
        html.append(f'<select name="{name}"><option value="{value}" selected>{label}</option></select>')
    for name, values, mark in (("basis", "012", "0"), ("kbest", "123", "3"),
                               ("seat", "3179", {"reserved": "3", "non-reserved": "9", "green": "1", "gran-class": "7"}[seat]),
                               ("changetime", "123", {"standard": "1", "slow": "2", "slower": "3"}[transfer_pace])):
        for value in values:
            checked = " checked" if mark == value else ""
            html.append(f'<input name="{name}" type="radio" value="{value}"{checked}>')
    for name, mark in (("sprexprs", not no_shinkansen), ("sprnzmdsp", exclude_nozomi_mizuho),
                       ("utrexprs", not no_limited_express), ("unewrapid", True), ("urapid", True),
                       ("localonly", False)):
        checked = " checked" if mark else ""
        html.append(f'<input name="{name}" type="checkbox" value="1"{checked}>')
    for name in ("via_moji", "via2_moji", "via3_moji"):
        html.append(f'<input name="{name}" value="">')
    hidden = {"MODE": "2" if echo else "3", "FUNC": "0", "COMPANY_CODE": "401", "tax": "0",
              "taxview": "6", "trtime": "2.0", "trkinsyo": "2", "kinsyo": "1",
              "GUID": "00000000-0000-0000-0000-000000000000", "INDATE": "2026/12/16 01:02",
              "server_datetime": "2026/12/16 01:02:34", "unrelated": "discard"}
    for name, value in hidden.items():
        html.append(f'<input name="{name}" type="hidden" value="{value}">')
    html.append('<input type="submit" name="submit1" value="　検　索　"></form>')
    return "".join(html)


def args(**options):
    defaults = dict(origin="出発町", destination="到着町", mode="departure", date="2026-12-18",
                    time="09:00", seat="reserved", transfer_pace="standard", no_shinkansen=False,
                    no_limited_express=False, exclude_nozomi_mizuho=False)
    return SimpleNamespace(**{**defaults, **options})


class MydiaFormTests(unittest.TestCase):
    def test_uses_native_option_text_and_only_required_context(self):
        raw = form_html(origin="出発（市）").encode()
        fields = search_fields(raw, args(origin="出発(市)"))
        self.assertEqual((fields["dep_node"], fields["arv_node"]), ("出発（市）", "到着町"))
        self.assertTrue(all(isinstance(v, str) for v in fields.values()))
        self.assertNotIn("unrelated", fields)
        self.assertEqual(fields["INDATE"], "2026/12/16 01:02")
        self.assertEqual((fields["MODE"], fields["FUNC"], fields["kbest"]), ("3", "0", "3"))
        self.assertEqual((fields["yearmonthday"], fields["hour"], fields["minute"]), ("20261218", "9", "0"))
        self.assertEqual((fields["seat"], fields["changetime"], fields["localonly"]), ("3", "1", "0"))

    def test_condition_overrides_round_trip(self):
        for options in (dict(seat="gran-class"), dict(seat="green", transfer_pace="slow", exclude_nozomi_mizuho=True),
                        dict(seat="non-reserved", transfer_pace="slower", no_shinkansen=True,
                             no_limited_express=True)):
            with self.subTest(options=options):
                fields = search_fields(form_html().encode(), args(**options))
                other = '<form name="other"><input name="dep_node" value="別町"></form>'
                validate_echo((other + form_html(echo=True, **options)).encode(), fields)

    def test_no_substring_or_implicit_station_selection(self):
        for source, request, code in (
                (form_html(), args(destination="到着"), "station_selection_required"),
                (form_html(), args(origin="出発町駅"), "station_selection_required"),
                (form_html("別候補"), args(origin="別候補"), "station_selection_required"),
                (form_html().replace("<option selected>別候補</option><option>出発町</option>", ""),
                 args(), "station_not_found"),
                (form_html("到着町"), args(origin="到着町"), "same_station"),
                (form_html(), args(date="2026-12-19"), "date_unavailable")):
            with self.subTest(request=request), self.assertRaises(TransitError) as exc:
                search_fields(source.encode(), request)
            self.assertEqual(exc.exception.code, code)
            if code == "station_selection_required":
                self.assertIn({"name": "別候補"}, exc.exception.details["candidates"])
            self.assertNotIn("00000000", str(exc.exception.details))

    def test_wrong_page_incomplete_or_conflicting_controls(self):
        original = form_html()
        for bad in (original + original, original.replace("</form>", ""),
                    original.replace("検索条件入力", "検索結果一覧"),
                    original.replace("/cgi-bin/mydia.cgi", "https://example.org/"),
                    original.replace('method="post"', 'method="get"'),
                    original.replace('name="GUID"', 'name="missing"'),
                    original.replace("00000000-", "bad-"),
                    original.replace("401", "999"),
                    original.replace("<option>出発町", '<option value="他駅">出発町'),
                    original.replace("<option>出発町", "<option disabled>出発町"),
                    original.replace('name="kbest" type="radio" value="3"', 'name="kbest" type="radio" value="4"'),
                    original.replace('value="20261218"', 'value="20261217"'),
                    original.replace('name="urapid"', 'name="unewrapid"'),
                    original.replace("9時", "10時")):
            with self.assertRaises(TransitError) as exc:
                search_fields(bad.encode(), args())
            self.assertEqual(exc.exception.code, "source_schema_changed")
            self.assertNotIn("00000000", str(exc.exception))

    def test_only_confirmed_echo_accepted(self):
        fields = search_fields(form_html().encode(), args())
        original = form_html(echo=True)
        validate_echo(original.encode(), fields)
        for bad in (form_html(echo=True, date="2026-12-17"), form_html(echo=True, time="09:30"),
                    form_html(echo=True, seat="green"), form_html(echo=True, transfer_pace="slow"),
                    form_html(echo=True, exclude_nozomi_mizuho=True), form_html(echo=True, no_shinkansen=True),
                    original.replace("出発町", "代替駅", 1), original.replace('hidden" value="到着町', 'hidden" value="他駅'),
                    original.replace('name="via_moji" value=""', 'name="via_moji" value="経由"'),
                    original.replace(" selected", ""), original.replace("9時", "8時"),
                    original.replace('name="seat" type="radio" value="1"', 'name="seat" type="radio" value="1" checked'),
                    original.replace("検索結果一覧", "検索条件入力"), original + original):
            with self.assertRaises(TransitError) as exc:
                validate_echo(bad.encode(), fields)
            self.assertEqual(exc.exception.code, "source_schema_changed")
