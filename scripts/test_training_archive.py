"""Unified layout and migration checks; no FIT decoding."""
import hashlib
import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch
import archive_training as t

class UnifiedArchiveTests(unittest.TestCase):
    def test_only_four_archive_entries(self):
        self.assertEqual({p.name for p in t.OUT.iterdir()}, {'activities','index.json','metadata.json','README.md'})

    def test_one_json_per_fit(self):
        docs=[t.read(p) for p in (t.OUT/'activities').glob('*.json')]
        self.assertEqual(len(docs),t.read(t.OUT/'index.json')['activity_count'])
        self.assertEqual({d['source']['fit_path'] for d in docs},
                         {p.relative_to(t.ROOT).as_posix() for p in (t.ROOT/'bike_inside').glob('*.fit')})
        self.assertEqual(sum(d['schema_version'].startswith('legacy') for d in docs),10)

    def test_legacy_preservation(self):
        for p in (t.OUT/'activities').glob('*.json'):
            d=t.read(p)
            if not d['schema_version'].startswith('legacy'): continue
            self.assertIn('analysis',d)
            self.assertIn('legacy_record_fields',d)
            self.assertIn('legacy_export',d)
            self.assertNotIn('minute_profile',d)

    def test_manual_and_readiness_sources(self):
        m=t.read(t.OUT/'metadata.json')
        self.assertEqual(len(m['manual_activities']),11)
        self.assertEqual(len(m['daily_readiness']),28)
        self.assertEqual(m['migration']['workbook_csv_cells_checked'],857)
        self.assertEqual(len(m['legacy_workbook_notes']['methodology']),8)
        self.assertEqual(m['migration']['decoded_fit_count'],0)

    def test_migrated_metrics_match_recorded_checksums(self):
        m=t.read(t.OUT/'metadata.json')
        renames={t.Path(r['old']).stem:t.Path(r['new']).stem for r in m.get('naming',{}).get('renames',[])}
        for activity_id,expected in m['migration']['metric_payload_sha256'].items():
            current_id=activity_id
            seen=set()
            while current_id in renames:
                self.assertNotIn(current_id,seen,'Rename cycle')
                seen.add(current_id)
                current_id=renames[current_id]
            d=t.read(t.OUT/'activities'/f'{current_id}.json')
            payload={k:v for k,v in d.items() if k not in ('source','context','page_source','review','description_zh','user_annotations','legacy_record_fields','legacy_export')}
            payload['activity_id']=activity_id  # Compare with the original, pre-rename checksum.
            import json
            actual=hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
            self.assertEqual(actual,expected,activity_id)

    def test_cached_selected_file_does_not_decode_fit(self):
        with patch.object(t.a,'decode',side_effect=AssertionError('Unexpected decode')):
            self.assertTrue(t.update_file('37周_09_09_194W.fit').startswith('cached'))
            self.assertEqual(t.refresh_index(),len(list((t.OUT/'activities').glob('*.json'))))

    def test_september12_two_continuous_work_bouts(self):
        d=t.read(t.OUT/'activities/37周_09_12_172W.json')
        self.assertEqual(d['context']['declared_work_durations_s'],[1200,1020])
        self.assertEqual([b['metrics']['span_s'] for b in d['intervals']['work_bouts']],[1209,1041])
        self.assertEqual(d['quality']['timer_pauses'],[])
        self.assertIsNone(d['intervals']['work_bouts'][1]['ending_comparison_windows_s']['1200'])

    def test_rescheduled_long_ride_keeps_actual_date_and_zone(self):
        d=t.read(t.OUT/'activities/38周_09_14_135W.json')
        self.assertEqual(d['context']['date_local'],'2026-09-14')
        self.assertEqual(d['context']['zone'],3)
        self.assertEqual(d['user_annotations']['original_planned_date'],'2026-09-13')
        self.assertEqual(d['session']['device_timer_s'],12004)
        self.assertAlmostEqual(d['steady']['tail_windows_s']['1800']['avg_hr_bpm'],161.429,places=3)
        rows=t.read(t.OUT/'index.json')['activities']
        r=next(r for r in rows if r['activity_id']==d['activity_id'])
        self.assertEqual(r['week'],38)

    def test_force_needs_a_file(self):
        with patch('sys.argv',['archive_training.py','--force']), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            t.main()
        self.assertEqual(caught.exception.code,2)

    def test_all_fit_names_and_readme_references(self):
        import re
        for p in (t.ROOT/'bike_inside').glob('*.fit'):
            d=t.read(t.OUT/'activities'/f'{p.stem}.json')
            if d['context']['kind']=='road_ride':
                # Retain user-supplied road filenames; no fictional watt label.
                self.assertRegex(p.name,r'^\d{2}周_(?:\d{4}-\d{2}-\d{2}(?:-\d{2})?|\d{2}_\d{2}(?:_\d{2})?)\.fit$')
            else:
                self.assertRegex(p.name,r'^\d{2}周_\d{2}_\d{2}_(?:\d{4}_)?(?:\d+W|CP(?:5|20)_\d+W)\.fit$')
        text=(t.ROOT/'README.md').read_text(encoding='utf-8')
        for path in re.findall(r'\]\((bike_inside/[^)]+\.fit)\)',text):
            self.assertTrue((t.ROOT/path).is_file(),path)

    def test_renamed_history_cache_does_not_decode(self):
        import archive_igpsport_history as h
        with patch.object(t.a,'decode',side_effect=AssertionError('Unexpected decode')):
            for r in h.records()[1]:
                self.assertTrue(t.update_file(h.fit_path(r).name).startswith('cached'))

    def test_naming_is_idempotent(self):
        import normalize_fit_names as names
        self.assertEqual(names.plan(),[])

if __name__=='__main__': unittest.main()
