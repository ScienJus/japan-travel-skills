"""Synthetic JR West CLI pages with per-train seats and grouped supplements."""
import io
import json
import re
import unittest
import urllib.request
from contextlib import redirect_stdout
from unittest.mock import patch

from http_test_support import Response
from test_mydia import JOURNEY, results
from test_mydia_form import form_html
import transit


LABELS = {"7": "グランクラス", "1": "グリーン席", "3": "指定席", "9": "自由席"}
GRADE = {"reserved": "3", "non-reserved": "9", "green": "1", "gran-class": "7"}
SINGLE = {"1": (1500, 1250), "3": (830, 410), "9": (510, 250)}
SHARED = {"7": (6500, 5150), "1": (3100, 2440), "3": (1600, 800), "9": (1600, 800)}


def attribute(**fields):
    return json.dumps(fields, ensure_ascii=False, separators=(",", ":"))


def amounts(adult, child):
    return (f'<span class="price">{adult:,}</span>円<br>'
            f'<span class="price_child_wrap">こども<span class="price_child">{child:,}</span>円</span>')


def supplement(group, charges, grade):
    data = attribute(group_no=group, ryoukin=[
        dict(grade=g, fdv=g, a_charge=a, c_charge=c) for g, (a, c) in charges.items()])
    options = "".join(f'<option value="{g}"{" selected" if g == grade else ""}>{LABELS[g]}</option>'
                      for g in charges)
    return f"""<td class="bracket_none w75"><div __ryoukin_data='{data}'>
        <select name="select2">{options}</select>料金券<br>{amounts(*charges[grade])}</div></td>"""


def train(group, grade, cells="", *, express=False, starts=False, gran=False):
    seats = {**LABELS, "7": "グランクラス(飲料・軽食なし)" if gran else "グリーン席"}
    if express:
        seats["9"] = "指定席"
    data = attribute(group_no=group, seat=[dict(grade=g, seat=name) for g, name in seats.items()])
    service = "特急テスト号（全車指定席）" if express else "新幹線テスト号"
    marker = "＜当駅始発＞<br>" if starts else ""
    return f"""<tr class="dot_line"><td class="first">[20分]</td>
        <td class="train_name">{marker}<span class="train_txt">{service}</span></td>
        <td class="right"><table class="unchinkubun"><tbody><tr><td>
        <strong __seat_data='{data}'>{seats[grade]}</strong></td></tr></tbody></table></td>{cells}</tr>"""


def transfer(number, clocks, cells=""):
    return f"""<tr class="staion_change"><td class="time h89" rowspan="3">{clocks}</td>{cells}</tr>
        <tr class="staion_change"><td class="station_name md"><span class="station_txt">乗換町{number}</span></td></tr>
        <tr class="staion_change"><td class="dp"></td></tr>"""


def fares_page(legs=2, seat="reserved", index=0):
    """One result table. Fare amounts may sit on transfer rows, not just train rows."""
    grade = GRADE[seat]
    base = f'<td class="bracket_none w80">乗車券<br>{amounts(2400, 1200)}</td>'
    rows = []
    adult, child = 2400, 1200
    if legs in (1, 3):
        rows.append(train(0, grade, (base if legs == 1 else "") + supplement(0, SINGLE, grade), starts=True))
        adult += SINGLE[grade][0]
        child += SINGLE[grade][1]
    if legs == 3:
        rows.append(transfer(1, "09:30<br>09:40"))
    if legs in (2, 3):
        group = legs - 2
        rows.append(train(group, grade, base if legs == 3 else "", express=True))
        charges = (base if legs == 2 else "") + supplement(group, SHARED, grade)
        rows.append(transfer(legs - 1, "09:30<br>09:40" if legs == 2 else "10:00<br>10:10", charges))
        rows.append(train(group, grade, starts=True, gran=True))
        adult += SHARED[grade][0]
        child += SHARED[grade][1]
    duration, arrival = {1: ("20分", "09:30"), 2: ("50分", "10:00"), 3: ("1時間20分", "10:30")}[legs]
    return f"""<table class="result_list" id="result_list{index}"><tr><td class="td_case">
        <dl class="result_case clearfix"><dt>所要時間:</dt><dd>{duration}</dd>
        <dt>合計金額:</dt><dd><span class="_total_price">{adult:,}</span>円
        <p class="child_price">こども<span class="_total_price_child">{child:,}</span>円</p></dd>
        <dt>乗換:</dt><dd><span>{legs - 1}</span>回</dd></dl></td></tr><tr><td>
        <table class="result_mydia"><tr class="staion_start"><td class="time h65">09:10</td>
        <td class="station_name"><span class="station_txt">出発町</span></td></tr>
        {''.join(rows)}
        <tr class="staion_arrival"><td class="time h65">{arrival}</td>
        <td class="station_name"><span class="station_txt">到着町</span></td></tr></table></td></tr></table>"""


