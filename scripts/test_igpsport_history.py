"""History provenance/summary checks. Tests never decode or read binary FIT."""
import json
from pathlib import Path
import re
import unittest

import numpy as np

import archive_recent_fit as a
import archive_igpsport_history as h
from test_archive_recent_fit import frame


class HistoryAlgorithmTests(unittest.TestCase):
    def record(self, day='2026-03-01'):
        return {'date':day,'id':'test','start':'20:00','mode':'indoor'}

    def test_unknown_ftp_not_filled_from_later_test(self):
        c=h.infer_context(self.record(),frame([100.]*1200))
        self.assertEqual(c['kind'],'steady')
        self.assertIsNone(c['ftp_reference_w'])
        self.assertIsNone(c['zone'])
        self.assertIsNone(c['declared_target_w'])

    def test_later_known_ftp_separated(self):
        c=h.infer_context(self.record('2026-08-23'),frame([114.]*1200))
        self.assertEqual(c['ftp_reference_w'],175)
        self.assertEqual(c['zone'],2)

    def test_interrupted_test_label(self):
        r=self.record('2026-02-13');r['id']='44685791'
        c=h.infer_context(r,frame([100.]*1200))
        self.assertEqual(c['kind'],'cp20_test')
        self.assertIsNone(c['ftp_reference_w'])

    def test_no_power_is_not_zero_or_zone(self):
        c=h.infer_context(self.record(),frame([np.nan]*1200))
        self.assertEqual(c['kind'],'unclassified')
        self.assertIsNone(c['observed_detection_reference_w'])

    def test_same_date_records_have_distinct_paths(self):
        _,rs=h.records()
        same=[h.fit_path(r) for r in rs if r['date']=='2026-02-17']
        self.assertEqual(len(set(same)),2)


class HistoryArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest,cls.sources=h.records()
        cls.docs=[d for p in (h.OUT/'activities').glob('*.json') if 'page_source' in (d:=json.loads(p.read_text(encoding='utf-8')))]
        cls.overview=json.loads((h.OUT/'index.json').read_text(encoding='utf-8'))
        cls.metadata=json.loads((h.OUT/'metadata.json').read_text(encoding='utf-8'))

    def test_counts_and_minimum_whole_activity(self):
        self.assertEqual(len(self.docs),43)
        self.assertEqual(len(self.sources),43)
        self.assertTrue(all(r['recorded_s']>=600 for r in self.sources))
        self.assertTrue(all(d['session']['device_timer_s']>=600 for d in self.docs))
        self.assertEqual(sum(r['mode']=='outdoor' for r in self.sources),2)

    def test_four_exclusions_are_separate_and_not_downloaded(self):
        ex=self.manifest['excluded']
        self.assertEqual(len(ex),4)
        self.assertEqual(sum(r['recorded_s'] for r in ex),833)
        self.assertTrue(all(r['recorded_s']<600 for r in ex))
        self.assertTrue(all(not any(d['page_source']['date']==r['date'] and
                              d['page_source']['recorded_s']==r['recorded_s'] for d in self.docs) for r in ex))

    def test_short_bouts_not_discarded(self):
        d=next(d for d in self.docs if d['page_source']['id']=='44897159')
        self.assertTrue(any(b['metrics']['span_s']<180 for b in d['intervals']['work_bouts']))

    def test_early_null_ftp_tss_and_zone(self):
        for d in self.docs:
            if d['context']['date_local']<'2026-06-01':
                self.assertIsNone(d['context']['ftp_reference_w'])
                self.assertIsNone(d['context']['zone'])
                self.assertIsNone(d['session']['estimated_tss'])
                self.assertIsNone(d['session']['avg_power_pct_ftp'])

    def test_blocks_and_tails_every_activity(self):
        for d in self.docs:
            self.assertIn('blocks_30min_recording_anchor',d)
            self.assertIn('blocks_60min_recording_anchor',d)
            self.assertEqual(set(d['session_tail_windows_s']),{str(n) for n in a.TAIL_SECONDS})
            self.assertIn('minute_profile',d)
            if 'intervals' in d:
                bs=d['intervals']['work_bouts']
                self.assertEqual(sum(b['metrics']['span_s'] for b in bs),d['intervals']['totals']['work_span_s'])
                for b in bs:
                    self.assertEqual(b['metrics']['valid_power_s'],b['metrics']['span_s'])
                    self.assertEqual(b['metrics']['timer_paused_s'],0)

    def test_test_does_not_fabricate_ftp(self):
        d=next(d for d in self.docs if d['page_source']['id']=='44685791')
        self.assertIsNone(d['test']['best_continuous_window'])
        self.assertIn('user_reported_interrupted_test_not_validated_ftp',d['quality']['flags'])

    def test_overview_unique_and_all_paths_exist(self):
        rs=self.overview['activities']
        self.assertEqual(len(rs),len(list((h.OUT/'activities').glob('*.json'))))
        self.assertEqual(len({r['fit_path'] for r in rs}),len(rs))
        # The historical import has two outdoor files; later road rides are independent.
        self.assertEqual(sum(r['mode']=='outdoor' for r in rs if r.get('page_id')),2)
        for r in rs:
            self.assertTrue((a.ROOT/r['fit_path']).exists())
            self.assertTrue((h.OUT/r['detail_path']).exists())

    def test_cp5_still_present(self):
        # Check the historical test survives; subsequent CP5 tests are valid additions.
        tests=[r for r in self.overview['activities']
               if r['kind']=='cp5_test' and r['activity_id']=='34周_08_23_CP5_214W']
        self.assertEqual(len(tests),1)
        self.assertEqual(tests[0]['timer_s'],310)

    def test_later_website_deduplication(self):
        audit=self.metadata['validation']['later_website_audit']
        self.assertEqual(len(audit),30)
        self.assertEqual(len({r['fit_path'] for r in audit}),30)
        self.assertEqual(sum(r['status']=='newly_backfilled' for r in audit),2)

    def test_weekly_totals_partition_records_without_invented_periods(self):
        weeks=self.overview['weekly_fit_totals'].values()
        self.assertEqual(sum(w['fit_activity_count'] for w in weeks),len(self.overview['activities']))
        self.assertNotIn('periods',self.overview)
        self.assertAlmostEqual(sum(w['fit_timer_s'] for w in weeks),
                               sum(r['timer_s'] for r in self.overview['activities']),places=2)

    def test_readme_has_each_new_fit_once(self):
        content=(a.ROOT/'README.md').read_text(encoding='utf-8')
        preexisting_missing=self.metadata.get('naming',{}).get('readme_missing_fit_links_at_rename',[])
        for d in self.docs:
            expected=0 if d['source']['fit_path'] in preexisting_missing else 1
            self.assertEqual(content.count('('+d['source']['fit_path']+')'),expected)

    def test_no_nonfinite_json_numbers(self):
        def fail(token):
            raise AssertionError(f'Non-finite JSON value: {token}')
        for p in h.OUT.rglob('*.json'):
            json.loads(p.read_text(encoding='utf-8'),parse_constant=fail)

    def test_original_download_identity_evidence(self):
        v=self.metadata['validation']['igpsport_history']
        self.assertEqual(len(v['download_hash_checks']),43)
        self.assertTrue(all(r['identical'] for r in v['download_hash_checks']))
        self.assertTrue(all(r['fit_local_minute_matches_page'] for r in v['page_fit_checks']))


if __name__=='__main__':
    unittest.main()
