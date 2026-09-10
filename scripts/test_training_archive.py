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
        self.assertEqual(len(docs),83)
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
        for activity_id,expected in m['migration']['metric_payload_sha256'].items():
            d=t.read(t.OUT/'activities'/f'{activity_id}.json')
            payload={k:v for k,v in d.items() if k not in ('source','context','page_source','review','description_zh','user_annotations','legacy_record_fields','legacy_export')}
            import json
            actual=hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
            self.assertEqual(actual,expected,activity_id)

    def test_cached_selected_file_does_not_decode_fit(self):
        with patch.object(t.a,'decode',side_effect=AssertionError('Unexpected decode')):
            self.assertTrue(t.update_file('37周_09_09_110%.fit').startswith('cached'))
            self.assertEqual(t.refresh_index(),83)

    def test_force_needs_a_file(self):
        with patch('sys.argv',['archive_training.py','--force']), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            t.main()
        self.assertEqual(caught.exception.code,2)

if __name__=='__main__': unittest.main()