class MydiaFareTests(unittest.TestCase):
    def query(self, page, seat="reserved", detail=True):
        responses = [Response(form_html().encode()), Response(results(page, seat=seat))]
        args = ["route", "--source", "jr-west", *JOURNEY, "--seat", seat]
        if detail:
            args.append("--detail")
        with patch.object(urllib.request.OpenerDirector, "open", side_effect=responses) as send, \
                patch("transit_transport.time.sleep"), redirect_stdout(io.StringIO()) as output:
            status = transit.main(args)
        data = json.loads(output.getvalue())
        self.assertEqual(status, 0, data.get("error"))
        self.assertEqual(send.call_count, 2)
        self.assertEqual(data["usage"]["http_requests"], 2)
        return data["routes"]

    def test_direct_special_rapid_with_only_a_base_fare_leaves_seats_unknown(self):
        price = amounts(780, 390)
        page = f"""<table class="result_list" id="result_list0"><tr><td>
            <dl class="result_case"><dt>所要時間:</dt><dd>23分</dd>
            <dt>合計金額:</dt><dd>{price}</dd><dt>乗換:</dt><dd>0回</dd></dl>
            <table class="result_mydia">
            <tr><td class="time">09:11</td><td><span class="station_txt">出発町</span></td></tr>
            <tr><td class="first">[23分]</td><td class="train_name"><span class="train_txt">新快速テスト線</span></td>
            <td class="bracket_none">乗車券<br>{price}</td></tr>
            <tr><td class="time">09:34</td><td><span class="station_txt">到着町</span></td></tr>
            </table></td></tr></table>"""
        route, = self.query(page)
        leg, = route["legs"]
        self.assertEqual(route["transfers"], 0)
        self.assertIsNone(leg["seat_label_ja"])
        self.assertEqual(leg["seat_options_ja"], [])
        self.assertIsNone(leg["has_non_reserved"])
        self.assertIsNone(leg["reserved_only"])
        self.assertIsNone(leg["matches_seat_preference"])
        fare = route["fare"]
        self.assertEqual(fare["base_fares"], [{"leg_numbers": [1], "adult_jpy": 780, "child_jpy": 390}])
        self.assertEqual(fare["supplement_groups"], [])
        self.assertEqual(fare["priced_seat_labels_ja"], [])
        self.assertEqual(fare["seat_comparison"], [
            {"preference": "reserved", "basis": "published", "total_jpy": 780, "child_total_jpy": 390,
             "leg_seats_ja": [None], "matches_all_legs": None}])

    def test_direct_and_shared_supplements_are_scoped_to_each_alternative(self):
        routes = self.query("".join(fares_page(n, index=n - 1) for n in (1, 2, 3)))
        self.assertEqual(len(routes), 3)
        for route, groups, totals, green in zip(
                routes, ([[1]], [[1, 2]], [[1], [2, 3]]),
                ((3230, 1610), (4000, 2000), (4830, 2410)),
                ((3900, 2450), (5500, 3640), (7000, 4890))):
            fare = route["fare"]
            self.assertEqual([g["leg_numbers"] for g in fare["supplement_groups"]], groups)
            self.assertEqual(len(fare["base_fares"]), 1)
            self.assertEqual((fare["total_jpy"], fare["child_total_jpy"]), totals)
            comparison = {x["preference"]: x for x in fare["seat_comparison"]}
            for pref, price, basis in (("reserved", totals, "published"), ("green", green, "calculated")):
                quote = comparison[pref]
                self.assertEqual((quote["total_jpy"], quote["child_total_jpy"]), price)
                self.assertEqual(quote["basis"], basis)
                self.assertIs(quote["matches_all_legs"], True)
        self.assertEqual(routes[0]["legs"][0]["seat_label_ja"], "指定席")
        self.assertIs(routes[0]["legs"][0]["starts_here"], True)

    def test_non_reserved_preference_can_price_a_reserved_leg_in_a_shared_group(self):
        route, = self.query(fares_page(seat="non-reserved"), seat="non-reserved", detail=False)
        express, onward = route["legs"]
        self.assertEqual(express["seat_label_ja"], "指定席")
        self.assertCountEqual(express["seat_options_ja"], ["指定席", "グリーン席"])
        self.assertIs(express["has_non_reserved"], False)
        self.assertIs(express["reserved_only"], True)
        self.assertIs(express["matches_seat_preference"], False)
        self.assertIsNone(express["starts_here"])
        self.assertEqual(onward["seat_label_ja"], "自由席")
        self.assertIs(onward["has_non_reserved"], True)
        self.assertIs(onward["reserved_only"], False)
        self.assertIs(onward["matches_seat_preference"], True)
        self.assertIs(onward["starts_here"], True)
        quotes = {x["preference"]: x for x in route["fare"]["seat_comparison"]}
        self.assertNotIn("base_fares", route["fare"])
        self.assertNotIn("supplement_groups", route["fare"])
        published = quotes["non-reserved"]
        self.assertEqual(published["leg_seats_ja"], ["指定席", "自由席"])
        self.assertIs(published["matches_all_legs"], False)
        self.assertEqual(published["basis"], "published")
        self.assertEqual(published["total_jpy"], 4000)
        self.assertEqual(quotes["reserved"]["leg_seats_ja"], ["指定席", "指定席"])
        self.assertEqual(quotes["reserved"]["total_jpy"], 4000)
        self.assertEqual(quotes["gran-class"]["total_jpy"], 8900)
        self.assertIs(quotes["gran-class"]["matches_all_legs"], False)

    def test_gran_class_can_map_to_green_and_keep_the_exact_onward_class(self):
        route, = self.query(fares_page(seat="gran-class"), seat="gran-class")
        express, onward = route["legs"]
        self.assertEqual(express["seat_label_ja"], "グリーン席")
        self.assertIs(express["matches_seat_preference"], False)
        self.assertEqual(onward["seat_label_ja"], "グランクラス(飲料・軽食なし)")
        self.assertIs(onward["matches_seat_preference"], True)
        self.assertEqual((route["fare"]["total_jpy"], route["fare"]["child_total_jpy"]), (8900, 6350))

    def test_comparisons_require_a_confirmed_price_in_every_group(self):
        route, = self.query(fares_page(3))
        fare = route["fare"]
        quotes = {x["preference"]: x for x in fare["seat_comparison"]}
        self.assertNotIn("gran-class", quotes)
        self.assertEqual(quotes["non-reserved"]["leg_seats_ja"], ["自由席", "指定席", "自由席"])
        self.assertEqual((quotes["non-reserved"]["total_jpy"], quotes["non-reserved"]["child_total_jpy"]),
                         (4510, 2250))
        self.assertEqual(fare["base_fares"], [{"leg_numbers": [1, 2, 3], "adult_jpy": 2400, "child_jpy": 1200}])
        self.assertEqual(fare["supplement_groups"], [
            {"leg_numbers": [1], "adult_jpy": 830, "child_jpy": 410},
            {"leg_numbers": [2, 3], "adult_jpy": 1600, "child_jpy": 800}])
        self.assertEqual([s["starts_here"] for s in route["legs"]], [True, None, True])

    def test_missing_total_keeps_trains_without_guessing_prices_from_details(self):
        page = re.sub(r"<dt>合計金額:.*?</dd>", "", fares_page(), flags=re.S)
        unknown, priced = self.query(page + fares_page(1, index=1))
        self.assertEqual(unknown["duration_minutes"], 50)
        self.assertEqual(len(unknown["legs"]), 2)
        self.assertIsNone(unknown["fare"]["total_jpy"])
        self.assertIsNone(unknown["fare"]["child_total_jpy"])
        self.assertIsNone(unknown["fare"]["base_fares"])
        self.assertEqual(unknown["fare"]["seat_comparison"], [])
        self.assertEqual(priced["fare"]["total_jpy"], 3230)

    def test_missing_child_total_never_produces_derived_child_quotes(self):
        page = re.sub(r'<p class="child_price">.*?</p>', "", fares_page())
        route, = self.query(page)
        prices = route["fare"]["seat_comparison"]
        self.assertEqual(len(prices), 4)
        self.assertTrue(all(q["child_total_jpy"] is None for q in prices))

    def test_missing_express_seat_must_not_shorten_the_joint_supplement(self):
        self.assert_published_only(fares_page().replace("__seat_data", "missing", 1))

    def test_conflicting_preference_codes_cannot_establish_free_seating(self):
        page = fares_page(1).replace('"grade":"9","seat":"自由席"', '"grade":"3","seat":"自由席"')
        route, = self.query(page)
        leg, = route["legs"]
        self.assertEqual(leg["seat_options_ja"], ["指定席"])
        self.assertIsNone(leg["has_non_reserved"])
        self.assertIsNone(leg["reserved_only"])
        self.assertIsNone(route["fare"]["supplement_groups"])

    def assert_published_only(self, page, expected=(4000, 2000)):
        route, = self.query(page)
        fare = route["fare"]
        self.assertEqual((fare["total_jpy"], fare["child_total_jpy"]), expected)
        self.assertIsNone(fare["supplement_groups"])
        only, = fare["seat_comparison"]
        self.assertEqual(only["basis"], "published")
        self.assertEqual((only["total_jpy"], only["child_total_jpy"]), expected)

    def test_missing_or_unmatched_group_retains_only_published_fares(self):
        page = fares_page(3)
        for bad in (page.replace("__ryoukin_data=", "missing=", 1),
                    page.replace('"group_no":1,"ryoukin"', '"group_no":4,"ryoukin"', 1)):
            self.assertNotEqual(page, bad)
            self.assert_published_only(bad, (4830, 2410))

    def test_equal_prices_do_not_prove_the_selected_seat_mapping(self):
        # Both grades cost the same. The onward train offers both labels but only one matches grade 3.
        page = fares_page()
        head, tail = page.rsplit(">指定席</strong>", 1)
        self.assert_published_only(head + ">自由席</strong>" + tail)

    def test_inconsistent_visible_fares_and_invalid_selectors_do_not_generate_quotes(self):
        page = fares_page()
        for old, new in (
                ('class="price">2,400', 'class="price">2,410'),
                ('class="price_child">1,200', 'class="price_child">1,210'),
                ('class="price">1,600', 'class="price">1,650'),
                ('class="price_child">800', 'class="price_child">810'),
                ('<span class="price">1,600</span>', '<span class="price">1,600</span>' * 2),
                ('class="price">1,600', 'class="price">1,6'),
                ('value="3" selected', 'value="3"'),
                ('value="3" selected', 'value="8" selected'),
                ('value="1">グリーン席', 'value="1">指定席'),
                ('value="1">グリーン席', 'value="1" disabled>グリーン席'),
                ('value="9">自由席', 'value="9" disabled>自由席'),
                ('value="9">自由席', 'value="9" selected>自由席')):
            with self.subTest(new=new):
                self.assertEqual(page.count(old), 1)
                self.assert_published_only(page.replace(old, new))

    def test_duplicate_or_invalid_charge_records_do_not_generate_quotes(self):
        marker = "__ryoukin_data='"
        head, rest = fares_page().split(marker)
        encoded, tail = rest.split("'", 1)
        data = json.loads(encoded)
        rows = data["ryoukin"]
        for case, mutation in (
                ("duplicate", rows + [rows[0]]),
                ("missing-selected", [item for item in rows if item["grade"] != "3"]),
                ("unknown-grade", [dict(rows[0], grade="8", fdv="8"), *rows[1:]]),
                ("negative-price", [dict(rows[0], a_charge=-1), *rows[1:]]),
                ("boolean-price", [dict(rows[0], c_charge=True), *rows[1:]]),
                ("fractional-price", [dict(rows[0], a_charge=1.5), *rows[1:]])):
            with self.subTest(case=case):
                changed = attribute(group_no=data["group_no"], ryoukin=mutation)
                self.assert_published_only(head + marker + changed + "'" + tail)
