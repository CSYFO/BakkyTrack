"""Report persistence and GUI dispatch with no game/network dependencies."""
import ast
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import tempfile
import time
import types
import unittest
import uuid
import sqlite3

from services.db import DatabaseService


class Signal:
    def __init__(self):
        self.events = []

    def emit(self, *args):
        self.events.append(args)


class Timer:
    @staticmethod
    def singleShot(*args):
        pass


def reporting_methods():
    # Load the actual methods without starting any application or network service.
    source = Path(__file__).resolve().parents[1] / 'ui' / 'main_window.py'
    cls = next(n for n in ast.parse(source.read_text(encoding='utf-8')).body
               if isinstance(n, ast.ClassDef) and n.name == 'MainApp')
    names = {'add', '_save_match_report', '_emit_recent_history', '_update_report_mmr',
             '_on_own_mmr_fetched', '_expire_match_report', '_on_mmr_updated'}
    module = ast.Module(body=[n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names],
                        type_ignores=[])
    scope = dict(time=time, uuid=uuid, deepcopy=deepcopy, QTimer=Timer,
                 PLAYLIST_ID_TO_KEY={11: '2v2'}, PLAYLIST_NAMES={'2v2': 'Doubles'},
                 platform_from_id=lambda pid: 'epic')
    exec(compile(module, str(source), 'exec'), scope)
    return {name: scope[name] for name in names}


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = DatabaseService(str(Path(self.temp.name) / 'history.db'))
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.counts = []
        self.sent = []
        self.app = types.SimpleNamespace(
            match=types.SimpleNamespace(add=lambda t, auto: self.counts.append(t)),
            selected_playlist='2v2', all_mmr={'2v2': {'mmr': 1000}},
            config={}, _pending_match_reports=[], _history_pool=self.pool,
            db=self.db, _running=True,
            signals=types.SimpleNamespace(history_updated=Signal(), log_event=Signal(), encounters_updated=Signal()),
            webhook=types.SimpleNamespace(send_match_result=lambda *args: self.sent.append(args)),
            _refresh_own_ingame_cache=lambda: None)
        for name, method in reporting_methods().items():
            setattr(self.app, name, types.MethodType(method, self.app))

    def tearDown(self):
        self.pool.shutdown()
        self.db.close()
        self.temp.cleanup()

    def report(self, guid='match-1', **overrides):
        data = dict(result='loss', match_guid=guid, my_score=3, opp_score=1, my_team=0,
                    playlist_id=11, my_name='Me', my_primary_id='Epic|me|0',
                    ended_at=time.time() - 2,
                    players=[{'Name': 'Me', 'PrimaryId': 'Epic|me|0', 'TeamNum': 0},
                             {'Name': 'Opponent', 'PrimaryId': 'Epic|them|0', 'TeamNum': 1}])
        data.update(overrides)
        return data

    def drain(self):
        self.pool.submit(lambda: None).result(timeout=3)
        self.assertEqual(self.app.signals.log_event.events, [])

    def test_result_is_saved_without_mmr_or_gui_live_state(self):
        report = self.report()
        self.app.add('loss', True, report)
        report['players'].clear()
        report['my_score'] = 0
        self.drain()
        row = self.db.get_history()[0]
        self.assertEqual((row['result'], row['my_score'], row['opp_score']), ('loss', 3, 1))
        self.assertIsNone(row['mmr_end'])
        self.db.prefetch_encounters(['Opponent'])
        self.assertEqual(self.db.get_cached_encounter_record('Opponent')['vs_losses'], 1)

    def test_opponent_peak_or_cache_notification_cannot_consume_report(self):
        self.app.add('loss', True, self.report())
        self.app._on_mmr_updated()
        self.drain()
        self.assertEqual(len(self.app._pending_match_reports), 1)
        self.assertIsNone(self.db.get_history()[0]['mmr_end'])

    def test_new_fetch_uses_per_match_delta_instead_of_session_delta(self):
        self.app.add('loss', True, self.report())
        self.app._on_own_mmr_fetched(dict(fetch_started_at=time.time(), primary_id='Epic|me|0',
                                         playlists={'2v2': {'mmr': 991, 'mmr_change': -70}}))
        self.drain()
        row = self.db.get_history()[0]
        self.assertEqual((row['mmr_start'], row['mmr_end'], row['mmr_change']), (1000, 991, -9))
        self.assertEqual(self.sent[-1], ('loss', 3, 1, -9))

    def test_old_fetch_and_wrong_account_cannot_enrich_report(self):
        report = self.report()
        self.app.add('loss', True, report)
        for started, pid in [(report['ended_at'] - 1, 'Epic|me|0'), (time.time(), 'Epic|other|0')]:
            self.app._on_own_mmr_fetched(dict(fetch_started_at=started, primary_id=pid,
                                             playlists={'2v2': {'mmr': 1200}}))
        self.drain()
        self.assertIsNone(self.db.get_history()[0]['mmr_end'])

    def test_fetch_for_another_playlist_keeps_report_pending(self):
        self.app.add('loss', True, self.report())
        self.app._on_own_mmr_fetched(dict(fetch_started_at=time.time(), primary_id='Epic|me|0',
                                         playlists={'1v1': {'mmr': 900}}))
        self.drain()
        self.assertEqual(len(self.app._pending_match_reports), 1)
        self.assertIsNone(self.db.get_history()[0]['mmr_end'])

    def test_late_result_does_not_start_macros_in_next_match(self):
        self.app.config = {'auto_gg': True, 'auto_queue': True, 'auto_freeplay': True}
        self.app.match._result_tracker = types.SimpleNamespace(active_guid='new-match')
        self.app.add('loss', True, self.report('old-match'))
        self.drain()
        self.assertEqual(len(self.db.get_history()), 1)

    def test_migration_keeps_existing_history(self):
        path = str(Path(self.temp.name) / 'legacy.db')
        with sqlite3.connect(path) as legacy:
            legacy.execute('''CREATE TABLE match_history
                (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp REAL, playlist TEXT,
                 result TEXT, my_score INTEGER, opp_score INTEGER,
                 mmr_start INTEGER, mmr_end INTEGER, mmr_change INTEGER)''')
            legacy.execute('''INSERT INTO match_history
                (timestamp,playlist,result,my_score,opp_score,mmr_start,mmr_end,mmr_change)
                VALUES (1,'2v2','win',2,1,990,1000,10)''')
        legacy.close()
        migrated = DatabaseService(path)
        try:
            self.assertEqual(migrated.get_history()[0]['result'], 'win')
            report = self.report()
            report.update(report_id='new', playlist='Doubles', encounters=[])
            self.assertTrue(migrated.add_match_report(report))
            self.assertEqual(len(migrated.get_history()), 2)
        finally:
            migrated.close()

    def test_multiple_pending_matches_keep_both_rows_and_unknown_individual_delta(self):
        self.app.add('loss', True, self.report('one'))
        self.app.add('win', True, self.report('two'))
        self.app._on_own_mmr_fetched(dict(fetch_started_at=time.time(), primary_id='Epic|me|0',
                                         playlists={'2v2': {'mmr': 1010}}))
        self.drain()
        rows = self.db.get_history()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row['mmr_change'] is None for row in rows))

    def test_database_deduplicates_match_and_encounters(self):
        report = self.report()
        report.update(report_id='unique', playlist='Doubles', encounters=[('Opponent', 'epic', 'opponent')])
        self.assertTrue(self.db.add_match_report(report))
        self.assertFalse(self.db.add_match_report(report))
        self.assertEqual(len(self.db.get_history()), 1)
        self.db.prefetch_encounters(['Opponent'])
        self.assertEqual(self.db.get_cached_encounter_record('Opponent')['vs_losses'], 1)

    def test_cache_read_is_independent_of_locked_database(self):
        with self.db._lock:
            future = self.pool.submit(self.db.get_cached_encounter_record, 'Unknown')
            self.assertEqual(future.result(timeout=.5), {})

    def test_close_queued_after_save_preserves_result(self):
        self.app.add('loss', True, self.report())
        self.pool.submit(self.db.close).result(timeout=3)
        check = DatabaseService(self.db.db_path)
        try:
            self.assertEqual(len(check.get_history()), 1)
        finally:
            check.close()


if __name__ == '__main__':
    unittest.main()
