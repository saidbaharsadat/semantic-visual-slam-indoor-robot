# Live monocular YOLO + person-masked ORB-SLAM3 demonstration (November 2026)

This is a **later live implementation of the same research project** presented in class. The original classroom presentation, trajectories, mapping figures, and quantitative results were obtained from the **TUM RGB-D `freiburg3_walking_xyz` recorded dataset**. The Android-camera demonstration was implemented afterward and must not be confused with the dataset evaluation.

## What currently works

- Android **IP Webcam** supplies a live color stream to Ubuntu 22.04 running through WSL2 on Windows 11.
- A Python launcher uses **YOLO26s-seg** to detect/segment all supported objects, builds an exclusion mask for the **person class only**, and dilates it with a 9 × 9 kernel.
- Each 960 × 540 BGR image and corresponding 8-bit `allowedMask` travel via standard input to a custom C++ monocular ORB-SLAM3 receiver. Mask convention: **0 = excluded; 255 = allowed**.
- The modified ORB-SLAM3 front end passes the mask through `System → Tracking → Frame → ORBextractor` and rejects masked-out keypoints before computing their descriptors.
- Pangolin renders the estimated sparse 3D map. OpenCV displays current-frame ORB features, YOLO detections, and a *visualization* of masked camera regions. **The actual SLAM input is the original frame plus a separate binary mask**, rather than the blacked-out preview image.
- The application creates four independent MP4 files. Press **Q** in the YOLO preview for normal shutdown.

This **monocular handheld-camera prototype** is not yet a calibrated, metrically validated live robot system. It is also not the same as the RGB-D semantic point-cloud fusion used for the dataset-based evaluation.

## One-page run summary

### Android

1. Install and open the **IP Webcam** Android app.
2. Choose the camera/video settings and **Start server**.
3. Ensure the Ubuntu computer can reach the phone, and record the current URL displayed on the phone (for example, `http://PHONE_IP:8080`). The address can change between sessions.

### Ubuntu 22.04 / WSL2

Prerequisites: the *separately modified* C++ ORB-SLAM3 fork, the built live receiver, its ORB vocabulary, OpenCV/Pangolin dependencies, Python 3 with NumPy/OpenCV/Ultralytics, CUDA-capable PyTorch (for `device=0`), and the YOLO26s-seg model weights.

The verified local structure is:

```text
~/slam_data/ORB_SLAM3_person_mask_dev/
  person_mask_tests/live_yolo_to_orbslam.py
  person_mask_tests/phone_mono_preliminary.yaml
  Examples_old/Stereo-Inertial/live_masked_mono
  Vocabulary/ORBvoc.txt
~/slam_data/model_comparison/yolo26s-seg.pt
```

The Python launcher currently references a local camera URL in its `CAMERA` variable. Set that value to `http://PHONE_IP:8080/video` for the current phone. **Never publish a personal camera IP or assume that an old university IP still works.**

Build from the **full modified source tree** (only if necessary):

```bash
cd ~/slam_data/ORB_SLAM3_person_mask_dev
cmake --build build_person_mask --target live_masked_mono --parallel 2
```

Run the tested configuration:

```bash
cd ~/slam_data/ORB_SLAM3_person_mask_dev
export PANGOLIN_WINDOW_URI='x11:[double_buffered=false]//'
python3 person_mask_tests/live_yolo_to_orbslam.py
```

Use the Python environment with the required packages installed. The X11 Pangolin setting was necessary to avoid a WSLg EGL initialization failure on the test machine. Move the Android camera **slowly** to give monocular SLAM time to initialize and track.

Stop by pressing **Q** in the YOLO preview. Under `person_mask_tests/`, expect:

```text
live_yolo_detection.mp4
live_slam_input_preview.mp4
live_orbslam_tracking.mp4
live_orbslam_3d_map.mp4
live_keyframes_tum.txt
```

These are demonstration recordings; each file reports nominal 10 FPS but they were captured by **different Python and C++ recording loops**. The published 2 × 2 composite was adjusted to show overall session progress, not frame-level time synchronization.

## Confirmed engineering check

The repeatable C++ extractor smoke test used a 640 × 480 synthetic textured image with half the image excluded. It detected **1,203** keypoints without the mask, **585** inside the excluded half, and **618** after masking, with **zero** remaining in the excluded region. This tests exclusion correctness, **not** a measured improvement in localization accuracy.

## Camera and performance constraints

- Tested live processing and recording: **960 × 540**; YOLO inference used `imgsz=640`.
- Provisional pinhole settings: `fx=700`, `fy=700`, `cx=479.5`, `cy=269.5`, nominal `fps=10`. These are **not** camera calibration measurements.
- Full HD streaming was tried, but processing and viewer recording were reverted to 960 × 540 to reduce load.
- The recorded viewer videos can lag behind Python's YOLO preview; matching an encoded FPS value does not synchronize timestamps or guarantee real-time performance.
- A handheld Android camera was used, without a physical mobile robot.

## Source availability

The Python `semantic-visual-slam-indoor-robot` repository primarily contains the **offline RGB-D semantic mapping** package. The current user-supplied `person_mask_tests` archive contains a live receiver, launcher, camera YAML, and extractor test, but **not the complete patched `ORB_SLAM3_person_mask_dev` C++ fork**. A clean-room rebuild cannot be guaranteed until the full modified C++ source, its build configuration, and dependencies are published. Do not use an unmodified upstream ORB-SLAM3 binary: it lacks the extra allowed-mask argument.

See [experimental results](experiment_log.md) for the separately evaluated offline benchmark. See [development milestones](milestones.md) for completed work and remaining validation.
