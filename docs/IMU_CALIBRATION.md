\# IRIS IMU Calibration and Validation



\## Objective



Develop and validate a reusable six-axis inertial sensing subsystem for indoor autonomous navigation, relative heading estimation, vehicle orientation monitoring, and future visual-inertial sensor fusion.



\## Hardware



\- Raspberry Pi 5, 4 GB RAM

\- SunFounder PiCar-X and Robot HAT

\- MPU6500-compatible six-axis IMU

\- I2C bus: 1

\- I2C address: 0x68

\- WHO\_AM\_I register: 0x75

\- Observed sensor identity: 0x70

\- Accelerometer range: +/-2g

\- Gyroscope range: +/-250 degrees per second

\- Target software sampling frequency: 50 Hz



The module was originally identified as an MPU6050, but the observed WHO\_AM\_I value matches an MPU6500-compatible identifier.



\## Coordinate Convention



Vehicle coordinates:



\- X: forward

\- Y: left

\- Z: upward



Observed sensor-to-vehicle transformation:



\- Vehicle X = -Sensor X

\- Vehicle Y = -Sensor Y

\- Vehicle Z = Sensor Z



This transformation is applied mathematically to the accelerometer and gyroscope measurements.



\## Initial Gyroscope Calibration



Collected 1,000 stationary samples over 20 seconds at 50 Hz.



Initial measured gyroscope bias:



| Axis | Bias (deg/s) |

|---|---:|

| X | 0.315130 |

| Y | -1.413656 |

| Z | 0.967924 |



Independent validation used 3,000 additional samples over 60 seconds.



| Axis | Raw drift (deg) | Corrected drift (deg) | Reduction |

|---|---:|---:|---:|

| X | 18.562676 | -0.338811 | 98.17% |

| Y | -85.029592 | -0.238552 | 99.72% |

| Z | 58.469737 | 0.413688 | 99.29% |



\## Power-Cycle Validation



Reusing the previous bias following a complete shutdown and restart produced corrected drift of:



\- X: -4.724850 degrees

\- Y: 1.372930 degrees

\- Z: 3.625301 degrees



The X and Z axes exceeded the provisional acceptance threshold of 3 degrees per minute.



This established the need for session-specific startup calibration rather than relying indefinitely on fixed gyroscope bias parameters.



\## Automatic Startup Calibration



The startup calibration procedure uses:



1\. Thirty seconds of sensor stabilization.

2\. Collection of 1,000 stationary samples.

3\. Statistical estimation of current gyroscope bias.

4\. Screening of gyroscope and accelerometer measurement variability.

5\. Rejection of abnormal stationary gravity measurements.

6\. Application of session-specific gyroscope bias correction.



The caller must ensure physical stationarity and disabled drive motors during calibration. Statistical screening alone cannot guarantee stationarity.



Independent 60-second validation:



| Axis | Startup bias (deg/s) | Residual bias (deg/s) | Corrected drift (deg) |

|---|---:|---:|---:|

| X | 0.237641 | 0.001366 | 0.080986 |

| Y | -1.387145 | -0.002891 | -0.175717 |

| Z | 1.026206 | 0.000399 | 0.021973 |



All axes passed the preliminary acceptance criteria.



\## Rotation Repeatability



Four blind manual rotation trials were performed with motors disconnected.



| Trial | Target (deg) | Measured (deg) | Absolute error (deg) |

|---|---:|---:|---:|

| 1 | 90 | 90.636 | 0.636 |

| 2 | -90 | -90.602 | 0.602 |

| 3 | 90 | 89.569 | 0.431 |

| 4 | -90 | -90.108 | 0.108 |



Mean absolute error: 0.444 degrees.



Maximum absolute error: 0.636 degrees.



Four of four trials passed the provisional five-degree error threshold.



The physical reference angles were established manually. These measurements should not be interpreted as laboratory-certified angular accuracy or powered vehicle turning accuracy.



Earlier exploratory handheld trials were excluded from the repeatability summary because of physical lifting and measurement-feedback adjustments.



\## Six-Position Accelerometer Calibration



Six stationary orientations were captured:



\- Upright

\- Upside down

\- Nose up

\- Nose down

\- Left side up

\- Right side up



Each orientation used 250 samples.



Calibration parameters:



| Axis | Bias (g) | Scale correction |

|---|---:|---:|

| X | -0.003641 | 1.004230824 |

| Y | -0.0096875 | 1.004148640 |

| Z | 0.044329 | 0.990846559 |



Correction equation:



corrected = (raw - bias) \* scale



Vehicle coordinate mapping is applied after sensor calibration.



\## Independent Accelerometer Validation



Three additional stationary orientations were evaluated without recalculating calibration parameters.



| Position | Raw magnitude (g) | Corrected magnitude (g) | Error |

|---|---:|---:|---:|

| Upright | 1.054720 | 1.001250 | 0.125% |

| Nose tilted up | 1.044651 | 0.998219 | 0.178% |

| Left side tilted up | 1.049804 | 0.998879 | 0.112% |



Mean absolute error: 0.001384g.



Mean percentage error: 0.138%.



All three positions passed independent validation.



The calibration was performed using manually supported orientations rather than a precision fixture.



\## Software Implementation



Files:



\- config/imu\_calibration.json

\- src/hardware/mpu6050.py

\- src/localization/yaw.py

\- src/localization/orientation.py

\- simulation/test\_imu.py

\- simulation/test\_orientation.py



The permanent IMU driver preserves the existing legacy MPU6050 interface and adds:



\- Verified sensor identification

\- Six-axis I2C read operations

\- Physical unit conversion

\- Persistent accelerometer calibration

\- Automatic startup gyroscope calibration

\- Vehicle coordinate transformation

\- Timestamped samples

\- Communication failure invalidation



The orientation estimator uses complementary filtering for roll and pitch and integrates calibrated gyroscope measurements for relative yaw.



Gyroscope bias is corrected only once, inside the modern IMU driver.



\## Simulation Validation



\- Existing autonomy tests: 38 passed

\- Dedicated IMU tests: 15 passed

\- Orientation estimator tests: 12 passed

\- Total Windows simulation tests: 65 passed, zero failures



\## Physical Software Validation



The permanent driver and orientation estimator were deployed to an isolated validation directory on Raspberry Pi.



Command:



sudo python3 -m src.localization.orientation --bus 1 --duration 60



Results:



\- Automatic startup calibration completed successfully.

\- Orientation monitor ran for the requested 60-second experiment.

\- Final roll: -1.011 degrees.

\- Final pitch: 1.112 degrees.

\- Final relative yaw: 0.673 degrees.

\- Gravity correction remained available throughout the printed measurements.

\- No communication errors were reported.

\- No movement commands were dispatched.



\## Limitations



\- Relative yaw accumulates error over time.

\- The IMU does not provide an absolute heading.

\- Acceleration integration alone is insufficient for reliable long-term position estimation.

\- Complementary filtering cannot fully distinguish gravity from all forms of linear acceleration.

\- Calibration was performed using manually established orientations.

\- Long-duration, dynamic, vibration and temperature-dependent performance remain to be characterized.

\- Motor operation under load and independent emergency-stop mechanisms remain unverified.



\## Final Status



Initial IMU hardware characterization, calibration, software implementation, simulated testing, and stationary physical validation are complete.



The subsystem is validated for initial navigation integration, not unrestricted autonomous driving.



Next phases:



1\. Ultrasonic obstacle sensing and latency measurement.

2\. Lightweight object detection benchmarking.

3\. Motor power and safety verification.

4\. Closed-loop vehicle rotation using IMU feedback.

5\. Visual odometry and visual-inertial fusion.
