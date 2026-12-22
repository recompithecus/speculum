#!/usr/bin/env nix-shell
#!nix-shell -i python3 -p python3
"""Exercise the pending deadline SQL against synthetic SQLite rows only."""

import sqlite3
import unittest
from pathlib import Path

STORE = Path(__file__).resolve().parents[1] / (
    'crates/scryer-infrastructure-library/src/media/libraries/state_store'
)
NOW = '2026-01-18T08:00:00+00:00'


class PendingDeadline(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('''
            CREATE TABLE wanted_items(id, title_id, episode_id, status);
            CREATE TABLE media_files(id, title_id, episode_id, file_path);
            CREATE TABLE pending_releases(id, wanted_item_id, title_id, status,
                delay_until, last_decision_code, release_title, role);
            INSERT INTO wanted_items VALUES ('w', 't', 'e', 'completed');
            INSERT INTO pending_releases VALUES
              ('review', 'w', 't', 'needs_review', '2026-01-01T00:00:00+00:00',
               'unknown_age', 'Show.S01E01', 'primary'),
              ('upgrade', 'w', 't', 'waiting', '2026-01-01T00:00:00+00:00',
               NULL, 'Show.S01E01.2160p', 'primary');
        ''')
        # Replay the original pre-pass if present, then run the store's due
        # query. Project only the ID so the fixture needs no encrypted columns.
        sweep = STORE / 'expire_completed.sql'
        if sweep.exists():
            self.db.execute(sweep.read_text().replace('{}', '?'), (NOW,))
        method = (STORE / 'store.rs').read_text().split(
            'async fn list_expired_pending_releases(', 1)[1]
        query = method.split('"', 2)[1].replace('{PENDING_RELEASE_COLUMNS}', 'id')
        self.due = self.db.execute(query.replace('{{}}', '?'), (NOW,)).fetchall()

    def test_unmapped_episode_stays_in_review_416_hours_after_deadline(self):
        self.assertNotIn(('review',), self.due)
        self.assertEqual(self.db.execute(
            "SELECT status, last_decision_code FROM pending_releases WHERE id='review'"
        ).fetchone(), ('needs_review', 'unknown_age'))

    def test_possible_upgrade_remains_waiting_for_evaluation(self):
        self.assertEqual(self.due, [('upgrade',)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
