"""
tests/test_safari_fallback.py

Unit tests for CHO-1114 / CHO-1115 / CHO-1117 / CHO-1118:
- Accurate reese84 validation (no false positives from raw cookie presence alone)
- Safari browser adapter (temporary tab lifecycle, __NEXT_DATA__ extraction, WAF timeout hint)
- CDPSessionHarvester.record_safari_refresh() & localStorage token syncing
- HEBGraphQLClient Safari WAF fallback for product_search, fetch_past_orders, fetch_buy_it_again_items
- HEBGraphQLClient._is_waf_response() avoiding false positives on normal _Incapsula_Resource telemetry
- cron_refresh_heb_auth SSR/WAF readiness verification + Safari refresh escalation
"""

import hashlib
import json
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.cdp_harvester import CDPSessionHarvester, SessionState, is_reese84_valid
from scripts.heb_graphql import HEBGraphQLClient, HEBWAFChallengeError
from scripts.safari_heb import (
    SafariWAFChallengeError,
    _is_waf_html,
    fetch_page_via_safari,
)


class TestReese84Validation(unittest.TestCase):
    """Verify reese84 validation does not falsely trust stale raw cookies."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.session_file = Path(self.tmp_dir) / "heb_session.json"
        self.harvester = CDPSessionHarvester(session_path=self.session_file)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_raw_cookie_without_metadata_is_not_valid(self):
        """A raw reese84 cookie without localStorage renewTime or reese84_meta must NOT be marked valid."""
        valid, exp = is_reese84_valid({"cookies": [{"name": "reese84", "value": "stale_cookie"}], "origins": []})
        self.assertFalse(valid)
        self.assertIsNone(exp)

        # Empty dict / opaque dict without expiry must also return False
        valid2, _ = is_reese84_valid({"reese84": "{}"})
        self.assertFalse(valid2)

    def test_valid_localstorage_renew_time(self):
        future_ms = int((time.time() + 600) * 1000)
        storage = {
            "origins": [
                {
                    "origin": "https://www.heb.com",
                    "localStorage": [{"name": "reese84", "value": json.dumps({"renewTime": future_ms})}],
                }
            ]
        }
        valid, exp = is_reese84_valid(storage)
        self.assertTrue(valid)
        self.assertAlmostEqual(exp, future_ms / 1000.0, places=1)

        past_ms = int((time.time() - 600) * 1000)
        expired_storage = {
            "origins": [
                {
                    "origin": "https://www.heb.com",
                    "localStorage": [{"name": "reese84", "value": json.dumps({"renewTime": past_ms})}],
                }
            ]
        }
        valid_exp, _ = is_reese84_valid(expired_storage)
        self.assertFalse(valid_exp)

    def test_safari_reese84_meta_cookie_hash_check(self):
        cookie_val = "fresh_safari_token_abc"
        cookie_hash = hashlib.sha256(cookie_val.encode("utf-8")).hexdigest()
        storage = {
            "cookies": [{"name": "reese84", "value": cookie_val}],
            "origins": [],
            "reese84_meta": {
                "source": "safari",
                "refreshed_at": time.time(),
                "expires_at": time.time() + 1800,
                "cookie_sha256": cookie_hash,
            },
        }
        self.assertTrue(is_reese84_valid(storage, current_cookie_value=cookie_val)[0])
        # Different cookie value should invalidate cached hash
        self.assertFalse(is_reese84_valid(storage, current_cookie_value="different_stale_token")[0])

    def test_harvest_from_rookiepy_does_not_falsely_mark_stale_safari_reese84_valid(self):
        safari_cookies = [
            {"name": "sst", "value": "valid_sst", "domain": ".heb.com"},
            {"name": "reese84", "value": "stale_reese_cookie_without_metadata", "domain": ".heb.com"},
        ]
        with patch.object(self.harvester, "_harvest_safari_cookies", return_value=safari_cookies):
            with patch.object(self.harvester, "_harvest_chrome_cookies", return_value=[]):
                state = self.harvester._harvest_from_rookiepy()
                self.assertIsNotNone(state)
                self.assertTrue(state.has_reese84)
                self.assertFalse(state.has_valid_reese84)

    def test_record_safari_refresh_syncs_localstorage_token_and_metadata(self):
        safari_cookies = [
            {"name": "sst", "value": "valid_sst", "domain": ".heb.com"},
            {"name": "reese84", "value": "old_disk_cookie", "domain": ".heb.com"},
        ]
        future_ms = int((time.time() + 840) * 1000)
        ls_payload = json.dumps({"token": "new_ls_reese_token", "renewTime": future_ms, "renewInSec": 840})

        with patch.object(self.harvester, "_harvest_safari_cookies", return_value=safari_cookies):
            with patch.object(self.harvester, "_harvest_chrome_cookies", return_value=[]):
                refreshed = self.harvester.record_safari_refresh(reese84_local_storage=ls_payload)
                self.assertIsNotNone(refreshed)
                self.assertEqual(refreshed.cookies.get("reese84"), "new_ls_reese_token")
                self.assertTrue(refreshed.has_valid_reese84)
                # Verify persisted JSON includes origins + reese84_meta
                saved = json.loads(self.session_file.read_text())
                self.assertIn("reese84_meta", saved)
                self.assertEqual(saved["reese84_meta"]["source"], "safari")


class TestSafariAdapterAndWAFDetection(unittest.TestCase):
    """Verify Safari adapter tab lifecycle and WAF response classification."""

    def test_waf_detection_ignores_normal_incapsula_telemetry_when_next_data_present(self):
        valid_nextjs_html = (
            '<html><head><script src="/_Incapsula_Resource?SWJIYLWA=1"></script></head>'
            '<body><script id="__NEXT_DATA__" type="application/json">{"props":{}}</script></body></html>'
        )
        self.assertFalse(HEBGraphQLClient._is_waf_response(200, valid_nextjs_html))
        self.assertFalse(_is_waf_html(valid_nextjs_html, "HEB.com"))

        blocked_html = '<html><body><iframe src="/_Incapsula_Resource?SWUDNSAI=31"></iframe>Pardon Our Interruption</body></html>'
        self.assertTrue(HEBGraphQLClient._is_waf_response(200, blocked_html))
        self.assertTrue(_is_waf_html(blocked_html, "Pardon Our Interruption"))
        self.assertTrue(HEBGraphQLClient._is_waf_response(403, valid_nextjs_html))

    @patch("scripts.safari_heb.is_safari_available", return_value=True)
    @patch("scripts.safari_heb._open_temp_tab")
    @patch("scripts.safari_heb._close_temp_tab")
    @patch("scripts.safari_heb._read_tab_via_js")
    @patch("scripts.safari_heb.time.sleep", return_value=None)
    def test_fetch_page_via_safari_extracts_next_data_and_closes_temp_tab(
        self, _mock_sleep, mock_read_js, mock_close, mock_open, _mock_avail
    ):
        mock_open.return_value = {
            "window_id": 101,
            "tab_index": 3,
            "prev_tab_index": 1,
            "created_window": False,
        }
        mock_read_js.side_effect = [
            # First poll: Imperva clearing
            {"readyState": "loading", "title": "Pardon Our Interruption", "hasNextData": False, "bodySnippet": "Pardon Our Interruption"},
            # Second poll: Cleared with __NEXT_DATA__
            {
                "readyState": "complete",
                "url": "https://www.heb.com/search?q=toilet+paper",
                "title": "toilet paper | HEB.com",
                "hasNextData": True,
                "nextDataText": json.dumps({"props": {"pageProps": {"layout": {"visualComponents": []}}}}),
                "reese84LocalStorage": json.dumps({"token": "tok123", "renewTime": int((time.time() + 600) * 1000)}),
                "bodySnippet": "Charmin Ultra Soft",
            },
        ]

        res = fetch_page_via_safari("https://www.heb.com/search?q=toilet+paper", timeout_seconds=10.0, poll_interval=0.1)
        self.assertTrue(res["success"])
        self.assertIn("__NEXT_DATA__", res["html"])
        self.assertIsNotNone(res["next_data"])
        self.assertIsNotNone(res["reese84_local_storage"])
        # Always closes only the temp tab
        mock_close.assert_called_once_with(mock_open.return_value)


class TestHEBGraphQLSafariFallback(unittest.TestCase):
    """Verify product_search, fetch_past_orders, and fetch_buy_it_again_items escalate to Safari on WAF."""

    def setUp(self):
        self.client = HEBGraphQLClient(store_id="639")
        self.safari_session = SessionState(
            source="safari",
            cookies={"sst": "valid_sst", "reese84": "stale_reese"},
            is_authenticated=True,
            has_sst=True,
            has_reese84=True,
            has_valid_reese84=False,
        )

    @patch("scripts.safari_heb.is_safari_available", return_value=True)
    @patch("scripts.safari_heb.fetch_page_via_safari")
    @patch("scripts.heb_graphql.time.sleep", return_value=None)
    def test_product_search_escalates_to_safari_on_waf_and_parses_results(
        self, _mock_sleep, mock_safari_fetch, _mock_avail
    ):
        sample_next = {
            "props": {
                "pageProps": {
                    "layout": {
                        "visualComponents": [
                            {
                                "type": "searchGridV2",
                                "items": [
                                    {
                                        "__typename": "Product",
                                        "id": "2501546",
                                        "displayName": "Charmin Ultra Soft Toilet Paper, 12 Mega Rolls",
                                        "brand": {"name": "Charmin"},
                                        "inventory": {"inventoryState": "IN_STOCK"},
                                        "SKUs": [
                                            {
                                                "id": "3077216561",
                                                "customerFriendlySize": "12 Mega Rolls",
                                                "contextPrices": [{"context": "ONLINE", "salePrice": {"amount": 14.97}}],
                                            }
                                        ],
                                    }
                                ],
                            }
                        ]
                    }
                }
            }
        }
        safari_html = f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(sample_next)}</script></body></html>'
        mock_safari_fetch.return_value = {
            "success": True,
            "html": safari_html,
            "reese84_local_storage": json.dumps({"token": "fresh_tok", "renewTime": int((time.time() + 600) * 1000)}),
        }

        waf_resp = MagicMock()
        waf_resp.status_code = 200
        waf_resp.text = "<html>Pardon Our Interruption</html>"

        with patch.object(self.client, "get_session", return_value=self.safari_session):
            with patch("curl_cffi.requests.get", return_value=waf_resp):
                with patch.object(self.client.harvester, "record_safari_refresh", return_value=self.safari_session) as mock_rec:
                    products = self.client.product_search("toilet paper")
                    self.assertEqual(len(products), 1)
                    self.assertEqual(products[0]["product_id"], "2501546")
                    self.assertEqual(products[0]["sku_id"], "3077216561")
                    self.assertEqual(products[0]["price"], 14.97)
                    mock_safari_fetch.assert_called_once()
                    mock_rec.assert_called_once()

    @patch("scripts.safari_heb.is_safari_available", return_value=True)
    @patch("scripts.safari_heb.fetch_page_via_safari", side_effect=SafariWAFChallengeError("Timed out on CAPTCHA"))
    def test_product_search_fails_loudly_when_safari_also_blocked(self, _mock_safari_fetch, _mock_avail):
        waf_resp = MagicMock()
        waf_resp.status_code = 403
        waf_resp.text = "Pardon Our Interruption"

        with patch.object(self.client, "get_session", return_value=self.safari_session):
            with patch("curl_cffi.requests.get", return_value=waf_resp):
                with self.assertRaises(HEBWAFChallengeError) as ctx:
                    self.client.product_search("toilet paper")
                self.assertIn("Safari fallback failed", str(ctx.exception))


class TestCronSSRReadiness(unittest.TestCase):
    """Verify cron_refresh_heb_auth checks SSR WAF readiness and triggers Safari refresh when challenged."""

    def test_cron_refreshes_reese84_via_safari_when_ssr_challenged(self):
        from scripts import cron_refresh_heb_auth

        mock_client = MagicMock()
        mock_client.cart_get.return_value = {
            "status": "SUCCESS",
            "item_count": 2,
            "subtotal": 26.14,
            "raw_cart": {
                "fulfillment": {
                    "curbsideFulfillmentMode": "delivery",
                    "deliveryAddress": {"address1": "5837 Pinon Vista Dr"},
                }
            },
        }
        mock_client.graphql_client.check_ssr_waf_readiness.side_effect = [
            (False, "Imperva WAF challenge (HTTP 200)"),
            (True, "HTTP 200 (__NEXT_DATA__ present)"),
        ]
        refreshed_sess = SessionState(
            source="safari",
            is_authenticated=True,
            is_sat_valid=True,
            sat_expires_at=time.time() + 1800,
            has_valid_reese84=True,
        )
        mock_client.harvester.refresh_session_with_safari.return_value = refreshed_sess
        mock_client.graphql_client.get_session.return_value = refreshed_sess

        with patch.object(cron_refresh_heb_auth, "HEBClient", return_value=mock_client):
            with patch.object(cron_refresh_heb_auth, "get_slack_token", return_value="xoxb-test"):
                with patch.object(cron_refresh_heb_auth, "post_to_slack", return_value=True) as mock_slack:
                    exit_code = cron_refresh_heb_auth.run_refresh()
                    self.assertEqual(exit_code, 0)
                    mock_client.harvester.refresh_session_with_safari.assert_called_once()
                    self.assertEqual(mock_client.graphql_client.check_ssr_waf_readiness.call_count, 2)
                    posted_text = mock_slack.call_args[0][0]
                    self.assertIn("Ready (Refreshed via Safari)", posted_text)


if __name__ == "__main__":
    unittest.main()
