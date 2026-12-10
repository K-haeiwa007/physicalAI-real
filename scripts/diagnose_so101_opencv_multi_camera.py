#!/usr/bin/env python3
"""Check whether 2-3 USB cameras can capture frames at the same time.

Standalone, smaller variant of the research repo's multi-camera diagnosis.
Use camera indices discovered by `scan_cameras.py`, not assumed indices.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import time
from datetime import datetime, timezone
from pathlib import Path


def parse_indexes(value: str) -> list[int]:
    try:
        indexes = [int(s.strip()) for s in value.split(",")]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("--indexes must be e.g. 0,1,2") from exc
    if not 1 <= len(indexes) <= 3 or len(set(indexes)) != len(indexes) or any(i < 0 or i > 20 for i in indexes):
        raise argparse.ArgumentTypeError("Use 1 to 3 distinct nonnegative indices (0..20).")
    return indexes


def check_camera(index: int, width: int, height: int, fps: int, duration: float,
                 start_signal) -> dict:
    import cv2
    result = {"index": index, "opened": False, "requested": {"width": width,
              "height": height, "fps": fps}, "frames_ok": 0, "frames_failed": 0,
              "actual": {}, "error": ""}
    cam = cv2.VideoCapture(index)
    try:
        result["opened"] = bool(cam.isOpened())
        if not result["opened"]:
            result["error"] = "Cannot open device"
            return result
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cam.set(cv2.CAP_PROP_FPS, fps)
        result["actual"] = {"width": cam.get(cv2.CAP_PROP_FRAME_WIDTH),
                            "height": cam.get(cv2.CAP_PROP_FRAME_HEIGHT),
                            "fps": cam.get(cv2.CAP_PROP_FPS)}
        start_signal.wait(timeout=10)
        deadline = time.monotonic() + duration
        while time.monotonic() < deadline:
            ok, frame = cam.read()
            if ok and frame is not None:
                result["frames_ok"] += 1
            else:
                result["frames_failed"] += 1
                time.sleep(0.02)
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        cam.release()
    return result


def main(argv: list[str] | None = None) -> int:
    import threading
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--indexes", type=parse_indexes, default=[0, 1, 2])
    parser.add_argument("--width", type=int, default=320)
    parser.add_argument("--height", type=int, default=240)
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--out-dir", type=Path, default=Path("results/camera_diagnostics"))
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    if min(args.width, args.height, args.fps) <= 0 or not (0 < args.duration <= 120):
        raise ValueError("Invalid width, height, fps, or duration")
    print(f"Cameras={args.indexes}; {args.width}x{args.height}@{args.fps} fps for {args.duration}s")
    if not args.execute:
        print("Preview only; no camera is opened. Add --execute after checking camera indices.")
        return 0
    event = threading.Event()
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(args.indexes)) as pool:
        futures = [pool.submit(check_camera, i, args.width, args.height, args.fps,
                               args.duration, event) for i in args.indexes]
        event.set()
        data = [f.result() for f in futures]
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "settings": {"indexes": args.indexes, "width": args.width, "height": args.height,
                           "fps": args.fps, "duration": args.duration}, "cameras": data}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.out_dir / "multi_camera_diagnosis.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Saved: {report_path}")
    return 0 if all(d["opened"] and d["frames_ok"] > 0 for d in data) else 1


if __name__ == "__main__":
    raise SystemExit(main())
