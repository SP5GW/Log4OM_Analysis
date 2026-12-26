import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from log4om_analysis.analytics import analyze, analyze_latest, annual_activity, load_cohort, parse_services
from tools import get_confirmation_summary, get_data_quality, get_dxcc_analysis, get_qso_activity, get_station_overview

class AnalyticsTests(unittest.TestCase):
    def test_challenge_gaps(self):
        from log4om_analysis.analytics import challenge_gaps
        ref = {i: dict(name=str(i), continent='EU', active=i != 3) for i in range(1, 4)}
        contact = dict(callsign=' a ', date=None, flags=dict(lotw=False, qrz=False))
        other = dict(contact, callsign='B', flags=dict(lotw=True, qrz=False))
        pairs = {('20m', 1): [contact, contact], ('20m', 2): [contact, other],
                 ('40m', 3): [contact], ('60m', 1): [contact]}
        result = challenge_gaps(pairs, ref, ['60m', '40m', '20m'])
        self.assertEqual(result['bands'], ['40m', '20m'])
        self.assertEqual(result['lotw']['calls'], [])
        self.assertEqual(result['lotw']['continents']['EU']['cells'][1]['percentage'], 50)
        self.assertEqual(result['lotw']['overall']['total']['unworked'], 2)
        self.assertEqual([(r['callsign'], r['count']) for r in result['qrz']['calls']], [('A', 2)])
        self.assertIsNone(challenge_gaps(pairs, None, ['20m']))

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'test.sqlite'
        self.conn=sqlite3.connect(self.db)
        self.conn.execute('CREATE TABLE Log (qsoid TEXT PRIMARY KEY, callsign TEXT, band TEXT, mode TEXT, qsodate TEXT, dxcc INTEGER, country TEXT, cont TEXT, qsoconfirmations TEXT, contactreferences TEXT)')
        self.add('1','EA1A','40M','FT8','2026-01-01 00:00:00Z',281,'Spain','EU',{'lotw':True})
        self.add('2','EA1B','40m','FT8','2026-01-02 00:00:00Z',281,'Spain','EU',{'qrz':True})
        self.add('3','K1A','20m','SSB','2026-01-03 00:00:00Z',291,'USA','NA',{})
        self.add('4','K1A','40m','FT8','2026-02-01 00:00:00Z',291,'USA','NA',{'lotw':True,'qrz':True})
        self.add('5','NOCALL','Unknown','', 'bad-date',0,'NON-DXCC','',{'lotw':True})
        self.add('6','DUP','6m','FT4','2026-01-05 00:00:00Z',21,'Unknown','AS',{'lotw':True},duplicate=True)
        self.add('7','DUP','6m','FT4','2026-01-05 00:01:00Z',21,'Unknown','EU',None)
        self.conn.commit();self.conn.close()
        self.cutoff='2026-03-01T00:00:00Z'
    def add(self,id,call,band,mode,date,dxcc,country,cont,services,duplicate=False):
        if services is None:js='not json'
        else:
            entries=[]
            for s,pos in services.items():
                entries.append({'CT':{'lotw':'LOTW','qrz':'QRZCOM'}[s],'R':'Yes' if pos else 'No'})
            if duplicate and entries:entries.append(dict(entries[0]))
            js=json.dumps(entries)
        self.conn.execute('INSERT INTO Log VALUES (?,?,?,?,?,?,?,?,?,?)',(id,call,band,mode,date,dxcc,country,cont,js,None))
    def compute(self,**kwargs):return analyze(self.db,cutoff=self.cutoff,**kwargs)
    def test_station_callsigns_and_date_bounds_describe_the_source_log(self):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute('ALTER TABLE Log ADD COLUMN stationcallsign TEXT')
            connection.execute("UPDATE Log SET stationcallsign = ' sp5gw ' WHERE qsoid IN ('1', '4')")
        metadata = self.compute(start='2026-02-01T00:00:00Z')['metadata']
        self.assertEqual(metadata['station_callsigns'], ['SP5GW'])
        self.assertEqual(metadata['qso_date_bounds'], {
            'oldest': '2026-01-01 00:00:00Z',
            'newest': '2026-02-01 00:00:00Z',
        })

    def test_independent_service_counts_and_unique_entity_pairs(self):
        x=self.compute();k=x['kpis']
        self.assertEqual(k['total_qsos'],7)
        self.assertEqual(k['lotw_confirmed_qsos'],4)
        self.assertEqual(k['qrz_confirmed_qsos'],2)
        self.assertEqual(k['worked_dxcc'],3)
        self.assertEqual(k['worked_challenge_pairs'],4)
        self.assertEqual(k['lotw_confirmed_challenge_pairs'],3)
        self.assertEqual(k['qrz_confirmed_challenge_pairs'],2)
        self.assertEqual(len(x['tables']['TABLE-001']),0) # all worked DXCC have LoTW
        self.assertEqual({r['dxcc'] for r in x['tables']['TABLE-002']},{21})
        self.assertEqual(sum(r['qsos'] for r in x['tables']['TABLE-008']),7)
        self.assertEqual(sum(r['qsos'] for r in x['tables']['TABLE-010']),7)
        self.assertEqual(sum(r['qsos'] for r in x['tables']['TABLE-005'])+x['data_quality']['counts']['invalid_qso_timestamps'],7)
        self.assertEqual(x['data_quality']['counts']['conflicting_dxcc_continents'],1)
    def test_end_exclusive_and_start_inclusive(self):
        r=self.compute(start='2026-01-01T00:00:00Z',end='2026-01-03T00:00:00Z')
        self.assertEqual(r['kpis']['total_qsos'],2)
        self.assertEqual(r['kpis']['lotw_confirmed_qsos'],1)
        self.assertEqual(r['tables']['TABLE-006'][-1]['qsos'],0)
    def test_monthly_activity_ends_at_last_complete_month_of_selected_range(self):
        for end in ('2026-02-01T00:00:00Z', '2026-02-02T00:00:00Z'):
            with self.subTest(end=end):
                months = self.compute(end=end)['tables']['TABLE-006']
                self.assertEqual(len(months), 12)
                self.assertEqual(months[0]['month'], '2025-02')
                self.assertEqual(months[-1]['month'], '2026-01')
                self.assertEqual(months[-1]['qsos'], 5)

    def test_automatic_cutoff_includes_latest_fractional_qso(self):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            connection.execute("UPDATE Log SET qsodate = '2026-02-01T00:00:00.500Z' WHERE qsoid = '4'")
        automatic = analyze_latest(self.db)
        self.assertEqual(automatic['metadata']['cutoff_utc'], '2026-02-01 00:00:01Z')
        self.assertEqual(automatic['metadata']['cutoff_mode'], 'automatic')
        self.assertEqual(automatic['kpis']['total_qsos'], 7)
        self.assertEqual(analyze(self.db, cutoff='2026-02-01T00:00:00Z')['kpis']['total_qsos'], 6)
        self.assertEqual(analyze_latest(self.db, bands=['6m'])['metadata']['cutoff_utc'],
                         automatic['metadata']['cutoff_utc'])
    def test_cumulative_continental_confirmations_follow_service_qso_month(self):
        reference = Path(self.tmp.name) / 'DXCC_ENTITIES.csv'
        reference.write_text('dxcc,entity_name,continent,active\n21,Entity,AS,true\n281,Spain,EU,true\n291,USA,NA,true\n')
        result = self.compute(reference=reference)
        rows = {(row['continent'], row['month'], row['band']): (row['lotw_confirmed'], row['qrz_confirmed'])
                for row in result['tables']['CUMULATIVE-CONFIRMED-CONTINENT']}
        self.assertEqual(rows['EU', '2026-01', None], (1, 1))
        self.assertEqual(rows['AS', '2026-01', None], (1, 0))
        self.assertEqual(rows['NA', '2026-01', None], (0, 0))
        self.assertEqual(rows['NA', '2026-02', None], (1, 1))
        self.assertEqual(rows['AS', '2026-02', None], (1, 0))
        self.assertEqual(rows['NA', '2026-02', '40m'], (1, 1))
        self.assertEqual(rows['NA', '2026-02', '20m'], (0, 0))
        self.assertEqual(rows['AS', '2026-02', '6m'], (1, 0))
    def test_unworked_entities_use_active_reference_and_selected_band(self):
        reference = Path(self.tmp.name) / 'DXCC_ENTITIES.csv'
        reference.write_text('dxcc,entity_name,continent,active\n281,Spain,EU,true\n'
                             '291,USA,NA,true\n1,Canada,NA,true\n2,Deleted,AS,false\n')
        result = self.compute(reference=reference, end='2026-02-01T00:00:00Z')
        rows = result['tables']['TABLE-015']
        self.assertEqual({row['dxcc'] for row in rows if row['band'] == 'All bands'}, {1})
        self.assertEqual({row['dxcc'] for row in rows if row['band'] == '40m'}, {1, 291})
        self.assertEqual({row['dxcc'] for row in rows if row['band'] == '160m'}, {1, 281, 291})
        self.assertIn('TABLE-015', self.compute()['unavailable'])
    def test_duplicate_status_and_invalid_json(self):
        self.assertTrue(parse_services('[{"CT":"LOTW","R":"Yes"},{"CT":"LOTW","R":"Yes"}]')[0]['lotw'])
        self.assertFalse(parse_services('invalid')[0]['lotw'])
        self.assertEqual(self.compute()['data_quality']['counts']['invalid_confirmation_json_or_object'],1)
    def test_determinism_and_source_unchanged(self):
        before=hashlib.sha256(self.db.read_bytes()).digest()
        self.assertEqual(self.compute(),self.compute())
        self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).digest())
        with self.assertRaises(sqlite3.OperationalError):
            con=sqlite3.connect(self.db.as_uri()+'?mode=ro',uri=True)
            try:con.execute('DELETE FROM Log')
            finally:con.close()
    def test_graph010_accumulates_each_service_from_its_own_first_confirmed_qso(self):
        with closing(sqlite3.connect(self.db)) as connection, connection:
            self.conn = connection
            self.add('8', 'DUP', '6m', 'FT4', '2026-03-05 00:00:00Z', 21, 'Entity', 'AS', {'qrz': True})
            self.add('9', 'DUP', '6m', 'FT4', '2026-03-06 00:00:00Z', 21, 'Entity', 'AS', {'lotw': True, 'qrz': True})
        report = analyze(self.db, cutoff='2026-04-01T00:00:00Z')
        self.assertEqual(report['chart_data']['GRAPH-010'], [
            {'month': '2026-01', 'worked_dxcc': 3, 'lotw_confirmed': 2, 'qrz_confirmed': 1},
            {'month': '2026-02', 'worked_dxcc': 3, 'lotw_confirmed': 3, 'qrz_confirmed': 2},
            {'month': '2026-03', 'worked_dxcc': 3, 'lotw_confirmed': 3, 'qrz_confirmed': 3},
        ])
        self.assertEqual(report['tables']['CUMULATIVE-DXCC'][-1], {'month': '2026-03', 'worked_dxcc': 3})
        filtered = analyze(self.db, cutoff='2026-04-01T00:00:00Z', start='2026-03-01T00:00:00Z',
                           bands=['6m'], modes=['FT4'])
        self.assertEqual(filtered['chart_data']['GRAPH-010'], [
            {'month': '2026-03', 'worked_dxcc': 1, 'lotw_confirmed': 1, 'qrz_confirmed': 1},
        ])

    def test_graph017_counts_active_lotw_entities_against_each_continent_total(self):
        reference = Path(self.tmp.name) / 'reference.csv'
        reference.write_text('dxcc,entity_name,continent,active\n'
                             '21,Inactive entity,AS,false\n22,Active entity,AS,true\n'
                             '281,Spain,EU,true\n282,Other entity,EU,true\n291,USA,NA,true\n')
        report = self.compute(reference=reference)
        coverage = {(row['continent'], row['band']): row for row in report['chart_data']['GRAPH-017']}
        self.assertEqual(coverage['EU', '40m']['coverage_rate'], 50.0)
        self.assertEqual(coverage['EU', '40m']['confirmed'], 1)
        self.assertEqual(coverage['NA', '40m']['coverage_rate'], 100.0)
        self.assertEqual(coverage['AS', '6m']['coverage_rate'], 0.0)
        self.assertIsNone(coverage['Unknown', '40m']['coverage_rate'])
        self.assertIsNone(coverage['AN', '40m']['coverage_rate'])
        self.assertEqual(self.compute()['chart_data']['GRAPH-017'], [])
        self.assertIn('GRAPH-017', self.compute()['unavailable'])

    def test_reference_and_no_reference(self):
        no=self.compute()
        self.assertEqual(no['tables']['TABLE-012'],[])
        self.assertIn('TABLE-012',no['unavailable'])
        ref=Path(self.tmp.name)/'ref.csv'
        ref.write_text('dxcc,entity_name,continent,active\n281,Spain,EU,true\n291,USA,NA,true\n21,Fake,AS,true\n999,Other,OC,true\n')
        x=self.compute(reference=ref)
        self.assertEqual(sum(r['worked_dxcc'] for r in x['tables']['TABLE-011']),3)
        self.assertEqual(next(r for r in x['tables']['TABLE-012'] if r['continent']=='OC')['eligible_total'],1)
    def test_empty_log(self):
        p=Path(self.tmp.name)/'empty.sqlite';c=sqlite3.connect(p);c.execute('CREATE TABLE Log (qsoid TEXT,callsign TEXT,band TEXT,mode TEXT,qsodate TEXT,dxcc INTEGER,country TEXT,cont TEXT,qsoconfirmations TEXT,contactreferences TEXT)');c.close()
        r=analyze(p,cutoff=self.cutoff)
        self.assertEqual(r['kpis']['total_qsos'],0)
        self.assertIsNone(r['kpis']['lotw_qso_rate'])
        self.assertEqual(r['tables']['TABLE-001'],[])
    def test_filters_band_and_mode(self):
        r=self.compute(bands=[' 40M '],modes=['FT8'])
        self.assertEqual(r['kpis']['total_qsos'],3)
        self.assertEqual(r['kpis']['worked_dxcc'],2)

    def test_annual_activity_can_run_on_its_own(self):
        cohort = load_cohort(self.db, cutoff=self.cutoff)
        with patch('analytics.group_dxcc', side_effect=AssertionError('Unrelated DXCC calculation')):
            rows = annual_activity(cohort.rows, cohort.start, cohort.end)
        self.assertEqual([(row['year'], row['qsos']) for row in rows], [(2026, 6)])

    def test_all_tool_breakdowns_match_the_report(self):
        reference = Path(self.tmp.name) / 'reference.csv'
        reference.write_text('dxcc,entity_name,continent,active\n281,Spain,EU,true\n'
                             '291,USA,NA,true\n21,Entity,AS,true\n1,Canada,NA,true\n')
        before = self.db.read_bytes()
        for filters in ({}, {'start': '2026-01-02T00:00:00Z', 'end': '2026-02-02T00:00:00Z',
                             'bands': ['40m'], 'modes': ['FT8']}):
            report = self.compute(reference=reference, **filters)
            arguments = {'database': str(self.db), 'cutoff': self.cutoff,
                         'reference': str(reference), **filters}
            calls = [
                (get_station_overview, {}, 'TABLE-004'),
                (get_confirmation_summary, {}, 'TABLE-007'),
                (get_data_quality, {}, 'data_quality'),
            ]
            for tool, views in [
                (get_qso_activity, {'annual': 'TABLE-005', 'monthly': 'TABLE-006',
                                    'cumulative': 'CUMULATIVE-QSOS', 'band': 'TABLE-008',
                                    'mode': 'TABLE-010'}),
                (get_dxcc_analysis, {'band': 'TABLE-009', 'continent': 'TABLE-011', 'coverage': 'TABLE-012',
                                     'pending_lotw': 'TABLE-001', 'pending_qrz': 'TABLE-002',
                                     'pending_matrix': 'TABLE-003', 'pending_band_entities': 'TABLE-013',
                                     'unworked': 'TABLE-015', 'cumulative_worked': 'CUMULATIVE-DXCC',
                                     'confirmed_by_continent_band': 'CONTINENT-BAND',
                                     'cumulative_confirmed_by_continent': 'CUMULATIVE-CONFIRMED-CONTINENT'}),
            ]:
                calls.extend((tool, {'breakdown': breakdown}, section) for breakdown, section in views.items())
            expected = {**report['tables'], 'data_quality': report['data_quality'], 'TABLE-004': report['kpis']}
            for tool, options, section in calls:
                with self.subTest(section=section, filters=filters):
                    result = tool(**arguments, **options)
                    self.assertEqual(result['section_id'], section)
                    self.assertEqual(result['data'], expected[section])
                    self.assertEqual(result['metadata'], report['metadata'])
                    self.assertEqual(result['unavailable'], {})
                    self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(self.db.read_bytes(), before)

    def test_single_tool_is_deterministic_and_skips_unrelated_calculations(self):
        with (patch('analytics.station_overview', side_effect=AssertionError('Overview called')),
              patch('analytics.group_dxcc', side_effect=AssertionError('DXCC called')),
              patch('analytics.annual_activity', side_effect=AssertionError('Annual activity called'))):
            arguments = {'database': str(self.db), 'cutoff': self.cutoff, 'breakdown': 'monthly'}
            self.assertEqual(get_qso_activity(**arguments), get_qso_activity(**arguments))

    def test_tools_validate_input_and_return_unavailable_sections(self):
        arguments = {'database': str(self.db), 'cutoff': self.cutoff}
        with self.assertRaisesRegex(ValueError, 'breakdown'):
            get_qso_activity(**arguments, breakdown='daily')
        with self.assertRaisesRegex(ValueError, 'bands'):
            get_station_overview(**arguments, bands='40m')
        with self.assertRaisesRegex(ValueError, 'offset-aware'):
            get_station_overview(str(self.db), cutoff='2026-02-01')
        with self.assertRaisesRegex(ValueError, 'start must precede end'):
            get_confirmation_summary(**arguments, start=self.cutoff, end='2026-02-01T00:00:00Z')
        for breakdown, section in [('coverage', 'TABLE-012'), ('unworked', 'TABLE-015')]:
            with self.subTest(breakdown=breakdown):
                result = get_dxcc_analysis(**arguments, breakdown=breakdown)
                self.assertEqual(result['data'], [])
                self.assertEqual(result['unavailable'], {section: self.compute()['unavailable'][section]})

if __name__=='__main__':unittest.main()
