"""Offline visual-handoff records, safe embedding and installed-helper behavior."""

import copy
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/japan-travel-visuals"
SPEC = importlib.util.spec_from_file_location("render_plan", SKILL / "scripts/render_plan.py")
RENDERER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDERER)


def fixture():
    return json.loads((SKILL / "examples/kyoto-nara-demo.json").read_text(encoding="utf-8"))


class EmbeddedData(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.collect = False
        self.parts = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.collect = tag == "script" and dict(attrs).get("id") == "plan-data"

    def handle_endtag(self, tag):
        if tag == "script":
            self.collect = False

    def handle_data(self, data):
        if self.collect:
            self.parts.append(data)

    def plan(self):
        return json.loads("".join(self.parts))


class PlanRenderingTests(unittest.TestCase):
    def test_html_and_presentation_handoff_keep_the_same_complete_snapshot(self):
        plan = fixture()
        plan["revision"] = "revised-example"
        plan["days"][0]["date"] = "2027-04-09"
        html = RENDERER.render_html(plan)
        brief = RENDERER.presentation_brief(plan)
        records = brief.split("## Plan records\n\n```json\n", 1)[1].rsplit("\n```", 1)[0]
        self.assertEqual(EmbeddedData(html).plan(), plan)
        self.assertEqual(EmbeddedData(RENDERER.render_html(plan, "daily")).plan(), plan)
        self.assertEqual(json.loads(records), plan)

    def test_peer_links_are_optional_sibling_pages(self):
        plan = fixture()
        self.assertIn('data-peer=""', RENDERER.render_html(plan, "daily"))
        self.assertIn('data-peer="my-map.html"', RENDERER.render_html(plan, "daily", "my-map.html"))
        for value in ("../map.html", "/map.html", "https://example.org/map.html", 'a"b.html'):
            with self.subTest(peer=value), self.assertRaises(RENDERER.PlanError):
                RENDERER.render_html(plan, "daily", value)

    def test_positions_are_optional_and_bounded_by_the_days_visits(self):
        plan = fixture()
        leg = plan["legs"][0]
        day = next(day for day in plan["days"] if day["id"] == leg["day_id"])
        del leg["before_visit"]
        RENDERER.validate(plan)
        leg["before_visit"] = len(day["visits"]) + 1
        RENDERER.validate(plan)
        for value in (True, 0, len(day["visits"]) + 2, "2"):
            leg["before_visit"] = value
            with self.subTest(value=value), self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(plan)

    def test_html_language_and_accessibility_labels_are_available_before_javascript(self):
        plan = fixture()
        for lang, label in (("en", "Zoom in"), ("zh-CN", "放大"), ("ja", "拡大")):
            with self.subTest(language=lang):
                plan["language"] = lang
                html = RENDERER.render_html(plan)
                self.assertIn('<html lang="{}">'.format(lang), html)
                self.assertIn('aria-label="{}"'.format(label), html)
                self.assertEqual(EmbeddedData(html).plan(), plan)

    def test_external_text_cannot_break_out_of_embedded_data_or_replace_template_slots(self):
        plan = fixture()
        hostile = '</script><script>alert("fixture")</script> @@SCRIPT@@ & \u2028'
        plan["title"] = hostile
        plan["places"][0]["notes"] = hostile
        html = RENDERER.render_html(plan)
        self.assertNotIn('</script><script>alert', html)
        self.assertEqual(EmbeddedData(html).plan(), plan)
        self.assertIn("script-src 'sha256-", html)

    def test_unknown_coordinates_are_preserved_without_geocoding(self):
        plan = fixture()
        for place in plan["places"]:
            place.pop("coordinates", None)
        self.assertEqual(EmbeddedData(RENDERER.render_html(plan)).plan(), plan)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            source.write_text(json.dumps(plan), encoding="utf-8")
            result = subprocess.run([sys.executable, str(SKILL / "scripts/render_plan.py"),
                                     "--input", str(source), "--output", str(source.with_suffix(".html"))],
                                    capture_output=True, text=True, check=True, timeout=10)
            self.assertEqual(json.loads(result.stdout), {
                "status": "list_only", "format": "html", "network_requests": 0,
                "map_coverage": {"located": 0, "total": 11, "days_without_points": [1, 2, 3]},
            })

    def test_map_coverage_counts_distinct_stops_including_legs_and_bases(self):
        plan = fixture()
        # On day two the hotel is only the overnight base and Kyoto Station
        # appears only as a leg endpoint. Neither is a scheduled visit.
        day = plan["days"][1]
        base = day["base_place_id"]
        station = "kyoto-station"
        self.assertTrue({base, station}.isdisjoint(v["place_id"] for v in day["visits"]))
        by_id = {place["id"]: place for place in plan["places"]}
        station_point = by_id[station]["coordinates"]
        for place in plan["places"]:
            place.pop("coordinates", None)
        for place_id, point in ((base, {"lat": 34.985, "lon": 135.759}), (station, station_point)):
            with self.subTest(place_id=place_id):
                by_id[place_id]["coordinates"] = point
                RENDERER.validate(plan)
                coverage = RENDERER.map_coverage(plan)
                self.assertNotIn(2, coverage["days_without_points"])
                self.assertEqual(coverage["located"], 1)
                del by_id[place_id]["coordinates"]

    def test_supplied_coordinates_need_only_latitude_and_longitude(self):
        plan = fixture()
        place = plan["places"][0]
        place.update(evidence="unverified", sources=[], coordinates={"lat": 35.03, "lon": 135.73})
        self.assertEqual(EmbeddedData(RENDERER.render_html(plan)).plan(), plan)
        for axis in ("lat", "lon"):
            invalid = copy.deepcopy(plan)
            del invalid["places"][0]["coordinates"][axis]
            with self.subTest(axis=axis), self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(invalid)

    def test_text_limits_include_surrounding_whitespace(self):
        plan = fixture()
        plan["notice"] = " " * 1999 + "x"
        self.assertEqual(EmbeddedData(RENDERER.render_html(plan)).plan(), plan)
        for value in (" " * 2000 + "x", "x" + " " * 2000, " " * 2000):
            plan["notice"] = value
            with self.subTest(length=len(value)), self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(plan)

    def test_coordinate_bounds_types_and_optional_metadata_are_validated(self):
        for field, value in (("lat", True), ("lat", float("nan")), ("lat", 135),
                             ("lon", -181), ("lat", 10 ** 400), ("checked_on", "not-a-date"),
                             ("source_url", "javascript:fixture"), ("precision", "")):
            plan = fixture()
            plan["places"][0]["coordinates"][field] = value
            with self.subTest(field=field), self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(plan)

    def test_invalid_place_day_and_leg_relationships_are_rejected(self):
        mutations = [
            lambda p: p["places"].append(copy.deepcopy(p["places"][0])),
            lambda p: p["days"][0]["visits"][0].update(place_id="unknown"),
            lambda p: p["days"][0].update(base_place_id="kyoto-station"),
            lambda p: p["days"][1].update(city_ids=["nara"]),
            lambda p: p["days"][1].update(date=p["days"][0]["date"]),
            lambda p: p["days"][0]["leg_ids"].append("outbound"),
            lambda p: p["days"][1]["leg_ids"].append("unknown"),
            lambda p: p["legs"][0].update(day_id="day-3"),
            lambda p: p["places"][0].update(city_id=[]),
        ]
        for index, mutate in enumerate(mutations):
            plan = fixture()
            mutate(plan)
            with self.subTest(case=index), self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(plan)

    def test_role_does_not_promote_evidence_and_verification_needs_sources(self):
        plan = fixture()
        place = plan["places"][0]
        place.update(role="fixed", evidence="unverified", sources=[])
        self.assertEqual(RENDERER.validate(plan)["places"][0]["evidence"], "unverified")
        place["evidence"] = "verified"
        with self.assertRaises(RENDERER.PlanError):
            RENDERER.validate(plan)

    def test_credential_urls_and_unexpected_private_fields_are_rejected(self):
        for mutate in (lambda p: p.update(booking_reference="synthetic-value"),
                       lambda p: p["places"][0]["sources"][0].update(url="https://" + "user:fixture" + "@example.org/")):
            plan = fixture()
            mutate(plan)
            with self.assertRaises(RENDERER.PlanError):
                RENDERER.validate(plan)

    def test_existing_output_and_source_tree_are_protected(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "existing.html"
            output.write_text("preserve existing file")
            with self.assertRaises(FileExistsError):
                RENDERER.write_output(fixture(), output, "html")
            self.assertEqual(output.read_text(), "preserve existing file")
            for target in (ROOT / "new-guide.html", SKILL / "new-guide.html"):
                with self.subTest(target=target.name), self.assertRaises(RENDERER.PlanError):
                    RENDERER.write_output(fixture(), target, "html")
                self.assertFalse(target.exists())

    def test_invalid_cli_input_reports_no_values_or_local_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            private = "fixture-private-" + "q" * 30
            plan = fixture()
            plan["booking_reference"] = private
            source = path / "input.json"
            source.write_text(json.dumps(plan), encoding="utf-8")
            output = path / "guide.html"
            result = subprocess.run([sys.executable, str(SKILL / "scripts/render_plan.py"),
                                     "--input", str(source), "--output", str(output)],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["reason"], "invalid_plan_or_output")
            self.assertIn("unexpected fields", json.loads(result.stdout)["detail"])
            self.assertNotIn("booking_reference", result.stdout)
            self.assertNotIn(private, result.stdout + result.stderr)
            self.assertNotIn(temporary, result.stdout + result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
