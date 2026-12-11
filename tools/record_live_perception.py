from __future__ import annotations

import argparse
import csv
import os
import time
from datetime import datetime
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO


INDOOR_CLASS_IDS = [0, 24, 39, 56, 62, 63, 64, 66, 73]


def main() -> None:
    parser = argparse.ArgumentParser(description="Record YOLO26s instance segmentation from a camera or video.")
    parser.add_argument("--source", default=os.environ.get("SLAM_CAMERA_URL"), help="Camera URL, device index, or input video. Defaults to SLAM_CAMERA_URL.")
    parser.add_argument("--model", default="yolo26s-seg.pt", help="Segmentation checkpoint name or local path.")
    parser.add_argument("--output", type=Path, default=Path("results/live_camera"))
    parser.add_argument("--unrestricted", action="store_true", help="Keep all model classes instead of the nine indoor classes.")
    parser.add_argument("--no-display", action="store_true", help="Record without opening an OpenCV window.")
    parser.add_argument("--save-raw", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--confidence", type=float, default=0.35)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--snapshot-interval", type=float, default=1.0)
    parser.add_argument("--video-fps", type=float, default=10.0, help="Output playback frame rate. Live frames are repeated to preserve elapsed recording time.")
    args = parser.parse_args()
    if not args.source:
        parser.error("Provide --source or set SLAM_CAMERA_URL.")
    if not 0 <= args.confidence <= 1 or args.imgsz <= 0:
        parser.error("Confidence must be between 0 and 1 and image size must be positive.")
    if args.snapshot_interval < 0 or args.video_fps <= 0:
        parser.error("Snapshot interval must be nonnegative and video FPS must be positive.")

    video_dir = args.output / "videos"
    image_dir = args.output / "images"
    crop_dir = args.output / "object_crops"
    for folder in (video_dir, image_dir, crop_dir):
        folder.mkdir(parents=True, exist_ok=True)

    session = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    video_path = video_dir / f"yolo_live_{session}.mp4"
    raw_video_path = video_dir / f"raw_live_{session}.mp4"
    csv_path = args.output / f"detections_{session}.csv"
    device = 0 if torch.cuda.is_available() else "cpu"
    model = YOLO(args.model)
    source = int(args.source) if args.source.isdecimal() else args.source
    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError("Could not open the camera or input video.")

    writer = raw_writer = None
    saved_video_frames = snapshots = object_crops = 0
    seen_classes: set[str] = set()
    last_snapshot = -float("inf")
    start = time.monotonic()
    last_frame_time = start
    print("Recording to", video_path)
    print("Press Q in the preview or Ctrl+C to finish.")

    try:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            log = csv.writer(handle)
            log.writerow(["time", "image", "objects", "classes"])
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                frame = cv2.resize(frame, (960, 540))
                result = model.predict(
                    frame,
                    imgsz=args.imgsz,
                    conf=args.confidence,
                    device=device,
                    classes=None if args.unrestricted else INDOOR_CLASS_IDS,
                    verbose=False,
                )[0]
                annotated = result.plot()
                boxes = result.boxes
                classes = []
                if boxes is not None:
                    classes = [
                        result.names[int(value)] for value in boxes.cls.cpu().tolist()
                    ]
                now = time.monotonic()
                fps = 1.0 / max(now - last_frame_time, 1e-6)
                last_frame_time = now

                new_class = any(name not in seen_classes for name in classes)
                if classes and (
                    now - last_snapshot >= args.snapshot_interval or new_class
                ):
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    image_name = f"detection_{stamp}.jpg"
                    if not cv2.imwrite(str(image_dir / image_name), annotated):
                        raise RuntimeError("Could not save the detection image.")
                    for index, coords in enumerate(boxes.xyxy.cpu().numpy()):
                        x1, y1, x2, y2 = map(int, coords)
                        height, width = frame.shape[:2]
                        x1, x2 = max(0, x1), min(width, x2)
                        y1, y2 = max(0, y1), min(height, y2)
                        crop = frame[y1:y2, x1:x2]
                        if crop.size:
                            name = classes[index].replace(" ", "_")
                            if not cv2.imwrite(str(crop_dir / f"{stamp}_{index}_{name}.jpg"), crop):
                                raise RuntimeError("Could not save an object crop.")
                            object_crops += 1
                    log.writerow([
                        datetime.now().isoformat(), image_name,
                        len(classes), ", ".join(classes),
                    ])
                    handle.flush()
                    snapshots += 1
                    last_snapshot = now
                    seen_classes.update(classes)

                cv2.putText(
                    annotated, f"FPS: {fps:.1f} | Objects: {len(classes)} | REC",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2,
                )
                if writer is None:
                    height, width = annotated.shape[:2]
                    writer = cv2.VideoWriter(
                        str(video_path), cv2.VideoWriter_fourcc(*"mp4v"),
                        args.video_fps, (width, height),
                    )
                    if not writer.isOpened():
                        raise RuntimeError("Could not create the annotated MP4 recording.")
                    if args.save_raw:
                        raw_writer = cv2.VideoWriter(
                            str(raw_video_path), cv2.VideoWriter_fourcc(*"mp4v"),
                            args.video_fps, (width, height),
                        )
                        if not raw_writer.isOpened():
                            raise RuntimeError("Could not create the raw MP4 recording.")
                target = int((now - start) * args.video_fps) + 1
                while saved_video_frames < target:
                    writer.write(annotated)
                    if raw_writer is not None:
                        raw_writer.write(frame)
                    saved_video_frames += 1
                if not args.no_display:
                    cv2.imshow("Live YOLO - Auto Recording", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    except KeyboardInterrupt:
        print("Recording interrupted.")
    finally:
        capture.release()
        if writer is not None:
            writer.release()
        if raw_writer is not None:
            raw_writer.release()
        if not args.no_display:
            cv2.destroyAllWindows()
        print("Saved snapshots:", snapshots)
        print("Saved object crops:", object_crops)
        print("Detection log:", csv_path)


if __name__ == "__main__":
    main()
