# Live indoor perception

The Android IP-camera experiments use YOLO26s instance segmentation with OpenCV video capture. The current live configuration selects nine indoor classes and records an annotated MP4, a matching raw MP4, detection snapshots, object crops, and a CSV log. YOLO26s remains the selected live model.

The code in `tools/record_live_perception.py` combines the locally developed Nano, Small, indoor-filtered, and dual-recording scripts. Its default mode corresponds to the final Small-model dual recorder. Camera addresses and local filesystem paths are supplied when running the tool.

## Recording

Activate the project environment and run from the repository root. Supply your camera address as `SLAM_CAMERA_URL` or `--source`.

```bash
source .venv/bin/activate
python tools/record_live_perception.py \
  --source "$SLAM_CAMERA_URL" \
  --model "$HOME/slam_data/model_comparison/yolo26s-seg.pt" \
  --output results/live_camera
```

The default allowlist contains person, backpack, bottle, chair, TV, laptop, mouse, keyboard, and book, with COCO IDs `0, 24, 39, 56, 62, 63, 64, 66, 73`. Inference uses a confidence threshold of 0.35, image size 640, and CUDA when available. Camera frames are resized to 960 by 540 pixels. Screenshots and crops are saved approximately once a second while objects are detected, with additional captures when a new class appears.

Use `--unrestricted` for the original all-class Small experiment. A local Nano checkpoint can be supplied with `--model`. Use `--no-save-raw` to reproduce the earlier annotated-only recording mode and `--no-display` for a headless session. Press Q inside the preview or Ctrl+C to finish and close the video files. The recorder also accepts a local video file or numeric camera device index as its source.

Output MP4s use a fixed 10 FPS playback rate. Repeated frames preserve elapsed processing time, so the encoded frame rate does not measure inference speed. Replaying a file through the recorder uses the same processing-time recording convention. The raw and annotated files contain matching resized frames.

## Saved November 11 sessions

The committed CSV files under `docs/results` reproduce the local detection logs. The source videos and images remain available in the corresponding local `slam_data` subdirectories.

| Session | Model and mode | Detection snapshots | Detection observations | Annotated duration |
| --- | --- | ---: | ---: | ---: |
| 09:20:21 | Nano, all classes | 179 | 489 | 203.2 s |
| 10:12:34 | Small, all classes | 145 | 413 | 179.5 s |
| 10:21:38 | Small, all classes | 133 | 326 | 187.5 s |
| 10:52:48 | Small, indoor classes | 56 | 264 | 66.7 s |
| 19:54:18 | Small, indoor classes | 46 | 242 | 45.3 s |
| 20:04:40 | Small, indoor classes and raw recording | 77 | 323 | 77.2 s |

These six sessions contain 636 snapshots and 2,057 detection observations. Each observation is a frame-level prediction and objects can recur across frames. Views and durations differ between sessions, which limits direct comparisons of their detection counts.

### Shared-frame class-filter comparison

`tools/compare_indoor_detection.py` compares unrestricted and indoor-filtered inference on the same raw input frames. Both sides use the same Small checkpoint, confidence 0.35, and image size 640. The saved comparison sampled eight frames at 0, 10, 20, 30, 40, 50, 60, and 70 seconds of `live_camera_results_dual/videos/raw_live_20261111_200440.mp4`.

The unrestricted and filtered runs each produced 31 observations with identical class lists on every sampled frame. All predicted classes in that sample were already allowed. This sample therefore provides no measured detection benefit from the class filter. The full saved counts are in [the comparison CSV](results/indoor_detection_comparison.csv).

To reproduce with your local inputs, use the following command.

```bash
python tools/compare_indoor_detection.py \
  --video "$HOME/slam_data/live_camera_results_dual/videos/raw_live_20261111_200440.mp4" \
  --model "$HOME/slam_data/model_comparison/yolo26s-seg.pt" \
  --output results/indoor_detection_comparison
```

### Evaluation frames and person-mask feature exclusion

Twenty raw evaluation frames and their frame indices were prepared from the dual recording. `manual_labels_partial.csv` contains one TV bounding box on a single frame. Annotation is incomplete and precision, recall, and mAP have not been established for these recordings.

`tools/validate_person_masks.py` applies YOLO26s person masks to the evaluation frames, dilates each combined mask with a 9 by 9 kernel, and compares OpenCV ORB detection with and without the resulting exclusion mask. This experiment uses 1,200 requested ORB features, confidence 0.20, image size 640, and full-resolution instance masks.

The saved results contain three frames with person predictions. Across all 20 frames, 2,209 original keypoints lay inside the dilated predicted masks. Masked ORB detection produced zero keypoints inside those regions. Two person-containing frames retained zero ORB features. These results characterize feature exclusion with predicted masks. Trajectory accuracy and tracking reliability require separate SLAM evaluation.

```bash
python tools/validate_person_masks.py \
  --frames "$HOME/slam_data/indoor_accuracy_evaluation/frames" \
  --model "$HOME/slam_data/model_comparison/yolo26s-seg.pt" \
  --output results/person_mask_validation
```

The CSV evidence includes [the frame manifest](results/evaluation_frame_manifest.csv), [partial manual labels](results/manual_labels_partial.csv), [the ORB baseline](results/opencv_orb_baseline.csv), and [person-mask results](results/opencv_person_mask_results.csv). The separate ORB-SLAM3 person-mask development work is documented in [the monocular demo guide](live_monocular_demo.md).

## Provenance

The tools were adapted from the local scripts `live_camera_results/live_yolo_record*.py`, `compare_indoor_detection.py`, and `indoor_accuracy_evaluation/validate_person_masks.py`. [The summary JSON](results/live_perception_summary.json) records source-script and checkpoint SHA-256 hashes, detection counts, experiment settings, and current audit-time package versions. The original run environments were not recorded. The dependency versions observed during the repository update therefore describe the audit environment.
