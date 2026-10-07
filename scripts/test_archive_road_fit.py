"""Outdoor checks: sensor absence, synthetic climbs and pause boundaries."""
import unittest
from unittest.mock import patch

import numpy as np

import archive_recent_fit as a
import archive_road_fit as road
import archive_training as t
import analyze_road_tail as tail
from test_archive_recent_fit import frame


class RoadTests(unittest.TestCase):
    def slope(self,n=700):
        f=frame([np.nan]*n)
        f['distance']=np.arange(n)*4.
        f['altitude']=np.arange(n)*.2+50.
        return f

    def test_road_context_needs_no_declared_watts_or_zone(self):
        text='## 39周(FTP183W)\n- 2026-09-26: 路骑 14:52 3.31KM 177AHR [fit](bike_inside/road.fit)'
        c=a.md_context('road.fit',text)
        self.assertEqual(c['kind'],'road_ride')
        self.assertIsNone(c['zone'])
        self.assertIsNone(c['declared_target_w'])
        self.assertEqual(c['declared_work_durations_s'],[])

    def test_constant_slope_gravity_is_not_measured_power(self):
        climbs,grade=road.climb_candidates(self.slope(),66.7)
        self.assertEqual(len(climbs),1)
        self.assertAlmostEqual(grade.dropna().mean(),5.)
        self.assertAlmostEqual(climbs[0]['gravitational_component_w'],66.7*9.80665*.2,places=3)
        self.assertIsNone(climbs[0]['avg_measured_power_w'])

    def test_climbs_do_not_bridge_short_pause(self):
        f=self.slope(1000); f.loc[499:500,'timer_paused']=True
        climbs,grade=road.climb_candidates(f,66.7)
        self.assertEqual(len(climbs),2)
        self.assertTrue(grade.iloc[485:515].isna().all())
        self.assertLess(climbs[0]['end_s_exclusive'],499)
        self.assertGreater(climbs[1]['start_s'],500)

    def test_missing_power_and_one_second_gap_do_not_create_test(self):
        f=self.slope()
        self.assertTrue(all(v is None for v in road.best_power_windows(f).values()))
        f=frame([183.]*1200); f.loc[600,'record_present']=False
        self.assertIsNone(road.best_power_windows(f)['1200'])

    def test_archived_no_power_and_split_ride(self):
        docs=[t.read(p) for p in (t.OUT/'activities').glob('39周_2026-*.json')]
        self.assertEqual(len(docs),4)
        self.assertEqual(len({d['user_annotations']['activity_group_id'] for d in docs}),3)
        for d in docs:
            self.assertEqual(d['context']['mode'],'outdoor')
            self.assertIsNone(d['session']['estimated_tss'])
            self.assertIsNone(d['session']['avg_power_w'])
            self.assertEqual(sum(b['observed_s'] for b in d['road']['hr_bands']),d['road']['hr_active']['valid_s'])
            self.assertEqual(d['road']['system_mass_kg'],66.7)
            self.assertEqual(d['fit_inventory']['record']['fields']['power']['valid_messages'],0)

    def test_cached_road_does_not_decode(self):
        with patch.object(road,'FitFile',side_effect=AssertionError('Unexpected road decode')):
            self.assertTrue(t.update_file('39周_2026-09-26.fit').startswith('cached'))

    def test_tail_bins_exclude_early_ride_and_boundary_is_disjoint(self):
        f=self.slope(1000)
        f['altitude']=50.
        f['speed']=np.r_[np.full(500,25/3.6),np.full(250,27/3.6),np.full(250,30/3.6)]
        f['distance']=f.speed.cumsum()
        f['heart_rate']=np.r_[np.full(500,120.),np.full(500,165.)]
        bins,eligible=tail.compare(f,500,66.7)
        self.assertFalse(eligible.iloc[:500].any())
        self.assertEqual([b['avg_hr_bpm'] for b in bins],[165.,165.])
        self.assertEqual([b['avg_speed_kmh'] for b in bins],[27.,30.])
        self.assertLessEqual(sum(b['observed_s'] for b in bins),500)

    def test_flat_power_uses_air_speed_force_times_ground_speed(self):
        v=30/3.6
        expected=(.5*1.18*.32*(v+2)**2*v+66.7*9.80665*.005*v)/.97
        self.assertAlmostEqual(tail.power_components(v,headwind_ms=2),expected)
        self.assertLess(tail.power_components(v,headwind_ms=-2),tail.power_components(v))
        self.assertGreater(tail.power_components(v,grade=.005),tail.power_components(v))


if __name__=='__main__': unittest.main()
