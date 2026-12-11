import json
from pathlib import Path
import subprocess
import sys
import unittest

from geographic_participation_replay import MovingObservation, NeighborhoodReplay, ParticipationNetworkReplay, Position


class GeographicParticipationTests(unittest.TestCase):
    def setUp(self):
        self.replay = NeighborhoodReplay(Position(10, 0))
        self.origin = Position(0, 0)

    def step(self, now, observation=None):
        return self.replay.step(now=now, observer=self.origin, observation=observation)

    def test_replays_real_cli(self):
        script = Path(__file__).with_name('geographic_participation_replay.py')
        for scenario, expected in [('pass-by', 'outside'), ('stale', 'unknown'), ('boundary', 'uncertain')]:
            with self.subTest(scenario=scenario):
                result = subprocess.run([sys.executable, '-B', str(script), scenario],
                                        capture_output=True, text=True, check=True)
                self.assertEqual(result.stderr, '')
                self.assertEqual(json.loads(result.stdout), [
                    {'fixed': 'nearby', 'moving': 'nearby', 'action': None},
                    {'fixed': 'nearby', 'moving': expected, 'action': None},
                ])

    def test_total_uncertainty_controls_upper_and_lower_bounds(self):
        for center, expected in [(-109, 'outside'), (-108, 'uncertain'), (-92, 'nearby')]:
            with self.subTest(center=center):
                replay = NeighborhoodReplay(Position(center, 4))
                self.assertEqual(replay.step(now=0, observer=Position(0, 4))['fixed'], expected)

    def test_duplicate_future_and_older_callbacks_are_atomic(self):
        self.assertEqual(self.step(0)['moving'], 'unknown')
        self.step(3, MovingObservation(3, Position(150, 0)))
        for captured_at in (2, 3, 101):
            with self.subTest(captured_at=captured_at):
                with self.assertRaises(ValueError):
                    self.step(100, MovingObservation(captured_at, self.origin))
        self.assertEqual(self.step(7)['moving'], 'outside')
        self.assertEqual(self.step(8)['moving'], 'unknown')
        with self.assertRaises(ValueError):
            self.step(7)
        self.assertEqual(self.step(8, MovingObservation(8, self.origin))['moving'], 'nearby')

    def test_two_moving_creatures_do_not_share_recency_or_identity(self):
        script = Path(__file__).with_name('geographic_participation_replay.py')
        process = subprocess.run([sys.executable, '-B', str(script), 'shared-crossing'],
                                 capture_output=True, text=True, check=True)
        self.assertEqual(process.stderr, '')
        self.assertEqual(json.loads(process.stdout), [
            {'participants': {'cafe': 'nearby', 'bus': 'nearby', 'taxi': 'unknown'}, 'action': None},
            {'participants': {'cafe': 'nearby', 'bus': 'unknown', 'taxi': 'nearby'}, 'action': None},
        ])

    def test_stale_observer_does_not_confirm_fixed_or_moving_presence(self):
        script = Path(__file__).with_name('geographic_participation_replay.py')
        process = subprocess.run([sys.executable, '-B', str(script), 'observer-outage'],
                                 capture_output=True, text=True, check=True)
        self.assertEqual(process.stderr, '')
        self.assertEqual(json.loads(process.stdout), [
            {'participants': {'cafe': 'nearby', 'bus': 'nearby'}, 'action': None},
            {'participants': {'cafe': 'unknown', 'bus': 'unknown'}, 'action': None},
            {'participants': {'cafe': 'nearby', 'bus': 'nearby'}, 'action': None},
        ])

    def test_older_observer_sample_rejects_whole_frame_without_advancing_clock(self):
        network = ParticipationNetworkReplay(fixed={'cafe': self.origin}, moving=['bus'])
        far = Position(150, 0)
        network.step(now=5, observer=MovingObservation(5, self.origin),
                     arrivals=[('bus', MovingObservation(5, far))])
        for captured_at in (4, 5, 11):
            with self.subTest(captured_at=captured_at):
                with self.assertRaises(ValueError):
                    network.step(now=10, observer=MovingObservation(captured_at, far),
                                 arrivals=[('bus', MovingObservation(10, self.origin))])
        self.assertEqual(network.step(now=6)['participants'],
                         {'cafe': 'nearby', 'bus': 'outside'})

    def test_rejected_participant_does_not_replace_valid_observer(self):
        network = ParticipationNetworkReplay(fixed={'cafe': self.origin}, moving=['bus'])
        network.step(now=1, observer=MovingObservation(1, self.origin),
                     arrivals=[('bus', MovingObservation(1, self.origin))])
        with self.assertRaises(ValueError):
            network.step(now=4, observer=MovingObservation(4, Position(200, 0)),
                         arrivals=[('bus', MovingObservation(1, self.origin))])
        self.assertEqual(network.step(now=2)['participants'],
                         {'cafe': 'nearby', 'bus': 'nearby'})

    def test_delayed_observer_uses_capture_time_and_no_observer_is_unknown(self):
        network = ParticipationNetworkReplay(fixed={'cafe': self.origin}, moving=['bus'])
        first = network.step(now=4, arrivals=[('bus', MovingObservation(4, self.origin))])
        self.assertEqual(first['participants'], {'cafe': 'unknown', 'bus': 'unknown'})
        delayed = network.step(now=5, observer=MovingObservation(0, self.origin))
        self.assertEqual(delayed['participants'], first['participants'])
        current = network.step(now=5, observer=MovingObservation(5, self.origin))
        self.assertEqual(current['participants'], {'cafe': 'nearby', 'bus': 'nearby'})

    def test_rejected_batch_leaves_both_creatures_and_clock_unchanged(self):
        network = ParticipationNetworkReplay(fixed={'cafe': Position(10, 0)}, moving=['bus', 'taxi'])
        near, far = self.origin, Position(200, 0)
        network.step(now=1, observer=near, arrivals=[
            ('bus', MovingObservation(1, near)), ('taxi', MovingObservation(1, far)),
        ])
        with self.assertRaises(ValueError):
            network.step(now=7, observer=near, arrivals=[
                ('bus', MovingObservation(7, far)), ('taxi', MovingObservation(1, near)),
            ])
        self.assertEqual(network.step(now=2, observer=near)['participants'],
                         {'cafe': 'nearby', 'bus': 'nearby', 'taxi': 'outside'})

    def test_delayed_sample_uses_capture_not_delivery_time(self):
        self.assertEqual(self.step(10, MovingObservation(5, self.origin))['moving'], 'unknown')


if __name__ == '__main__':
    unittest.main()
