\# IRIS Vision and Concurrent Sensor Benchmark



Date: December 21, 2026



\## Hardware



\- Raspberry Pi 5, 4 GB RAM

\- OV5647 camera

\- MPU6500-compatible six-axis IMU

\- Robot HAT ultrasonic sensor

\- CPU-only ONNX Runtime inference

\- Drive motors disconnected



\## OWLv2 Benchmark



Quantized OWLv2 ONNX model.



| Metric | 2 threads | 4 threads |

|---|---:|---:|

| Median inference | 14.187 s | 12.185 s |

| Peak memory | 1228.08 MiB | 1227.67 MiB |

| Throughput | 0.0705 FPS | 0.0821 FPS |



Input resolution: 960 x 960.



OWLv2 successfully recognized cardboard boxes and a chair

in initial camera images, but chair recognition was

inconsistent in subsequent images.



Retained as a candidate for occasional semantic searches.

Current inference latency is unsuitable for continuous

real-time perception.



\## YOLOE-26n Benchmark



YOLOE-26n-seg exported to static ONNX with five object classes.



\- Exported model size: 10.57 MiB

\- Input resolution: 640 x 640

\- ONNX opset: 17

\- CPU execution provider



| Metric | 2 threads | 4 threads |

|---|---:|---:|

| Median inference | 238 ms | 175 ms |

| Peak memory | 194.64 MiB | 194.64 MiB |

| Throughput | 4.208 FPS | 5.730 FPS |



Approximately 69.8x faster inference than the tested

four-thread OWLv2 configuration.



Peak process memory reduced by approximately 84.1%.



YOLOE recognized cardboard boxes at low thresholds but

missed the chair and incorrectly labeled storage furniture.



Detection reliability remains insufficiently validated.

Bounding-box decoder requires parity testing against

native Ultralytics predictions.



Segmentation masks have not been decoded.



Static exported classes cannot be treated as arbitrary

runtime text queries.



YOLOE remains an experimental candidate. Permanent

integration and licensing review are pending.



\## Concurrent Sensor Benchmark



Duration: 60 seconds.



Three separate Python processes:



1\. Calibrated IMU and orientation estimator.

2\. Single-attempt ultrasonic sensor and safety decisions.

3\. YOLOE preprocessing and ONNX inference, two CPU threads.



All workloads started together after IMU calibration

and vision warm-up.



\### IMU Results



\- Expected samples: 3000

\- Actual samples: 3000

\- Actual rate: 50 Hz

\- Median polling interval: 19.999 ms

\- Maximum polling interval: 20.486 ms

\- Median processing latency: 1.737 ms

\- P95 processing latency: 1.980 ms

\- Maximum processing latency: 2.483 ms

\- Relative yaw drift: -0.328 degrees

\- Gravity corrections: 3000

\- Skipped sample slots: 0

\- Deadline overruns: 0



\### Ultrasonic Results



\- Expected samples: 600

\- Actual samples: 600

\- Actual rate: 10 Hz

\- Median polling interval: 100.000 ms

\- Maximum polling interval: 100.126 ms

\- Median processing latency: 4.786 ms

\- P95 processing latency: 4.887 ms

\- Maximum processing latency: 4.963 ms

\- Mean measured distance: 57.962 cm

\- CLEAR decisions: 600

\- Invalid measurements: 0

\- Skipped sample slots: 0

\- Deadline overruns: 0



\### Concurrent Vision Results



\- Completed frames: 227

\- Spillover frames: 1

\- Processing throughput: 3.783 FPS

\- Median preprocessing latency: 25.131 ms

\- Median inference latency: 237.983 ms

\- P95 inference latency: 238.540 ms

\- Maximum inference latency: 258.638 ms

\- Peak process memory: 203.578 MiB



\### System Resources



\- Minimum available system RAM: 3351.9 MiB

\- Maximum swap usage: 0 MiB

\- Final CPU temperature: 55.4 C

\- Throttling flags: 0x0



\## Conclusion



PASS for the tested stationary concurrent workloads.



All requested IMU and ultrasonic samples were collected.

No sensor deadlines were missed while vision inference

was running.



The two-thread YOLOE configuration is a candidate for

further concurrent perception experiments.



\## Limitations



\- Saved image used instead of live camera capture.

\- Concurrent bounding-box and mask decoding not tested.

\- Speech inference not included.

\- Detection accuracy evaluated on only two private images.

\- Physical motor braking and stopping distances unverified.

\- Independent motor watchdog and cutoff pending.

\- Models are experimental, not safety-certified.

\- Benchmark scripts executed through terminal here-documents;

&#x20; permanent reproducible benchmark modules remain pending.



\## Next Steps



1\. Integrate live camera capture with lightweight inference.

2\. Verify detection decoder parity and recognition accuracy.

3\. Repeat concurrent testing with full vision processing.

4\. Implement and validate independent motor cutoff and watchdog.

5\. Conduct supervised motor power-load and braking tests.

6\. Integrate relative-yaw feedback into steering and turning.

7\. Continue semantic mapping and autonomous navigation.



No movement dispatched in any of these experiments.

