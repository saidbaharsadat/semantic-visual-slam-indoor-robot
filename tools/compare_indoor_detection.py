from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from record_live_perception import INDOOR_CLASS_IDS


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare unrestricted and indoor-filtered segmentation on identical video frames.")
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--model", default="yolo26s-seg.pt")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--interval", type=int, default=10, help="Seconds between sampled frames.")
    args = parser.parse_args()
    if not args.video.is_file():
        parser.error("Input video does not exist.")
    if args.interval <= 0:
        parser.error("Sampling interval must be positive.")

    capture = cv2.VideoCapture(str(args.video))
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if not capture.isOpened() or fps <= 0 or total <= 0:
            raise RuntimeError("Could not read the input video's frame rate and length.")
        args.output.mkdir(parents=True, exist_ok=True)
        model = YOLO(args.model)
        device = 0 if torch.cuda.is_available() else "cpu"
        duration = total / fps
        print(f"Input video duration: {duration:.1f}s")
        with (args.output / "comparison.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["time_s", "all_count", "filtered_count", "all_classes", "filtered_classes"])
            for second in range(0, int(duration), args.interval):
                capture.set(cv2.CAP_PROP_POS_FRAMES, int(second * fps))
                ok, frame = capture.read()
                if not ok:
                    raise RuntimeError(f"Could not decode the frame at {second}s.")
                results = []
                for classes in (None, INDOOR_CLASS_IDS):
                    result = model.predict(
                        frame,
                        imgsz=640,
                        conf=0.35,
                        device=device,
                        classes=classes,
                        verbose=False,
                    )[0]
                    results.append(result)
                all_result, filtered_result = results
                all_labels = [
                    all_result.names[int(value)]
                    for value in all_result.boxes.cls.cpu().tolist()
                ]
                filtered_labels = [
                    filtered_result.names[int(value)]
                    for value in filtered_result.boxes.cls.cpu().tolist()
                ]
                comparison = np.hstack([all_result.plot(), filtered_result.plot()])
                image_path = args.output / f"comparison_{second:03d}s.jpg"
                if not cv2.imwrite(str(image_path), comparison):
                    raise RuntimeError(f"Could not save {image_path.name}.")
                writer.writerow([
                    second, len(all_labels), len(filtered_labels),
                    ", ".join(all_labels), ", ".join(filtered_labels),
                ])
                handle.flush()
                print(f"{second}s: unrestricted={len(all_labels)}, filtered={len(filtered_labels)}")
    finally:
        capture.release()


if __name__ == "__main__":
    main()
