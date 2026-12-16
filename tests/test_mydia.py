"""End-to-end CLI checks with synthetic JR West pages, no network."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import urllib.parse
import urllib.request

from http_test_support import Response
from test_mydia_form import form_html

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/japan-transit/scripts"))
import transit


PAIR = ["--from", "出発町", "--to", "到着町"]
JOURNEY = [*PAIR, "--date", "2026-12-18", "--time", "09:00"]
HEADING = '<p id="txt_result">出発町 → 到着町 <span>2026</span>年12月18日 09:00出発</p>'
NO_MATCH = """<html><head><title>JRおでかけネット - マイ・ダイヤ -</title></head>
<body><div id="odekakeContents" class="sidenavi"><center><b><font>
ご指定の条件では乗車になれる列車が見つかりません。 [0804]
</font></b></center></div></body></html>"""


def route(index=0, direct=False):
    middle = "" if direct else """
        <tr><td class="time">09:40<br>09:50</td></tr>
        <tr><td><span class="station_txt">乗換町</span></td></tr>
        <tr><td class="first">[30分]</td><td><span class="train_txt">新幹線テスト２号</span></td>
        <td><table><tr><td><strong __seat_data='{"seat":[{"seat":"指定席"}]}'>指定席</strong></td></tr></table></td></tr>
    """
    return f"""
    <table class="result_list" id="result_list{index}"><tr><td>
    <dl class="result_case clearfix">
    <dt>所要時間:</dt><dd><span>1</span>時間<span>10</span>分</dd>
    <dt>合計金額:</dt><dd><span>1,300</span>円<p>こども<span>650</span>円</p></dd>
    <dt>乗換:</dt><dd>{0 if direct else 1}回</dd>
    </dl></td></tr><tr><td>
    <table class="result_mydia">
    <tr><td class="time h65">09:10</td><td><span class="station_txt">出発町</span></td></tr>
    <tr><td class="first">[{70 if direct else 30}分]</td><td><span class="train_txt">普通テスト線</span></td></tr>
    {middle}
    <tr><td class="time">10:20</td><td><span class="station_txt">到着町</span></td></tr>
    </table></td></tr></table>
    """


def results(body, **kwargs):
    return (HEADING + body + form_html(echo=True, **kwargs)).encode()


class MydiaStationTests(unittest.TestCase):
    def single_read(self, args, page, expected=0):
        raw = page.encode()
        with patch.object(urllib.request.OpenerDirector, "open", side_effect=[Response(raw)]) as send, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            status = transit.main(args)
        send.assert_called_once()
        request = send.call_args.args[0]
        result = json.loads(out.getvalue())
        self.assertEqual(status, expected, result.get("error"))
        self.assertEqual(result["usage"]["http_requests"], 1)
        self.assertEqual(result["usage"]["response_body_bytes"], len(raw))
        if "jr-west" in args:
            self.assertEqual(request.full_url, "https://mydia.jr-odekake.net/cgi-bin/mydia.cgi")
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(urllib.parse.parse_qs(request.data.decode("ascii")), {
                "MODE": ["2"], "FUNC": ["0"], "dep_moji": [args[args.index("--from") + 1]],
                "arv_moji": [args[args.index("--to") + 1]]})
            self.assertNotRegex(out.getvalue(), r"GUID|00000000-0000|server_datetime|INDATE|2026/12/16|discard")
        else:
            self.assertEqual(request.get_method(), "GET")
            self.assertTrue(request.full_url.startswith("https://transit.yahoo.co.jp/api/suggest?"))
        return result

    def test_native_order_unique_normalized_match_and_ambiguous_default(self):
        page = form_html("出発（市）", "到着（市）").replace(
            'name="arv_node"><option selected>別候補', 'name="arv_node"><option selected>到着(市)')
        out = self.single_read(["stations", "--source", "jr-west", "--from", "出発(市)", "--to", "到着(市)"], page)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["stations"], {
            "from": {"query": "出発(市)", "match": "exact", "exact_name": "出発（市）",
                     "candidates": [{"name": "別候補"}, {"name": "出発（市）"}]},
            "to": {"query": "到着(市)", "match": "selection_required", "exact_name": None,
                   "candidates": [{"name": "到着(市)"}, {"name": "到着（市）"}]}})

    def test_romaji_and_kana_are_not_exact_matches_for_single_kanji_candidates(self):
        page = form_html("東京", "金沢").replace("<option selected>別候補</option>", "")
        out = self.single_read(["stations", "--source", "jr-west", "--from", "Tokyo", "--to", "かなざわ"], page)
        for side, query, name in (("from", "Tokyo", "東京"), ("to", "かなざわ", "金沢")):
            self.assertEqual(out["stations"][side], {"query": query, "match": "selection_required",
                                                     "exact_name": None, "candidates": [{"name": name}]})

    def test_unresolved_route_returns_both_candidate_lists_without_second_post(self):
        empty = form_html().replace("<option selected>別候補</option><option>出発町</option>", "")
        for page, end, match, code in ((empty, "from", "no_match", "station_not_found"),
                                       (form_html(destination="到着町（県）"), "to", "selection_required",
                                        "station_selection_required")):
            with self.subTest(end=end):
                out = self.single_read(["stations", "--source", "jr-west", *PAIR], page)
                self.assertEqual(out["status"], "ok")
                stations = out["stations"]
                unresolved = stations[end]
                self.assertEqual(unresolved["match"], match)
                self.assertIsNone(unresolved["exact_name"])
                self.assertEqual(unresolved["candidates"], [] if end == "from" else
                                 [{"name": "別候補"}, {"name": "到着町（県）"}])
                self.assertEqual(stations["to" if end == "from" else "from"]["match"], "exact")
                error = self.single_read(["route", "--source", "jr-west", *JOURNEY], page, 2)["error"]
                self.assertEqual(error["code"], code)
                self.assertEqual(error["stations"], stations)
                self.assertEqual(error["query"], unresolved["query"])
                self.assertEqual(error["candidates"], unresolved["candidates"])

    def test_missing_select_is_not_an_empty_candidate_list(self):
        page = form_html().replace('name="arv_node"', 'name="unexpected"')
        out = self.single_read(["stations", "--source", "jr-west", *PAIR], page, 2)
        self.assertEqual(out["state"], "unknown")
        self.assertEqual(out["error"]["code"], "source_schema_changed")
        self.assertNotIn("stations", out)

    def test_station_notice_only_confirms_the_endpoint_it_names(self):
        for prefix, side, query in (("到着", "to", "到着町"), ("出発", "from", "出発町")):
            with self.subTest(side=side):
                page = (f"<html><title>マイ・ダイヤ｜エラー：JRおでかけネット</title><body>"
                        f"<p>{prefix}駅が見つかりませんでした。 <span>[0104]</span></p></body></html>")
                out = self.single_read(["stations", "--source", "jr-west", *PAIR], page)
                self.assertEqual(out["status"], "ok")
                stations = out["stations"]
                self.assertEqual(stations[side], {"query": query, "match": "no_match",
                                                  "exact_name": None, "candidates": []})
                unknown = stations["from" if side == "to" else "to"]
                self.assertEqual(unknown["match"], "unknown")
                self.assertIsNone(unknown["candidates"])
                self.assertIsNone(unknown["exact_name"])
                error = self.single_read(["route", "--source", "jr-west", *JOURNEY], page, 2)["error"]
                self.assertEqual(error["stations"], stations)
                self.assertEqual((error["code"], error["query"]), ("station_not_found", query))

    def test_unrecognized_page_is_not_a_station_notice(self):
        for page in ("<p>到着駅が見つかりませんでした。</p>", "<p>エラー [0104]</p>",
                     "<script>到着駅が見つかりませんでした。 [0104]</script>"):
            out = self.single_read(["stations", "--source", "jr-west", *PAIR], page, 2)
            self.assertEqual(out["state"], "unknown")
            self.assertEqual(out["error"]["code"], "source_schema_changed")

    def test_missing_or_mixed_station_inputs_stop_before_network(self):
        for params in ("", "--source jr-west --from 甲", "--source jr-west --to 乙",
                       "--source jr-west 甲 --from 甲 --to 乙", "甲 --from 甲 --to 乙",
                       "--source yahoo --from 甲 --to 乙", "--source jr-west --from 甲 --to " + "乙" * 31):
            with self.subTest(params=params), patch.object(transit, "Client") as client, \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                transit.main(["stations", *params.split()])
            client.assert_not_called()

    def test_default_yahoo_station_query_stays_a_single_get(self):
        page = json.dumps({"@query": "出発町", "Result": [{"Id": "st", "Suggest": "出発町", "Code": "10001"}]})
        out = self.single_read(["stations", "出発町"], page)
        explicit = self.single_read(["stations", "--source", "yahoo", "出発町"], page)
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["query"], "出発町")
        self.assertEqual(out["stations"][0]["code"], "10001")
        for key in ("status", "query", "stations", "coverage"):
            self.assertEqual(explicit[key], out[key])
        self.assertEqual(explicit["source"]["url"], out["source"]["url"])

    def test_repeated_source_is_rejected_before_client_creation(self):
        for sources, inputs in (("--source yahoo --source yahoo", ["出発町"]),
                                ("--source=jr-west --source=jr-west", PAIR),
                                ("--source jr-west --source=yahoo", ["出発町"]),
                                ("--source=yahoo --source jr-west", PAIR)):
            for command, args in (("stations", inputs), ("route", JOURNEY)):
                with self.subTest(command=command, sources=sources), patch.object(transit, "Client") as client:
                    client.side_effect = AssertionError("Duplicate --source reached the HTTP client")
                    with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as caught:
                        transit.main([command, *sources.split(), *args])
                    self.assertEqual(caught.exception.code, 2)
                    self.assertIn("--source", err.getvalue().splitlines()[-1])
                    client.assert_not_called()


class MydiaTests(unittest.TestCase):
    def query(self, second, *extra, first=None):
        out = io.StringIO()
        pages = [form_html().encode() if first is None else first, second]
        with patch.object(transit.Client, "post_mydia", side_effect=pages) as post, \
                patch.object(transit.Client, "read", side_effect=AssertionError("unexpected Yahoo lookup")), \
                contextlib.redirect_stdout(out):
            rc = transit.main(["route", "--source", "jr-west", *JOURNEY, *extra])
        self.assertNotIn("GUID", out.getvalue())
        self.assertNotIn("00000000-0000", out.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["source"]["name"], "JR西日本 マイ・ダイヤ")
        self.assertEqual(rc, 0 if result["status"] in ("ok", "unavailable") else 2)
        if rc:
            self.assertEqual(result["state"], "unknown")
            self.assertNotIn("routes", result)
        return result, [call.args[0] for call in post.call_args_list]

    def test_explicit_no_match_preserves_submitted_conditions(self):
        out, forms = self.query(NO_MATCH.encode(), "--no-shinkansen", "--seat", "non-reserved")
        self.assertEqual([form["MODE"] for form in forms], ["2", "3"])
        self.assertEqual(forms[1]["sprexprs"], "0")
        self.assertEqual(out["status"], "unavailable")
        self.assertEqual(out["unavailable_reason"], "no_matching_routes")
        self.assertIn("[0804]", out["source"]["notice_ja"])
        self.assertEqual(out["routes"], [])
        self.assertEqual((out["returned_routes"], out["embedded_routes"], out["filtered_routes"]), (0, 0, 0))
        self.assertEqual(out["query"]["from"]["name"], "出発町")
        self.assertEqual(out["query"]["to"]["name"], "到着町")
        self.assertEqual(out["query"]["date"], "2026-12-18")
        self.assertEqual(out["query"]["time"], "09:00")
        self.assertFalse(out["query"]["shinkansen"])
        self.assertEqual(out["query"]["seat_preference"], "non-reserved")
        self.assertNotIn("error", out)

    def test_missing_or_conflicting_evidence_never_certifies_no_match(self):
        for html in ("", "<p>[0804]</p>", NO_MATCH.replace("0804", "0805"),
                     NO_MATCH.replace("列車", "駅"), NO_MATCH.replace("マイ・ダイヤ", "エラー"),
                     NO_MATCH.replace("odekakeContents", "unrelated"), NO_MATCH.replace("</font>", ""),
                     NO_MATCH.replace("font", "script"), NO_MATCH.replace("font", "style"),
                     NO_MATCH.replace("center", "template"), NO_MATCH.replace("<center>", "<center hidden>"),
                     NO_MATCH + NO_MATCH,
                     NO_MATCH + HEADING, NO_MATCH + route(), NO_MATCH + form_html(echo=True)):
            with self.subTest(html=html[:100]):
                out, _ = self.query(html.encode())
                self.assertEqual(out["error"]["code"], "source_schema_changed")
                self.assertNotIn("unavailable_reason", out)
        for empty in (results(""), results(route().replace("result_list", "new_layout"))):
            out, _ = self.query(empty)
            self.assertEqual(out["error"]["code"], "source_schema_changed")

    def test_unexpected_parse_failure_keeps_source_and_unknown_state(self):
        with patch.object(transit.mydia.Results, "feed", side_effect=ValueError("private form details")):
            out, _ = self.query(NO_MATCH.encode())
        self.assertEqual(out["error"]["code"], "source_schema_changed")
        self.assertNotIn("private form details", out["error"]["message"])

    def test_time_uncertainty_is_distinct_from_layout_and_no_match(self):
        for arrival in ("00:20", "24:20"):
            overnight = route(1, direct=True).replace("09:10", "23:10").replace("10:20", arrival)
            out, _ = self.query(results(route() + overnight), "--limit", "1")
            self.assertEqual(out["error"]["code"], "date_boundary_unverified")
        for old, new, code in (("09:50", "09:40", "transfer_unverified"),
                               ("10:20", "10:60", "source_schema_changed"),
                               ("10:20", "--:--", "source_schema_changed")):
            with self.subTest(new=new):
                out, _ = self.query(results(route() + route(1).replace(old, new)), "--limit", "1")
                self.assertEqual(out["error"]["code"], code)
                self.assertNotIn("unavailable_reason", out)

    def test_route_with_transfer_and_direct_alternative(self):
        out, forms = self.query(results(route() + route(1, direct=True), transfer_pace="slow"),
                                "--transfer-pace", "slow")
        self.assertEqual(forms[0], {"MODE": "2", "FUNC": "0", "dep_moji": "出発町", "arv_moji": "到着町"})
        self.assertEqual([forms[1][name] for name in ("MODE", "seat", "changetime")], ["3", "3", "2"])
        self.assertEqual(out["embedded_routes"], 2)
        first, second = out["routes"]
        self.assertEqual((first["departure_at"], first["duration_minutes"]), ("2026-12-18T09:10:00+09:00", 70))
        self.assertEqual(first["connection_waits"], [{"station": {"kind": "station", "name": "乗換町"}, "minutes": 10}])
        self.assertEqual(first["legs"][1]["service_ja"], "新幹線テスト２号")
        self.assertIsNone(first["legs"][0]["departure_platform_ja"])
        self.assertEqual(first["fare"]["total_jpy"], 1300)
        self.assertEqual(first["fare"]["child_total_jpy"], 650)
        self.assertEqual(first["fare"]["priced_seat_labels_ja"], ["指定席"])
        self.assertEqual(second["connection_waits"], [])
        self.assertEqual(second["rank"], 2)

    def test_gran_class_preference_with_jr_west_detail(self):
        out, forms = self.query(results(route(), seat="gran-class"), "--seat", "gran-class", "--detail")
        self.assertEqual(forms[1]["seat"], "7")
        self.assertEqual(out["query"]["seat_preference"], "gran-class")
        self.assertEqual(out["routes"][0]["fare"]["priced_seat_labels_ja"], ["指定席"])

    def test_yahoo_rejects_gran_class_before_network(self):
        for options in ([], ["--source", "yahoo"]):
            stderr = io.StringIO()
            with self.subTest(options=options), patch.object(transit, "Client") as client, \
                    contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit):
                transit.main(["route", *JOURNEY, *options, "--seat", "gran-class"])
            self.assertIn("--seat gran-class requires --source jr-west", stderr.getvalue())
            client.assert_not_called()

    def test_unknown_stops_after_first_request(self):
        for first, code in ((form_html(origin="別駅"), "station_selection_required"),
                            (form_html(date="2026-12-19"), "date_unavailable")):
            result, forms = self.query(None, first=first.encode())
            self.assertEqual(len(forms), 1)
            self.assertEqual(result["error"]["code"], code)

    def test_display_limit_does_not_hide_invalid_results(self):
        out, _ = self.query(results(route() + route(1)), "--limit", "1")
        self.assertEqual((out["returned_routes"], out["embedded_routes"]), (1, 2))
        for old, new in (("出発町", "他の駅"), ("到着町", "他の駅"), ("1,300", "??"), ("09:50", "09:39"),
                         ("09:10", "08:59"), ("10:20", "00:20"), ("10:20", "10:22"), ("1回", "0回"),
                         ("09:40", "09:45"), ("09:50", "09:40"), ("[30分]", "[20分]"),
                         (">指定席</strong>", ">自由席</strong>"),
                         ("train_txt", "unknown"), ("result_list1", "result_list0")):
            with self.subTest(mutation=new):
                out, _ = self.query(results(route() + route(1).replace(old, new)), "--limit", "1")
                self.assertEqual(out["state"], "unknown")

    def test_scope_and_conditions(self):
        for data in (b"<html>no data</html>", results(route(), seat="green"),
                     results(route()).replace(b"09:00", b"09:01"), results(route()).replace(b"</table>", b"")):
            out, _ = self.query(data)
            self.assertEqual(out["state"], "unknown")
        out, _ = self.query(results(route().replace("テスト２号", "のぞみ1号"), exclude_nozomi_mizuho=True),
                            "--exclude-nozomi-mizuho")
        self.assertEqual(out["state"], "unknown")

    def test_unsupported_mixes_rejected_before_network(self):
        unsupported = {
            "jr-west": ("--mode arrival", "--transport mixed", "--ticket ic", "--from-code 123",
                        "--to-kind station", "--sort fast", "--no-shinkansen --exclude-nozomi-mizuho"),
            "yahoo": ("--transfer-pace slow", "--exclude-nozomi-mizuho"),
        }
        for source, options in unsupported.items():
            for opts in options:
                with self.subTest(source=source, opts=opts), patch.object(transit, "Client") as client, \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    transit.main(["route", "--source", source, *JOURNEY, *opts.split()])
                client.assert_not_called()
