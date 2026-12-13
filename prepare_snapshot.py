"""Prepare a timestamped analysis copy of a Log4OM SQLite logbook."""

import argparse
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from log4om_analysis.database import QUERIES_PATH, backup_database, stable_hash

PROJECT_ROOT = Path(__file__).resolve().parent


def find_log4om_installation() -> Path | None:
    """Find Log4OM 2 in the standard Windows installation folders."""
    for location in ('ProgramFiles(x86)', 'ProgramFiles'):
        if os.environ.get(location):
            executable = Path(os.environ[location]) / 'IW3HMH' / 'Log4OM NextGen' / 'L4ONG.exe'
            if executable.is_file():
                return executable
    return None


def active_logbook(config: Path) -> Path:
    """Read only the active Log4OM 2 profile's configured SQLite path."""
    settings = json.loads(config.read_text(encoding='utf-8-sig'))
    if not isinstance(settings, dict) or not isinstance(settings.get('UserConfigs'), list):
        raise ValueError('Unrecognized Log4OM profile configuration. Supply --database.')
    active_id = settings.get('RunningConfigurationId')
    matches = [
        profile for profile in settings['UserConfigs']
        if active_id and isinstance(profile, dict) and profile.get('ConfigurationId') == active_id
    ]
    if len(matches) != 1:
        raise ValueError('Could not identify one active Log4OM profile. Supply --database.')
    database = matches[0].get('DbConfiguration')
    if not isinstance(database, dict) or database.get('DatabaseType') not in (1, '1', 'SQLite'):
        raise ValueError('The active profile does not identify a SQLite database. Supply an SQLite export with --database.')
    value = database.get('Path')
    if not isinstance(value, str) or not value.strip():
        raise ValueError('The active profile has no database path. Supply --database.')
    path = Path(os.path.expandvars(value.strip())).expanduser()
    if not path.is_absolute():
        raise ValueError('The configured database path is relative. Supply the full path with --database.')
    return path


def configured_logbook(config: Path | None = None) -> Path:
    """Resolve the active SQLite logbook from the standard or supplied config."""
    if config is None:
        appdata = os.environ.get('APPDATA')
        if not appdata:
            raise ValueError('Could not locate the Log4OM 2 configuration. Supply --database or --config.')
        config = Path(appdata) / 'Log4OM2' / 'user' / 'config.json'
    if not config.is_file():
        raise ValueError('Log4OM 2 profile configuration was not found. Supply --database or --config.')
    return active_logbook(config)


def snapshot_origin(database: Path) -> str | None:
    """Return recorded provenance only when it matches the supplied copy."""
    manifest = database.with_suffix(database.suffix + '.json')
    try:
        metadata = json.loads(manifest.read_text(encoding='utf-8'))
        if isinstance(metadata, dict) and metadata.get('sha256') == stable_hash(database):
            source = metadata.get('source')
            if isinstance(source, str) and Path(source).is_absolute():
                return source
    except (OSError, ValueError):
        pass
    return None


def prepare_snapshot(source: Path, data_directory: Path) -> dict[str, str]:
    """Verify a consistent SQLite copy before publishing an analysis snapshot."""
    source = source.resolve(strict=True)
    if not source.is_file():
        raise ValueError('The source must be a SQLite file.')
    data_directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix='.snapshot-', suffix='.tmp', dir=data_directory, delete=False) as file:
        staging = Path(file.name)
    try:
        backup_database(source, staging)
        with closing(sqlite3.connect(staging.resolve().as_uri() + '?mode=ro', uri=True)) as db:
            if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ValueError('The SQLite snapshot failed its integrity check.')
            # Validate the same projection the analytics engine reads, even for an empty log.
            sql = QUERIES_PATH.read_text(encoding='utf-8').rstrip().removesuffix(';')
            db.execute(f'SELECT * FROM ({sql}\n) LIMIT 0')
        digest = stable_hash(staging)
        created = datetime.now(timezone.utc)
        target = data_directory / f"{source.stem}_{created:%Y%m%dT%H%M%S%fZ}.SQLite"
        result = {'source': str(source), 'snapshot': str(target.resolve()), 'sha256': digest,
                  'created_utc': created.isoformat()}
        manifest = target.with_suffix(target.suffix + '.json')
        # Reserve the provenance name before publishing the verified database.
        manifest_file = manifest.open('x', encoding='utf-8')
        try:
            with manifest_file as file:
                file.write(json.dumps(result, indent=2) + '\n')
            if os.name == 'nt':
                staging.rename(target)
            else:
                os.link(staging, target)
        except BaseException:
            manifest.unlink(missing_ok=True)
            raise
        return result
    finally:
        staging.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--database', type=Path, help='Use an explicit Log4OM SQLite source or export')
    source.add_argument('--config', type=Path, help='Use a specific Log4OM 2 config.json, such as a portable installation')
    args = parser.parse_args()
    installation = find_log4om_installation()
    try:
        if args.database is not None:
            database = args.database.expanduser()
        else:
            database = configured_logbook(args.config)
        result = prepare_snapshot(database, PROJECT_ROOT / 'data')
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f'Snapshot preparation failed: {error}\n')
    result['log4om_installation'] = str(installation) if installation else 'Not detected in standard locations'
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
