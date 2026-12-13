import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from log4om_analysis.database import stable_hash
from prepare_snapshot import active_logbook, prepare_snapshot, snapshot_origin


class PrepareSnapshotTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_selects_configured_active_profile(self):
        config = self.root / 'config.json'
        active = self.root / 'active.sqlite'
        profiles = [
            {'ConfigurationId': name, 'DbConfiguration': {'DatabaseType': 1, 'Path': str(path)}}
            for name, path in [('old', self.root / 'old.sqlite'), ('current', active)]
        ]
        config.write_text(json.dumps({'RunningConfigurationId': 'current', 'UserConfigs': profiles}))
        self.assertEqual(active_logbook(config), active)
        config.write_text(json.dumps({'RunningConfigurationId': 'missing', 'UserConfigs': profiles}))
        with self.assertRaisesRegex(ValueError, 'one active'):
            active_logbook(config)

    def test_copies_live_wal_and_preserves_earlier_snapshot(self):
        source = self.root / 'live.sqlite'
        destination = self.root / 'data'
        with closing(sqlite3.connect(source)) as live:
            live.execute('PRAGMA journal_mode=WAL')
            live.execute('CREATE TABLE Log (qsoid, callsign, band, mode, qsodate, dxcc, country, cont, '
                         'qsoconfirmations, contactreferences)')
            live.execute('INSERT INTO Log (qsoid) VALUES (1)')
            live.commit()
            main_hash = stable_hash(source)
            wal = source.with_name('live.sqlite-wal')
            wal_hash = stable_hash(wal)
            first = prepare_snapshot(source, destination)
            self.assertEqual(stable_hash(source), main_hash)
            self.assertEqual(stable_hash(wal), wal_hash)
            live.execute('INSERT INTO Log (qsoid) VALUES (2)')
            live.commit()
            second = prepare_snapshot(source, destination)

        self.assertNotEqual(first['snapshot'], second['snapshot'])
        for result, expected in [(first, [(1,)]), (second, [(1,), (2,)])]:
            path = Path(result['snapshot'])
            self.assertEqual(stable_hash(path), result['sha256'])
            self.assertEqual(snapshot_origin(path), str(source.resolve()))
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as snapshot:
                self.assertEqual(snapshot.execute('SELECT qsoid FROM Log ORDER BY qsoid').fetchall(), expected)

    def test_snapshot_origin_requires_matching_metadata(self):
        source = self.root / 'copy.SQLite'
        source.write_bytes(b'copy')
        self.assertIsNone(snapshot_origin(source))
        source.with_suffix('.SQLite.json').write_text(json.dumps({
            'source': str(self.root / 'original.SQLite'), 'sha256': 'wrong-checksum',
        }))
        self.assertIsNone(snapshot_origin(source))

    def test_invalid_logbook_is_not_published(self):
        source = self.root / 'empty.sqlite'
        with closing(sqlite3.connect(source)) as db:
            db.execute('CREATE TABLE Unrelated (id)')
        destination = self.root / 'data'
        with self.assertRaises(sqlite3.Error):
            prepare_snapshot(source, destination)
        self.assertEqual(list(destination.iterdir()), [])
