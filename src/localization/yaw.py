"""Relative yaw from timestamped gyro samples.

Assumes a flat, rigidly mounted robot and a verified vertical axis.
Yaw is unwrapped and will drift; this is not an absolute pose estimate.
"""
from dataclasses import dataclass
import math
import statistics


def finite(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


@dataclass(frozen=True)
class GyroSample:
    timestamp: float
    degrees_per_second: float


def stationary_bias(samples, min_samples=20, max_stddev=1.0):
    samples = tuple(samples)
    if len(samples) < min_samples:
        raise ValueError("Not enough stationary samples")
    velocities = [s.degrees_per_second for s in samples]
    timestamps = [s.timestamp for s in samples]
    if not all(map(finite, velocities + timestamps)):
        raise ValueError("Invalid gyro sample")
    if any(b <= a for a, b in zip(timestamps, timestamps[1:])):
        raise ValueError("Timestamps must strictly increase")
    if statistics.pstdev(velocities) > max_stddev:
        raise ValueError("Gyro appears unstable; keep robot stationary")
    return statistics.mean(velocities)


class YawEstimator:
    def __init__(self, bias=0.0, max_gap=0.25, axis_sign=1):
        if not finite(bias) or not finite(max_gap) or max_gap <= 0:
            raise ValueError("Invalid calibration")
        if axis_sign not in (-1, 1):
            raise ValueError("Axis sign must be +1 or -1")
        self.bias, self.max_gap, self.axis_sign = bias, max_gap, axis_sign
        self.yaw = 0.0
        self.previous = None
        self.valid = True

    def update(self, sample):
        if not self.valid:
            raise RuntimeError("Invalid estimate; reset with a new reference")
        if not finite(sample.timestamp) or not finite(sample.degrees_per_second):
            self.valid = False
            raise ValueError("Invalid gyro sample")
        if self.previous is not None:
            dt = sample.timestamp - self.previous.timestamp
            if not 0 < dt <= self.max_gap:
                self.valid = False
                raise ValueError("Nonmonotonic or missing samples: estimate invalid")
            average = (sample.degrees_per_second +
                       self.previous.degrees_per_second) / 2 - self.bias
            self.yaw += average * dt * self.axis_sign
        self.previous = sample
        return self.yaw
