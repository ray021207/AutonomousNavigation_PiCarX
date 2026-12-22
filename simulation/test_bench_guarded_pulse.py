import unittest
from scripts.bench_guarded_pulse import pulse_if_clear


class Robot:
    def __init__(self):
        self.log = []
    def forward(self, speed):
        self.log.append(("FORWARD", speed))
    def stop(self):
        self.log.append(("STOP",))


class Sensor:
    def __init__(self, distances, clock):
        self.distances = iter(distances)
        self.clock = clock
    def read(self):
        return next(self.distances), self.clock()


class BenchGateTests(unittest.TestCase):
    def setUp(self):
        self.time = 1.0
        self.robot = Robot()
    def clock(self):
        return self.time
    def sleep(self, delay):
        self.time += delay
    def run_case(self, distances):
        return pulse_if_clear(self.robot, Sensor(distances, self.clock), clock=self.clock, sleep=self.sleep)
    def test_clear_single_pulse(self):
        self.assertEqual(self.run_case([60,60,60]), "PULSE_STOP_REQUESTED")
        self.assertEqual(self.robot.log, [("FORWARD",10),("STOP",)])
        self.assertAlmostEqual(self.time, 1.4)
    def test_blocked_no_pulse(self):
        self.assertEqual(self.run_case([15]), "BLOCKED_OR_INVALID")
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_slow_no_pulse(self):
        self.assertEqual(self.run_case([30]), "BLOCKED_OR_INVALID")
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_obstacle_during_checks(self):
        self.assertEqual(self.run_case([60,60,15]), "BLOCKED_OR_INVALID")
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_invalid_no_pulse(self):
        self.assertEqual(self.run_case([None]), "BLOCKED_INVALID_READING")
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_exception_attempts_stop(self):
        with self.assertRaises(StopIteration):
            self.run_case([])
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_expired_before_dispatch(self):
        times = iter([1.,1.,1.,1.,1.,1.,1.6])
        clock = lambda: next(times)
        self.assertEqual(pulse_if_clear(self.robot, Sensor([60]*3, clock), clock=clock, sleep=lambda _:None), "BLOCKED_STALE")
        self.assertEqual(self.robot.log, [("STOP",)])
    def test_forward_error_attempts_stop(self):
        def fail(speed):
            self.robot.log.append(("FORWARD", speed))
            raise RuntimeError("simulated actuator error")
        self.robot.forward = fail
        with self.assertRaises(RuntimeError):
            self.run_case([60]*3)
        self.assertEqual(self.robot.log, [("FORWARD",10),("STOP",)])


if __name__ == '__main__':
    unittest.main()
