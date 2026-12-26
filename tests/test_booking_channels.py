"""HTTP 400 alone cannot establish whether a restaurant offers English booking."""
import restaurant_test_support
import json
import unittest

from tabelog_client.cli import run
from tabelog_client.parsers import parse_detail
from tabelog_client.service import Tabelog
from tabelog_client.transport import Client

ID = '17000001'
EN = f'https://tabelog.com/en/ishikawa/A1701/A170101/{ID}/'
RESOLVER = f'https://tabelog.com/en/rstdtl/{ID}/'
DAY = '2099-12-01'
LISTING = f'''<html lang="en"><head><link rel="canonical" href="{EN}"></head>
<body><h2 class="rdheader-rstname">Example</h2>
<table class="rstinfo-table"><tr><th>Reservation availability</th>
<td><p class="rstinfo-table__reserve-status">Reservations available</p></td></tr></table>
<div class="rstdtl-side-yoyaku"><div class="rstdtl-sidebar__wrap"></div></div>
</body></html>'''
ENABLED = LISTING.replace('</div></div>', '<div id="js-booking-params"></div></div></div>')
UNKNOWN = LISTING.replace('rstdtl-sidebar__wrap', 'changed')
CALENDAR = {'list': [{'year': 2099, 'month': 12, 'day': 1, 'available': 2}]}
SLOTS = {'base_date': {'year': 2099, 'month': 12, 'day': 1}, 'members': 2,
         'selection': {'1': {'time': '19:00'}}}


def client_for(calls, listing=LISTING, calendar=CALENDAR, slots=SLOTS):
    def read(url):
        calls.append(url)
        if url in (EN, RESOLVER):
            url, body = EN, listing
        elif 'date_with_status' in url:
            body = calendar
        elif 'find_vacancy/' in url:
            body = slots
        else:
            raise AssertionError(url)
        if isinstance(body, int):
            return {'url': url, 'body': '{}', 'http_status': body}
        return {'url': url, 'body': body if isinstance(body, str) else json.dumps(body), 'http_status': 200}
    return Client(reader=read, delay_min_ms=0, delay_max_ms=0)


def query(*args, **responses):
    calls = []
    output = run(list(args), create_client=lambda **_: client_for(calls, **responses))['output']
    return output, calls


class BookingEntryTests(unittest.TestCase):
    def test_reservations_accepted_without_online_entry_skips_inventory(self):
        for args in (['channel', EN], ['calendar', EN], ['calendar', EN, '--date', DAY],
                     ['slots', EN, '--date', DAY], ['slots', EN, '--date', DAY, '--people', '2'],
                     ['availability', EN.replace('/en/', '/'), '--from', DAY, '--to', '2099-12-03']):
            with self.subTest(args=args):
                output, calls = query(*args)
                self.assertEqual(calls, [EN])
                self.assertEqual(output['status'], 'ok')
                data = output['data']
                self.assertEqual(data['reason'], 'english_booking_not_offered')
                self.assertFalse(data['availability_checked'])
                if args[0] == 'slots':
                    self.assertIsNone(data['offered_times'])
                if args[0] == 'availability':
                    self.assertEqual(len(data['dates']), 3)
                    for row in data['dates']:
                        self.assertEqual(row['status'], 'unknown')
                        self.assertIsNone(row['matching_times'])

    def test_uncertain_or_conflicting_page_does_not_rule_out_booking(self):
        action = '<script type="application/ld+json">{"@type":"Restaurant","potentialAction":{"@type":"ReserveAction"}}</script>'
        for html in (UNKNOWN, ENABLED, LISTING.replace('Reservations available', 'Ask'),
                     LISTING.replace(EN, EN + 'other/'), LISTING.replace('lang="en"', 'lang="ja"'),
                     LISTING + action, LISTING + '<script type="application/ld+json">{</script>',
                     LISTING + '<div data-booking-enabled="1"></div>'):
            self.assertNotIn('booking_entry', parse_detail(html, {'id': ID}, EN))

    def test_widget_still_requires_calendar_and_slot_evidence(self):
        output, calls = query('availability', EN, '--date', DAY, '--people', '2', listing=ENABLED)
        self.assertEqual(output['data']['dates'][0]['matching_times'], ['19:00'])
        self.assertEqual(len(calls), 3)
        output, _ = query('channel', EN, listing=ENABLED, calendar=400)
        self.assertEqual(output['data']['tabelog_online'], 'unknown')
        self.assertEqual(output['data']['error']['http_status'], 400)

    def test_verified_empty_selection_is_distinct_from_unchecked(self):
        output, _ = query('slots', EN, '--date', DAY, '--people', '2', listing=ENABLED, slots={**SLOTS, 'selection': {}})
        self.assertEqual(output['data']['offered_times'], [])

    def test_cached_id_skips_inventory_without_another_lookup(self):
        calls = []
        app = Tabelog(client_for(calls))
        app.detail(EN)
        self.assertFalse(app.availability(ID, DAY, people=2)['availability_checked'])
        self.assertEqual(calls, [EN])

    def test_numeric_id_checks_listing_once_after_400_and_stops_before_daily_queries(self):
        for args in (['availability', ID, '--from', DAY, '--to', '2099-12-03'],
                     ['calendar', ID], ['slots', ID, '--date', DAY, '--people', '2']):
            output, calls = query(*args, calendar=400, slots=400)
            self.assertEqual(output['status'], 'partial')
            self.assertEqual(output['data']['error']['http_status'], 400)
            self.assertEqual(output['data']['tabelog_online'], 'not_offered')
            self.assertEqual(calls[1:], [RESOLVER])

    def test_400_alone_never_rules_out_booking(self):
        for html in (UNKNOWN, ENABLED):
            output, calls = query('slots', ID, '--date', DAY, '--people', '2', listing=html, slots=400)
            self.assertEqual(output['status'], 'error')
            self.assertEqual(output['error']['http_status'], 400)
            self.assertEqual(len(calls), 2)

    def test_diagnostic_denial_preserves_both_errors(self):
        output, calls = query('availability', ID, '--date', DAY, listing=403, calendar=400)
        self.assertEqual(len(calls), 2)
        self.assertEqual(output['error']['code'], 'access_denied')
        self.assertEqual(output['error']['inventory_error']['http_status'], 400)

    def test_denial_stops_before_further_reads(self):
        for status in (401, 403, 429, 503):
            output, calls = query('availability', ID, '--date', DAY, calendar=status)
            self.assertEqual(len(calls), 1)
            self.assertEqual(output['status'], 'partial')
            output, calls = query('availability', EN, '--date', DAY, listing=status)
            self.assertEqual(calls, [EN])
            self.assertEqual(output['error']['http_status'], status)
