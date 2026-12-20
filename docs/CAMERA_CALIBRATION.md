

\# IRIS — Camera Calibration



Date: December 20, 2026



\## Hardware and environment



\- Raspberry Pi 5, 4 GB RAM

\- SunFounder PiCar-X

\- OV5647 camera

\- Capture resolution: 1296 x 972

\- OpenCV 4.13.0

\- Checkerboard: 9 x 7 squares

\- Internal corners: 8 x 6 (48)

\- Drive motors disconnected during experimentation

\- MPU6050 integration deferred



\## Calibration dataset



\- Images captured: 26

\- Images accepted: 17

\- Images rejected: 9

\- Detection success rate: 65.38%

\- Total calibration correspondences: 816



Images were captured from varying camera pan and tilt

angles, checkerboard positions and distances.



Invalid checkerboard detections were automatically excluded.



\## Camera intrinsic matrix



K = \[

&#x20;   \[1110.64402, 0, 639.960070],

&#x20;   \[0, 1113.33910, 502.337076],

&#x20;   \[0, 0, 1]

]



\## Distortion coefficients



OpenCV pinhole distortion coefficient order:



\- k1: 0.11878893

\- k2: -0.36741197

\- p1: 0.00246171

\- p2: -0.00230756

\- k3: 0.22520254



\## Reprojection error



| Metric | RMS error |

|---|---:|

| Overall calibration | 0.5279 px |

| Lowest image error | 0.3292 px |

| Highest image error | 0.7483 px |



\## Independent validation



Four previously unseen checkerboard images were evaluated

using fixed camera intrinsics and independently estimated

checkerboard poses.



| Image | RMS error |

|---|---:|

| validation\_1.jpg | 0.7270 px |

| validation\_2.jpg | 0.5582 px |

| validation\_3.jpg | 0.6780 px |

| validation\_4.jpg | 0.4601 px |

| Overall | 0.6147 px |



\- Validation images accepted: 4/4

\- Camera parameters unchanged during validation

\- Visual undistortion inspection passed



\## Implemented modules



\- src/localization/camera\_calibration.py

\- src/localization/validate\_calibration.py



Generated calibration artifact:



\- local\_data/calibration/camera\_intrinsics.json



Private photographs and generated comparison images

remain local and are not committed to GitHub.



\## Status and limitations



Validated for initial monocular visual odometry experiments.



The calibration applies to the tested camera resolution,

sensor configuration and lens focus.



Checkerboard coordinates currently use square units because

the physical square dimensions have not been confirmed.



Extreme image-edge coverage remains limited.



Camera-to-robot and camera-to-IMU extrinsic calibration,

metric motion estimation and Visual SLAM remain pending.



\## Next steps



1\. Benchmark ORB and SIFT using actual robot camera images.

2\. Track visual features across consecutive frames.

3\. Estimate relative camera rotation and translation.

4\. Implement monocular visual odometry.

5\. Investigate Visual SLAM and loop closure.

6\. Integrate MPU6050 and investigate sensor fusion.

7\. Connect geometric mapping with semantic navigation.



