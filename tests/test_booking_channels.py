"""Booking channels are specific to a listing language, independent of seats."""
import restaurant_test_support
import json
import unittest

from tabelog_client.cli import run
from tabelog_client.parsers import parse_detail
from tabelog_client.service import Tabelog
from tabelog_client.transport import Client

ID = '17000001'
EN = f'https://tabelog.com/en/ishikawa/A1701/A170101/{ID}/'
JA = EN.replace('/en/', '/')
DAY = '2099-12-01'
CALENDAR = {'list': [{'year': 2099, 'month': 12, 'day': 1, 'available': 2}]}
SLOTS = {'base_date': {'year': 2099, 'month': 12, 'day': 1}, 'members': 2,
         'selection': {'1': {'time': '19:00'}}}


def listing(url=EN, enabled=False, policy=None, extra=''):
    lang, label, default = ('en', 'Reservation availability', 'Reservations available') if url == EN else ('ja', '予約可否', '予約可')
    controls = '' if lang == 'en' else '''
        <div class="rstdtl-side-yoyaku__action"><span class="rstdtl-side-yoyaku__tel"></span></div>'''
    if enabled:
        controls = f'''
        <div id="js-booking-params" data-rst-id="{ID}" data-booking-enabled="1"></div>
        <div class="rstdtl-side-yoyaku__booking"><div class="rstdtl-side-yoyaku__calendar"></div></div>'''
    return f'''<html lang="{lang}"><head><link rel="canonical" href="{url}"></head>
    <body><h2 class="rdheader-rstname">Example</h2>
    <table class="rstinfo-table"><tr><th>{label}</th>
    <td><p class="rstinfo-table__reserve-status">{policy or default}</p></td></tr>{extra}</table>
    <div class="rstdtl-side-yoyaku"><div class="rstdtl-sidebar__wrap">{controls}</div></div>
    </body></html>'''


def client_for(calls, en=listing(), ja=listing(JA), calendar=CALENDAR, slots=SLOTS):
    def read(url):
        calls.append(url)
        if '/en/rstdtl/' in url:
            url = EN
        if url in (EN, JA):
            body = en if url == EN else ja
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


