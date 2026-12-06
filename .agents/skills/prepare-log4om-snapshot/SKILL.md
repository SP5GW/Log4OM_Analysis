---
name: prepare-log4om-snapshot
description: Prepare or refresh a local Log4OM analysis snapshot from the active Log4OM 2 SQLite profile or an explicitly supplied SQLite export. Use when asked to copy the logbook into the analysis project's data folder.
---

# Prepare a Log4OM analysis snapshot

From the project root, run `python prepare_snapshot.py` to locate the active Log4OM 2 profile and copy its configured SQLite database to `data/`. Use `--database <path>` if the user identifies a logbook or export, and `--config <path>` if they identify a portable installation's settings.

The helper uses SQLite's backup API on a read-only source, checks the copy, and publishes a timestamped file. Keep earlier snapshots. If the configured SQLite logbook cannot be identified, ask for its path. Log4OM shows it in the lower-right status area.

Return the snapshot path and SHA-256 from the helper. Use the exact new path if the same request also asks for analysis. Treat preparing a snapshot and generating reports as separate workflows.
