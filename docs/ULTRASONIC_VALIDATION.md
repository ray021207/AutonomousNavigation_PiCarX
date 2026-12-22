\# IRIS Ultrasonic Sensor Validation



Date: December 21, 2026



\## Objective



Evaluate ultrasonic obstacle detection accuracy, measurement latency,

failure handling, and sampling performance before autonomous navigation

and physical braking experiments.



\## Hardware and Software



\- Raspberry Pi 5, 4 GB RAM

\- SunFounder PiCar-X

\- Robot HAT ultrasonic sensor

\- Single measurement attempt

\- Sensor timeout: 20 ms

\- Target polling frequency: 10 Hz

\- Drive motors disconnected during experiments



\## Static Benchmark



| Target | Median latency | Decision |

|---|---:|---|

| Cardboard at 15 cm | 2.269 ms | STOP |

| Cardboard at 30 cm | 3.164 ms | SLOW |

| Cardboard at 60 cm | 4.898 ms | CLEAR |

| Cushion at 15 cm | 21.141 ms | STOP |



\## Difficult Obstacles



Angled cardboard, narrow objects, and soft cushions were evaluated

in separate stationary experiments.



Missing ultrasonic echoes were treated as invalid measurements,

resulting in STOP decisions.



This does not establish that every physical obstacle is detectable.



\## Retry Optimization



Soft cushion benchmark:



\- Default retry configuration: 60.194 ms median latency

\- Single-attempt configuration: 21.148 ms median latency

\- Latency reduction: approximately 64.9%

\- Speedup: approximately 2.85x



Single-attempt measurements were selected for the ultrasonic driver.



\## Sampling Performance



Previous dynamic experiment:



\- Samples: 240

\- Duration: 24 seconds

\- Actual sampling rate: 10 Hz

\- Median measurement-to-decision latency: 2.533 ms

\- P95 measurement-to-decision latency: 4.955 ms

\- Maximum measurement-to-decision latency: 4.991 ms

\- Missed deadlines: 0



Manual obstacle repositioning introduced timing uncertainty.

These results do not establish physical obstacle response time.



\## Final Stationary Validation



Target distance: 60 cm.



Measurements began only after manual confirmation that the target

was stationary.



\- Samples: 100

\- Correct decisions: 100/100

\- Invalid readings: 0

\- Minimum distance: 60.730 cm

\- Maximum distance: 62.100 cm

\- Mean distance: 60.984 cm

\- Median distance: 60.800 cm

\- Standard deviation: 0.332 cm

\- Mean absolute distance error: 0.984 cm

\- Maximum absolute distance error: 2.100 cm

\- Median latency: 4.898 ms

\- Maximum latency: 5.006 ms



Result: PASS for the tested stationary conditions.



Earlier anomalous readings coincided with reported manual

target positioning. They were not reproduced in the final

stationary test.



\## Permanent Implementation



\### src/hardware/ultrasonic.py



\- Single measurement attempt

\- Monotonic acquisition timestamp

\- Communication exception handling

\- Preserved existing sensor interface



\### src/hardware/monitor\_ultrasonic.py



\- Scheduled 10 Hz polling

\- Configurable sample count

\- Manual start confirmation

\- Median, P95 and maximum latency measurements

\- Scheduling overrun monitoring

\- Ultrasonic-only initialization

\- No motor commands



The permanent monitor still requires direct Raspberry Pi validation.



\### simulation/test\_ultrasonic.py



12 unit tests covering:



\- Single-attempt measurement

\- Valid measurements

\- Invalid echoes and timeouts

\- Communication failures

\- Measurement timestamps

\- Distance thresholds

\- Stale measurements

\- Speed limiting

\- Software stop decisions



\## Regression Results



| Suite | Tests passed |

|---|---:|

| Autonomous navigation | 38 |

| Six-axis IMU | 15 |

| Orientation estimation | 12 |

| Ultrasonic sensing | 12 |

| Total | 77 |



All 77 tests passed on Windows.



\## Current Limitations



\- Physical motor stopping latency has not been measured.

\- Physical braking distance has not been measured.

\- Speed settings are not calibrated physical velocities.

\- Safe maximum driving speed remains unverified.

\- Independent motor watchdog and cutoff remain pending.

\- Ultrasonic performance under concurrent camera inference

&#x20; remains unverified.

\- Stationary experiments cannot guarantee detection of every obstacle.



\## Next Steps



1\. Validate the permanent ultrasonic monitor on Raspberry Pi.

2\. Benchmark lightweight object detection models.

3\. Profile concurrent IMU, ultrasonic and vision workloads.

4\. Establish independent motor cutoff and watchdog behavior.

5\. Conduct supervised motor and physical braking experiments.

6\. Integrate validated sensing and movement subsystems.



No movement was dispatched during these ultrasonic experiments.

