"""Offline checks for JR West's two anonymous search forms."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import urllib.error
import urllib.parse

from http_test_support import Response

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/japan-transit/scripts"))
import transit_transport as transport


STATIONS = {"MODE": "2", "FUNC": "0", "dep_moji": "テスト発", "arv_moji": "テスト着"}
ROUTE = {"MODE": "3", "FUNC": "0", "dep_node": "10001", "arv_node": "10002",
         "GUID": "private-form-id", "via_moji": "", "submit1": "　検　索　"}


class MydiaTransportTests(unittest.TestCase):
    def test_fixed_endpoint_utf8_forms_pacing_and_budget(self):
        client = transport.Client()
        with patch.object(client.opener, "open", side_effect=[Response(b"form"), Response(b"result")]) as send, \
                patch.object(transport.time, "monotonic", return_value=10), patch.object(transport.time, "sleep") as sleep:
            self.assertEqual(client.post_mydia(STATIONS), b"form")
            self.assertEqual(client.post_mydia(ROUTE), b"result")
            with self.assertRaises(transport.TransitError) as caught:
                client.post_mydia(ROUTE)
        self.assertEqual(caught.exception.code, "request_budget_exhausted")
        self.assertEqual(send.call_count, 2)
        for call, fields in zip(send.call_args_list, (STATIONS, ROUTE)):
            request, = call.args
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(request.full_url, "https://mydia.jr-odekake.net/cgi-bin/mydia.cgi")
            self.assertEqual(request.get_header("Content-type"), "application/x-www-form-urlencoded")
            self.assertEqual(dict(urllib.parse.parse_qsl(request.data.decode("ascii"), keep_blank_values=True)), fields)
            self.assertNotIn("Cookie", request.headers)
            self.assertNotIn("Authorization", request.headers)
            self.assertEqual(call.kwargs["timeout"], 30)
        sleep.assert_called_once_with(1)
        usage = client.usage()
        self.assertEqual(usage["http_requests"], 2)
        self.assertEqual(usage["pacing_ms"], 1000)
        self.assertEqual(usage["response_body_bytes"], 10)
        self.assertEqual(usage["memory_cache_hits"], 0)
        self.assertNotIn(ROUTE["GUID"], json.dumps(usage))
        self.assertEqual(client.cache, {})

    def test_unsupported_actions_rejected_before_io(self):
        client = transport.Client()
        with patch.object(client.opener, "open") as send:
            for fields in (None, {}, {"MODE": "3"}, dict(ROUTE, FUNC="1"), dict(ROUTE, MODE="4"),
                           dict(ROUTE, MODE=3), dict(ROUTE, MODE=["3"]), dict(ROUTE, mode="4"),
                           dict(ROUTE, submit2="save"), dict(ROUTE, submit1="save"), dict(ROUTE, MODE="2"),
                           dict(STATIONS, dep_moji="\ud800")):
                with self.subTest(fields=fields), self.assertRaises(transport.TransitError) as caught:
                    client.post_mydia(fields)
                self.assertEqual(caught.exception.code, "unsupported_form")
                self.assertNotIn(ROUTE["GUID"], str(caught.exception))
            with self.assertRaises(transport.TransitError) as caught:
                client.read(transport.MYDIA_URL)
            self.assertEqual(caught.exception.code, "unsupported_host")
        send.assert_not_called()
        self.assertEqual(client.usage()["http_requests"], 0)

    def test_socket_timeout_stops_before_second_post(self):
        # Python 3.9 has a distinct socket.timeout. Keep that case covered on newer Python too.
        class SocketTimeout(OSError):
            pass

        with patch.object(transport.socket, "timeout", SocketTimeout):
            for error in (SocketTimeout(), urllib.error.URLError(SocketTimeout())):
                client = transport.Client()
                with self.subTest(error=error), patch.object(client.opener, "open", side_effect=error) as send:
                    with self.assertRaises(transport.TransitError) as caught:
                        client.post_mydia(STATIONS)
                    self.assertEqual(caught.exception.code, "network_error")
                    self.assertEqual(caught.exception.details["network_reason"], "timeout")
                    with self.assertRaises(transport.TransitError) as stopped:
                        client.post_mydia(ROUTE)
                    self.assertEqual(stopped.exception.code, "source_stopped")
                    send.assert_called_once()
                    self.assertEqual(client.usage()["http_requests"], 1)

    def test_denial_stops_before_second_post_and_preserves_only_safe_metadata(self):
        client = transport.Client()
        denial = urllib.error.HTTPError(transport.MYDIA_URL, 429, ROUTE["GUID"], {"Retry-After": "60"}, None)
        with patch.object(client.opener, "open", side_effect=denial) as send:
            with self.assertRaises(transport.TransitError) as caught:
                client.post_mydia(STATIONS)
            self.assertEqual(caught.exception.details, {"http_status": 429, "retry_after": "60"})
            self.assertNotIn(ROUTE["GUID"], str(caught.exception))
            with self.assertRaises(transport.TransitError) as stopped:
                client.post_mydia(ROUTE)
            self.assertEqual(stopped.exception.code, "source_stopped")
        send.assert_called_once()
        self.assertEqual(client.usage()["http_requests"], 1)


if __name__ == "__main__":
    unittest.main()
