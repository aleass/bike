"""No FIT rereads: algorithm tests and regression checks on generated archives."""
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

import archive_recent_fit as a


def frame(power):
    n = len(power)
    f = pd.DataFrame({'power': power, 'heart_rate': [140.]*n, 'raw_heart_rate': [140.]*n,
                      'cadence': [90.]*n, 'temperature': [25.]*n,
                      'record_present': [True]*n, 'timer_paused': [False]*n})
    f.attrs['ftp_reference_w'] = 175
    return f


class AlgorithmTests(unittest.TestCase):
    def test_runs_half_open(self):
        self.assertEqual(a.runs(pd.Series([False, True, True, False, True])), [(1,3),(4,5)])

    def test_np_never_bridges_missing_or_pause(self):
        f = frame([100.]*30 + [np.nan] + [200.]*30)
        p,n = a.np_power(f)
        self.assertEqual(n,2)
        self.assertAlmostEqual(p, ((100**4+200**4)/2)**.25)
        f.loc[30,'power'] = 500
        f.loc[30,'timer_paused'] = True
        self.assertEqual(a.np_power(f),(p,n))

    def test_short_work_fragments_are_retained(self):
        f = frame([40.]*60 + [175.]*120 + [np.nan]*60 + [175.]*480 + [40.]*60)
        self.assertEqual(a.detect_work(f,175,'interval'),[(60,180),(240,720)])

    def test_paused_record_is_not_continuous(self):
        f = frame([175.]*300)
        f.loc[149:150,'timer_paused'] = True
        self.assertEqual(a.detect_work(f,175,'interval'),[(0,149),(151,300)])

    def test_zero_samples_retained_in_means(self):
        m = a.metrics(frame([0.,100.,200.]))
        self.assertEqual(m['avg_power_w'],100)
        self.assertEqual(m['observed_work_kj'],.3)
        self.assertEqual(m['zero_power_s'],1)

    def test_tail_requires_real_duration(self):
        s = a.segment(frame([175.]*120),0,120,'short')
        self.assertEqual(s['tail_windows_s']['60']['span_s'],60)
        self.assertIsNone(s['tail_windows_s']['180'])

    def test_partial_blocks(self):
        blocks = a.compact_blocks(frame([120.]*1900),1800)
        self.assertEqual([b['partial_block'] for b in blocks],[False,True])
        self.assertEqual(blocks[1]['metrics']['span_s'],100)
        self.assertIsNone(blocks[1]['last_5min'])

    def test_explicit_ftp_and_ambiguous_readiness(self):
        text = '## 39周 (FTP200W)\n- 2026-09-21: **4区** 2x20min 190W 50RHR 11HRV5 Sleep6H [fit](bike_inside/test.fit)'
        c = a.md_context('test.fit',text)
        self.assertEqual(c['ftp_reference_w'],200)
        self.assertEqual(c['declared_work_durations_s'],[1200,1200])
        self.assertIsNone(c['readiness']['hrv_ms'])
        self.assertIn('ambiguous_HRV_token_not_repaired',c['readiness_flags'])

    def test_decimal_readiness_preserves_full_value(self):
        for token, expected in [('86.5', 86.5), ('78.8', 78.8), ('91', 91)]:
            with self.subTest(token=token):
                text = f'## 44周 (FTP183W)\n- 2026-10-28: **5区** 4x6min 197W 51RHR {token}HRV Sleep6H41M [fit](bike_inside/test.fit)'
                c = a.md_context('test.fit', text)
                self.assertEqual(c['readiness'], {'resting_hr_bpm': 51, 'hrv_ms': expected, 'sleep_minutes': 401})
                self.assertEqual(c['readiness_flags'], [])

    def test_english_zone_labels_preserve_training_kind(self):
        for zone, label in [(2, 'Zone2'), (3, 'zone 3'), (4, 'ZONE4'), (5, 'Zone5')]:
            with self.subTest(label=label):
                text = f'## 47周 (FTP183W)\n- 2026-11-18: **{label}** 4×6min 201W [fit](bike_inside/test.fit)'
                c = a.md_context('test.fit', text)
                self.assertEqual(c['zone'], zone)
                self.assertEqual(c['kind'], 'steady' if zone in (2, 3) else 'interval')
                self.assertEqual(c['declared_work_durations_s'], [360] * 4)

    def test_activation_session_range_not_work_duration(self):
        text = '## 34周 (FTP175W)\n- 2026-08-19: **CP5激活** 25–35min [fit](bike_inside/test.fit)'
        self.assertEqual(a.md_context('test.fit',text)['declared_work_durations_s'],[])

    def test_three_mixed_duration_bouts(self):
        text = '## 23周 (FTP162W)\n- 2026-06-07: **4区** 20min + 10min + 10min 162W [fit](bike_inside/test.fit)'
        self.assertEqual(a.md_context('test.fit',text)['declared_work_durations_s'],[1200,600,600])

    def test_drift_formula_and_caution(self):
        f = frame([120.]*120)
        f.loc[60:,'heart_rate'] = 150
        self.assertAlmostEqual(a.split_halves(f)['decoupling_pct'],7.143,places=3)
        f.loc[1,'timer_paused'] = True
        self.assertTrue(a.split_halves(f)['quality_caution'])


class ArchiveRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (a.OUT/'activities').glob('*.json')}

    def test_all_19_initial_activities_present(self):
        initial = [d for d in self.docs.values() if 31 <= int(d['activity_id'][:2]) <= 37 and 'page_source' not in d and d['context']['date_local'] <= '2026-09-09']
        self.assertEqual(len(initial),19)

    def test_coverage_ranges_and_tail_lengths(self):
        def walk(obj):
            if isinstance(obj,dict):
                if 'span_s' in obj and 'recorded_s' in obj:
                    self.assertLessEqual(obj['recorded_s'],obj['span_s'])
                    for key in ('valid_power_s','valid_hr_s','valid_cadence_s'):
                        if key in obj: self.assertLessEqual(obj[key],obj['recorded_s'])
                if 'start_s' in obj and 'end_s_exclusive' in obj:
                    self.assertLessEqual(obj['start_s'],obj['end_s_exclusive'])
                    if 'metrics' in obj: self.assertEqual(obj['end_s_exclusive']-obj['start_s'],obj['metrics']['span_s'])
                if 'tail_windows_s' in obj:
                    for seconds, v in obj['tail_windows_s'].items():
                        if v is not None: self.assertEqual(v['span_s'],int(seconds))
                for v in obj.values(): walk(v)
            elif isinstance(obj,list):
                for v in obj: walk(v)
            elif isinstance(obj,float):
                self.assertTrue(np.isfinite(obj))
        for d in self.docs.values(): walk(d)

    def test_september9_known_boundaries_and_hr(self):
        d = self.docs['37周_09_09_194W']
        b = d['intervals']['work_bouts']
        self.assertEqual([(x['start_s'],x['end_s_exclusive']) for x in b],[(139,505),(745,1111),(1350,1717),(1957,2322)])
        self.assertEqual([x['metrics']['span_s'] for x in b],[366,366,367,365])
        self.assertAlmostEqual(b[-1]['tail_windows_s']['60']['avg_hr_bpm'],185.417,places=3)
        self.assertAlmostEqual(b[0]['ending_comparison_windows_s']['360']['avg_power_w'],194.022,places=3)

    def test_august29_two_minute_fragment_not_lost(self):
        d = self.docs['35周_08_29_175W']['intervals']
        self.assertEqual(len(d['work_bouts']),3)
        self.assertEqual(d['candidate_sets'][1]['work_span_s'],600)
        self.assertTrue(d['candidate_sets'][1]['fragmented'])
        self.assertLess(d['candidate_sets'][1]['longest_continuous_bout_s'],600)

    def test_first_july29_hr_excluded_but_raw_retained(self):
        b = self.docs['31周_07_29_185W']['intervals']['work_bouts'][0]
        self.assertIsNone(b['metrics']['avg_hr_bpm'])
        self.assertEqual(b['metrics']['valid_hr_s'],0)
        self.assertIsNotNone(b['metrics']['raw_avg_hr_bpm'])

    def test_activation_four_separate_sets(self):
        d = self.docs['34周_08_19_222W']
        self.assertEqual(d['context']['declared_work_durations_s'],[20,30,30,30])
        self.assertEqual(len(d['intervals']['candidate_sets']),4)

    def test_cp5_is_300_seconds_not_ftp_estimate(self):
        t = self.docs['34周_08_23_CP5_214W']['test']['best_continuous_window']
        self.assertEqual(t['metrics']['span_s'],300)
        self.assertAlmostEqual(t['metrics']['avg_power_w'],214.5,delta=1)

    def test_latest_lsd_drift_baseline(self):
        d = self.docs['36周_09_06_117W']['steady']['decoupling_after_recording_20min']['result']
        self.assertAlmostEqual(d['decoupling_pct'],5.84,delta=.05)

    def test_june_import_count_ftp_and_no_invented_readiness(self):
        docs=[d for d in self.docs.values() if 23 <= int(d['activity_id'][:2]) <= 26]
        self.assertEqual(len(docs),11)
        for d in docs:
            self.assertEqual(d['context']['ftp_reference_w'],162)
            self.assertTrue(all(v is None for v in d['context']['readiness'].values()))

    def test_june7_not_falsely_two_by_twenty(self):
        d=self.docs['23周_06_07_162W']
        self.assertEqual([b['metrics']['span_s'] for b in d['intervals']['work_bouts']],[1200,600,600])
        self.assertEqual(d['context']['declared_work_durations_s'],[1200,600,600])

    def test_june21_one_second_gap_not_claimed_rest(self):
        d=self.docs['25周_06_21_161W']
        self.assertEqual(len(d['intervals']['candidate_sets']),3)
        self.assertTrue(d['intervals']['candidate_sets'][1]['fragmented'])
        self.assertEqual(d['quality']['timer_pauses'],[])
        self.assertEqual(d['quality']['missing_records'][0]['duration_s'],1)

    def test_june28_ten_minute_work_is_not_test(self):
        d=self.docs['26周_06_28_161W']
        self.assertNotIn('test',d)
        self.assertEqual(d['intervals']['work_bouts'][0]['metrics']['span_s'],600)


if __name__ == '__main__':
    unittest.main()
