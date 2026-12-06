-- v1.0; fixed read-only source query. Filters and metrics are implemented in analytics.py.
-- Never execute DDL/DML on the original database.
-- name: all_qsos
SELECT qsoid, callsign, band, mode, qsodate, dxcc, country, cont,
       qsoconfirmations, contactreferences
FROM Log ORDER BY qsoid COLLATE BINARY;
