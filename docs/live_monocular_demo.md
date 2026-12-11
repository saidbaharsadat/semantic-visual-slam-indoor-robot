# Live monocular YOLO and person-masked ORB-SLAM3

The November 2026 extension runs YOLO26s instance segmentation on an Android
IP Webcam stream and sends each camera frame with its person exclusion mask to
a modified C++ ORB-SLAM3 front end. It records the YOLO overlay, excluded-person
preview, ORB tracking view and sparse 3D map.

![Live person-masked SLAM demonstration](images/live_masked_slam.jpg)

## Implemented behavior

The Python bridge resizes the camera image to 960 × 540 and runs YOLO26s-seg
at `imgsz=640`, confidence 0.20, with full-resolution masks. It displays the
model's supported classes and constructs a mask from the person class. A
9 × 9 dilation enlarges the excluded region around those masks.

On the tested x86-64 system, the binary packet contains a little-endian double
timestamp, two int32
dimensions, BGR image bytes and an 8-bit mask. Nonzero mask pixels permit ORB
features. Zero pixels exclude them. The original image and separate mask pass
through `System → Tracking → Frame → ORBextractor`. The extractor rejects
excluded keypoints before descriptor computation. The patch also exposes the
mask argument in the RGB-D path.

The displayed blacked-out image illustrates the exclusion mask. C++ receives the
original image and the separate allowed mask. The live phone experiment uses
monocular tracking. The earlier TUM experiment uses RGB-D semantic point-cloud
fusion and has its own trajectory evaluation.

## Rebuild the C++ integration

The included patch targets UZ-SLAMLab/ORB_SLAM3 commit
`4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4`. It includes the mask plumbing,
viewer recording, C++17 configuration and the integer global bundle-adjustment
generation counter required by this revision. It adds `live_masked_mono` and
`test_extractor_mask` targets under `build_person_mask/bin`.

The build requires Ubuntu 22.04, GCC, CMake, Eigen3, OpenCV, Pangolin, Boost
serialization and OpenSSL. The tested local toolchain uses GCC 11.4, CMake 3.22.1
and OpenCV 4.5.4. The project's native build workflow pins Pangolin to
`3667bb76edcc3e4111d2bee7935ce204f04026d9`.

Install native dependencies if they are missing.

```bash
sudo apt-get update
sudo apt-get install -y \
  build-essential cmake git pkg-config libopencv-dev libeigen3-dev \
  libglew-dev libgl1-mesa-dev libegl1-mesa-dev libepoxy-dev \
  libx11-dev libxkbcommon-dev libwayland-dev wayland-protocols \
  libjpeg-dev libpng-dev libavcodec-dev libavformat-dev libavutil-dev \
  libswscale-dev libboost-serialization-dev libssl-dev
```

Build the pinned Pangolin dependency if it is missing.

```bash
git clone --recursive https://github.com/stevenlovegrove/Pangolin.git ~/Pangolin-person-mask
git -C ~/Pangolin-person-mask checkout 3667bb76edcc3e4111d2bee7935ce204f04026d9
git -C ~/Pangolin-person-mask submodule update --init --recursive
cmake -S ~/Pangolin-person-mask -B ~/Pangolin-person-mask/build \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF \
  -DBUILD_PANGOLIN_PYTHON=OFF
cmake --build ~/Pangolin-person-mask/build --parallel 2
sudo cmake --install ~/Pangolin-person-mask/build
sudo ldconfig
```

From this research repository, create a fresh ORB-SLAM3 checkout and apply the
patch. Choose an unused `ORB_SOURCE` directory for the rebuild.

```bash
cd ~/semantic-visual-slam-indoor-robot
PROJECT_REPO="$PWD"
ORB_SOURCE="$HOME/slam_data/ORB_SLAM3_person_mask_rebuild"

git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git "$ORB_SOURCE"
git -C "$ORB_SOURCE" checkout --detach 4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4
git -C "$ORB_SOURCE" apply --check "$PROJECT_REPO/live_demo/patches/orbslam3-person-mask.patch"
git -C "$ORB_SOURCE" apply "$PROJECT_REPO/live_demo/patches/orbslam3-person-mask.patch"
mkdir -p "$ORB_SOURCE/person_mask_tests"
cp "$PROJECT_REPO/live_demo/live_masked_mono.cc" \
   "$PROJECT_REPO/live_demo/test_extractor_mask.cc" \
   "$ORB_SOURCE/person_mask_tests/"
```

