"""Own-rank snapshots, with network, cache writes and Qt unavailable."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


def load_service():
    """Run the real service source without importing either Qt or HTTP clients."""
    path = Path(__file__).resolve().parents[1] / "services" / "mmr.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    tree.body = [node for node in tree.body if not (
        isinstance(node, ast.ImportFrom)
        and node.module in ("signals", "services.mmr_fetcher_rlapi")
    )]
    namespace = {"AppSignals": object, "RLAPIMmrFetcher": object}
    exec(compile(tree, str(path), "exec"), namespace)
    return namespace


MMR_MODULE = load_service()
MMRService = MMR_MODULE["MMRService"]


class Recorder:
    def __init__(self):
        self.values = []

    def emit(self, *args):
        self.values.append(args)

    def connect(self, callback):
        pass


class FakeConfig(dict):
    def save(self):
        pass


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def tracker_profile(segment_type="playlist"):
    return {"data": {"segments": [{
        "type": segment_type,
        "attributes": {"playlistId": 13},
        "stats": {
            "rating": {"value": 900}, "peakRating": {"value": 1400},
            "tier": {"metadata": {"name": "Diamond I"}},
            "division": {"metadata": {"name": "Division II"}},
        },
    }]}}


class OwnMMRSnapshotTests(unittest.TestCase):
    def setUp(self):
        # Every HTTP call fails unless this test explicitly supplies a response.
        self.http = self.enterContext(patch.object(
            MMR_MODULE["urllib"].request, "urlopen",
            side_effect=AssertionError("Network is forbidden in these tests")))
        self.enterContext(patch.object(MMR_MODULE["time"], "sleep"))

    def service(self, platform="epic", username="Own", name="Own", primary_id=None):
        signals = SimpleNamespace(**{key: Recorder() for key in (
            "player_detected_with_id", "log_event", "mmr_updated", "mmr_error",
            "own_mmr_fetched")})
        with patch.object(MMRService, "_load_cache"):
            service = MMRService(FakeConfig(platform=platform, username=username), signals)
        service.detected_primary_id = primary_id or (
            "Steam|123|0" if platform == "steam" else "Epic|own|0")
        service._last_player_name = name
        service._save_cache = Mock()
        service._schedule_peak_refresh = Mock()
        service._get_rlapi_fetcher = Mock(side_effect=AssertionError("No live RLAPI"))
        service._MAX_RETRIES = 1
        return service, signals

    def rlapi_response(self, service, data=None, error=None):
        if data is None:
            data = {"3v3": {"mmr": 1234, "rank": "Champion I", "tier_id": 16, "div_id": 2}}
        fetch = Mock(side_effect=error) if error else Mock(return_value=data)
        service._get_rlapi_fetcher = Mock(return_value=SimpleNamespace(fetch_sync=fetch))
        return fetch

    def test_rlapi_snapshot_is_fresh_independent_and_timestamped(self):
        service, signals = self.service()
        self.rlapi_response(service)
        service.all_mmr["2v2"]["mmr"] = 777  # old cached playlist absent from response
        with patch.object(MMR_MODULE["time"], "time", side_effect=[100.0, 102.0]):
            service._fetch_worker("rlapi", "Own", "Epic|own|0", True)
        self.assertEqual(len(signals.own_mmr_fetched.values), 1)
        snapshot = signals.own_mmr_fetched.values[0][0]
        self.assertEqual(snapshot["primary_id"], "Epic|own|0")
        self.assertEqual(snapshot["fetch_started_at"], 100.0)
        self.assertEqual(snapshot["fetched_at"], 102.0)
        self.assertEqual(set(snapshot["playlists"]), {"3v3"})
        self.assertEqual(snapshot["playlists"]["3v3"]["mmr"], 1234)
        service.all_mmr["3v3"]["mmr"] = 1
        self.assertEqual(snapshot["playlists"]["3v3"]["mmr"], 1234)
        self.assertEqual(len(signals.mmr_updated.values), 1)
        self.assertFalse(service._fetch_lock.locked())
        self.http.assert_not_called()

    def test_empty_rlapi_response_emits_no_snapshot(self):
        service, signals = self.service()
        self.rlapi_response(service, data={})
        service._fetch_worker("rlapi", "Own", "Epic|own|0", True)
        self.assertEqual(signals.own_mmr_fetched.values, [])
        self.assertEqual(signals.mmr_updated.values, [])

    def test_steam_fallback_emits_once_and_uses_detected_id(self):
        service, signals = self.service(platform="steam")
        self.http.side_effect = None
        self.http.return_value = FakeResponse(tracker_profile())
        service.all_mmr["2v2"]["mmr"] = 888
        service._fetch_worker("rlapi", "Own", "", True)
        self.assertEqual(len(signals.own_mmr_fetched.values), 1)
        snapshot = signals.own_mmr_fetched.values[0][0]
        self.assertEqual(snapshot["primary_id"], "Steam|123|0")
        self.assertEqual(set(snapshot["playlists"]), {"3v3"})
        self.assertEqual(snapshot["playlists"]["3v3"]["mmr"], 900)
        self.assertIn("/steam/123", self.http.call_args.args[0].full_url)
        service._get_rlapi_fetcher.assert_not_called()

    def test_rlapi_error_tracker_success_emits_once(self):
        service, signals = self.service()
        self.rlapi_response(service, error=OSError("offline"))
        self.http.side_effect = None
        self.http.return_value = FakeResponse(tracker_profile())
        service._fetch_worker("rlapi", "Own", "Epic|own|0", True)
        self.assertEqual(len(signals.own_mmr_fetched.values), 1)
        self.assertEqual(len(signals.mmr_updated.values), 1)

    def test_both_fetches_fail_emits_no_snapshot_and_releases_lock(self):
        service, signals = self.service()
        self.rlapi_response(service, error=OSError("offline"))
        self.http.side_effect = OSError("offline")
        service._fetch_worker("rlapi", "Own", "Epic|own|0", True)
        self.assertEqual(signals.own_mmr_fetched.values, [])
        self.assertEqual(len(signals.mmr_error.values), 1)
        self.assertFalse(service._fetch_lock.locked())

    def test_peak_and_forget_only_update_display(self):
        service, signals = self.service()
        self.http.side_effect = None
        self.http.return_value = FakeResponse(tracker_profile("peak-rating"))
        service._fetch_peak_tracker("Own", "Epic|own|0")
        self.assertEqual(len(signals.mmr_updated.values), 1)
        self.assertEqual(signals.own_mmr_fetched.values, [])
        service.forget_account()
        self.assertEqual(len(signals.mmr_updated.values), 2)
        self.assertEqual(signals.own_mmr_fetched.values, [])

    def test_locked_fetch_is_ignored(self):
        service, signals = self.service()
        service._fetch_lock.acquire()
        try:
            service._fetch_worker("rlapi", "Own", "Epic|own|0", True)
            self.assertEqual(signals.own_mmr_fetched.values, [])
            service._get_rlapi_fetcher.assert_not_called()
            self.http.assert_not_called()
        finally:
            service._fetch_lock.release()

    def test_tracker_never_binds_a_different_account_or_platform(self):
        for platform, username, primary_id, expected in (
            ("epic", "Own", "Epic|own|0", "Epic|own|0"),
            ("epic", "Other", "Epic|own|0", ""),
            ("steam", "123", "Epic|own|0", ""),
            ("steam", "Other", "Steam|123|0", "Steam|123|0"),
        ):
            with self.subTest(platform=platform, username=username):
                service, signals = self.service(platform=platform, username=username,
                                                primary_id=primary_id)
                self.http.side_effect = None
                self.http.return_value = FakeResponse(tracker_profile())
                service._fetch_worker("tracker", "Own", primary_id, True)
                self.assertEqual(len(signals.own_mmr_fetched.values), 1)
                self.assertEqual(signals.own_mmr_fetched.values[0][0]["primary_id"], expected)


if __name__ == "__main__":
    unittest.main()