class ChannelTests(unittest.TestCase):
    def test_policy_without_controls_skips_inventory_for_all_commands(self):
        for args in (['calendar', EN], ['calendar', EN, '--date', DAY], ['slots', EN, '--date', DAY],
                     ['slots', EN, '--date', DAY, '--people', '2'],
                     ['availability', JA, '--from', DAY, '--to', '2099-12-03', '--people', '2']):
            with self.subTest(args=args):
                output, calls = query(*args)
                self.assertEqual(calls, [EN, JA])
                data = output['data']
                self.assertTrue(data['reservation_accepted'])
                self.assertEqual(data['reason'], 'english_booking_not_offered')
                self.assertEqual(data['channels']['ja']['status'], 'not_offered')
                self.assertFalse(data['availability_checked'])
                self.assertEqual(data['coverage'], 'not_queried')
                if args[0] == 'slots':
                    self.assertIsNone(data['offered_times'])
                if args[0] == 'availability':
                    self.assertEqual(len(data['dates']), 3)
                    self.assertEqual(data['query_plan']['slot_queries'], 0)
                    for row in data['dates']:
                        self.assertEqual(row['status'], 'unknown')
                        self.assertIsNone(row['matching_times'])

    def test_no_reservations_is_distinct_and_needs_no_second_lookup(self):
        output, calls = query('availability', EN, '--date', DAY, en=listing(policy='Reservations not accepted'))
        self.assertEqual(calls, [EN])
        self.assertEqual(output['data']['reason'], 'reservations_not_accepted')

    def test_japanese_only_and_listed_links_do_not_trigger_inventory_or_external_requests(self):
        extra = '''<tr><th>Website</th><td><a href="https://www.tablecheck.com/shops/example/reserve">Reserve</a>
          <a href="https://r.gnavi.co.jp/example/plan-reserve/001/">Plan</a></td></tr>'''
        output, calls = query('channel', EN, en=listing(extra=extra), ja=listing(JA, enabled=True))
        self.assertEqual(calls, [EN, JA])
        data = output['data']
        self.assertEqual(data['tabelog_online'], 'not_offered')
        self.assertEqual(data['channels']['ja'], {'status': 'confirmed', 'url': JA})
        self.assertEqual([link['platform'] for link in data['alternative_links']], ['tablecheck', 'gurunavi'])

    def test_enabled_channel_still_checks_real_slots(self):
        output, calls = query('availability', EN, '--date', DAY, '--people', '2', en=listing(enabled=True))
        self.assertEqual(output['data']['dates'][0]['matching_times'], ['19:00'])
        self.assertEqual(len(calls), 3)
        self.assertNotIn(JA, calls)

    def test_uncertain_layouts_are_not_negative_evidence(self):
        for html in (listing(extra='<script type="application/ld+json">{</script>'),
                     listing(policy='Ask'), listing().replace('rstdtl-sidebar__wrap', 'changed'),
                     listing().replace(EN, JA), listing().replace('lang="en"', 'lang="ja"'),
                     listing(enabled=True).replace('data-rst-id="17000001"', 'data-rst-id="17000002"'),
                     listing(enabled=True, policy='Reservations unavailable'),
                     listing(extra='<script type="application/ld+json">{"@type":"Restaurant","potentialAction":{"@type":"ReserveAction"}}</script>')):
            self.assertEqual(parse_detail(html, {'id': ID}, EN)['booking_entry'], 'unknown')

    def test_unknown_listing_uses_calendar_evidence_and_keeps_errors(self):
        output, calls = query('channel', EN, en=listing(policy='Ask'))
        self.assertEqual(output['data']['tabelog_online'], 'confirmed')
        self.assertEqual(len(calls), 2)
        output, calls = query('channel', EN, en=listing(policy='Ask'), calendar=400)
        self.assertEqual(output['status'], 'partial')
        self.assertEqual(output['data']['tabelog_online'], 'unknown')
        self.assertEqual(output['data']['error']['http_status'], 400)

    def test_cached_id_avoids_resolver_and_inventory(self):
        calls = []
        app = Tabelog(client_for(calls))
        app.detail(EN)
        self.assertFalse(app.availability(ID, DAY, people=2)['availability_checked'])
        self.assertEqual(calls, [EN, JA])

    def test_numeric_id_diagnoses_400_once_without_daily_fanout(self):
        for args in (['availability', ID, '--from', DAY, '--to', '2099-12-03'],
                     ['calendar', ID], ['slots', ID, '--date', DAY, '--people', '2']):
            output, calls = query(*args, calendar=400, slots=400)
            self.assertEqual(output['status'], 'partial')
            self.assertEqual(output['data']['error']['http_status'], 400)
            self.assertEqual(output['data']['tabelog_online'], 'not_offered')
            self.assertEqual(calls[1:], [f'https://tabelog.com/en/rstdtl/{ID}/', JA])

    def test_400_alone_never_rules_out_booking(self):
        for html in (listing(policy='Ask'), listing(enabled=True)):
            output, calls = query('slots', ID, '--date', DAY, '--people', '2', en=html, slots=400)
            self.assertEqual(output['status'], 'error')
            self.assertEqual(output['error']['http_status'], 400)
            self.assertEqual(len(calls), 2)

    def test_diagnostic_denial_preserves_both_errors(self):
        output, calls = query('availability', ID, '--date', DAY, en=403, calendar=400)
        self.assertEqual(len(calls), 2)
        self.assertEqual(output['error']['code'], 'access_denied')
        self.assertEqual(output['error']['inventory_error']['http_status'], 400)

    def test_enabled_but_empty_slots_are_verified(self):
        output, calls = query('slots', EN, '--date', DAY, '--people', '2',
                              en=listing(enabled=True), slots={**SLOTS, 'selection': {}})
        self.assertEqual(len(calls), 2)
        self.assertEqual(output['status'], 'ok')
        self.assertEqual(output['data']['offered_times'], [])

    def test_denial_stops_before_further_reads(self):
        for status in (401, 403, 429, 503):
            output, calls = query('availability', ID, '--date', DAY, calendar=status)
            self.assertEqual(len(calls), 1)
            self.assertEqual(output['status'], 'partial')
            output, calls = query('availability', EN, '--date', DAY, ja=status)
            self.assertEqual(calls, [EN, JA])
            self.assertEqual(output['status'], 'partial')
            self.assertEqual(output['data']['channels']['ja']['status'], 'unknown')
