"""Read a consistent Log4OM snapshot using fixed SQLite queries."""

import hashlib
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


QUERIES_PATH = Path(__file__).with_name('queries.sql')


def stable_hash(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def backup_database(source: Path, destination: Path) -> None:
    """Copy the source's committed SQLite state to a fresh destination."""
    if source.resolve() == destination.resolve():
        raise ValueError('The snapshot path must differ from the source database.')
    with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        with closing(sqlite3.connect(destination)) as snapshot:
            db.backup(snapshot)


def read_snapshot(database: str | Path) -> tuple[str, str, list[sqlite3.Row], list[str | None]]:
    """Return the source name, snapshot hash, QSO rows, and recorded station callsigns."""
    path = Path(database).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)

    with tempfile.TemporaryDirectory(prefix='log4om-snapshot-') as directory:
        snapshot = Path(directory) / 'snapshot.sqlite'
        backup_database(path, snapshot)

        digest = stable_hash(snapshot)
        db = sqlite3.connect(snapshot.as_uri() + '?mode=ro', uri=True)
        db.row_factory = sqlite3.Row
        try:
            sql = QUERIES_PATH.read_text(encoding='utf-8')
            records = db.execute(sql).fetchall()
            columns = {row['name'].lower() for row in db.execute('PRAGMA table_info(Log)')}
            station_callsigns = []
            if 'stationcallsign' in columns:
                station_callsigns = [row[0] for row in db.execute('SELECT DISTINCT stationcallsign FROM Log')]
        finally:
            db.close()
    return path.name, digest, records, station_callsigns