Build the dependencies and the two targets.

```bash
for component in DBoW2 g2o Sophus; do
  cmake -S "$ORB_SOURCE/Thirdparty/$component" \
    -B "$ORB_SOURCE/Thirdparty/$component/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$ORB_SOURCE/Thirdparty/$component/build" --parallel 2
done
tar -xzf "$ORB_SOURCE/Vocabulary/ORBvoc.txt.tar.gz" -C "$ORB_SOURCE/Vocabulary"
cmake -S "$ORB_SOURCE" -B "$ORB_SOURCE/build_person_mask" -DCMAKE_BUILD_TYPE=Release
cmake --build "$ORB_SOURCE/build_person_mask" \
  --target live_masked_mono test_extractor_mask --parallel 2
"$ORB_SOURCE/build_person_mask/bin/test_extractor_mask"
```

The deterministic extractor test produces 1,203 keypoints without exclusion,
including 585 in the excluded half. Applying the mask leaves 618 keypoints
with zero inside that half. Descriptor rows match the retained keypoints.

For this repository update, the patch was checked and applied to a fresh copy
of the pinned upstream files. The resulting extractor and repository test were
compiled together and passed. The receiver was compiled and linked against
the existing local patched ORB-SLAM3 library. The viewer changes passed C++
syntax compilation. A complete new dependency and ORB-SLAM3 library rebuild
was not repeated during that check.

## Run with the Android camera

Use a Python environment with OpenCV, NumPy, Ultralytics and a CUDA-enabled
PyTorch installation. The current live bridge selects GPU device 0. Put the
YOLO26s-seg weights at `~/slam_data/model_comparison/yolo26s-seg.pt`, or select
their location using `YOLO_SEG_MODEL`.

Start the Android IP Webcam server and use its current `/video` URL. Export
the newly built source root and run the launcher from this research repository.

```bash
cd ~/semantic-visual-slam-indoor-robot
source .venv/bin/activate
export ORB_SLAM3_MASK_ROOT="$HOME/slam_data/ORB_SLAM3_person_mask_rebuild"
export IP_WEBCAM_URL="http://PHONE_IP:8080/video"
export PANGOLIN_WINDOW_URI='x11:[double_buffered=false]//'
python live_demo/live_yolo_to_orbslam.py
```

Replace `PHONE_IP` with the address displayed by the Android app. The Pangolin
X11 setting was used on the test machine to avoid a WSLg EGL initialization
failure. Move the phone slowly to let monocular tracking initialize.

The launcher uses the accompanying `phone_mono_preliminary.yaml`. Its
intrinsics are provisional. Camera calibration is required before assessing
live geometric accuracy. Select a calibrated settings file with
`ORB_SLAM3_MASK_CONFIG`. An existing receiver in a different location can be
selected with `ORB_SLAM3_MASK_EXE`.

Press **Q** or **Escape** in the YOLO preview, or close that window, to finish
the session. The bridge closes its pipe and allows C++ to shut down and save
keyframes. A new session directory is created under the selected ORB-SLAM3
root's `person_mask_tests` directory.

```text
session_YYYYMMDD_HHMMSS_microseconds/
  live_yolo_detection.mp4
  live_slam_input_preview.mp4
  live_orbslam_tracking.mp4
  live_orbslam_3d_map.mp4
  latest_allowed_mask.png
  live_keyframes_tum.txt
```

Set `SLAM_OUTPUT_DIR` to choose a session directory explicitly. The launcher
checks for existing recordings before starting that session. Python and the
patched C++ receiver/viewer share this directory through the environment.

## Saved evidence and interpretation

The November 28 local experiment saved four live recordings and a TUM-format
file containing 50 keyframe poses. The recordings use nominal 10 FPS.
Python writes its two videos per processed frame. C++ captures its viewer at
most every 100 ms, so the files can have different durations and do not
provide synchronized frame-level measurements.

The saved session demonstrates the working frame/mask connection, feature
exclusion and live monocular map output. A calibrated live ground-truth
trajectory and a matched masked-versus-unmasked trajectory evaluation are
still required to quantify localization improvement. The monocular map has
an arbitrary scale. The project used a handheld Android camera for this
demonstration.

The C++ patch retains the upstream GPL-3.0-or-later license and attribution.
See [live integration licensing](../live_demo/NOTICE.md),
[experimental results](experiment_log.md) and
[development milestones](milestones.md).
