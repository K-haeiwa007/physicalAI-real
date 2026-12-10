#!/usr/bin/env python3
"""Scan local OpenCV camera indices and save PNG previews + CSV diagnostics.

Adapted as a standalone tool from scripts/scan_cameras.py in the research repo.
No LeRobot research modules are required. Does not command a robot arm.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path


def scan_cameras(*, max_index: int, output_dir: Path, width: int, height: int,
                 warmup_frames: int) -> list[dict]:
    import cv2  # Imported only during a real scan.
    output_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for index in range(max_index + 1):
        row = {"index": index, "opened": False, "frame_ok": False, "width": "",
               "height": "", "preview": "", "error": ""}
        cap = cv2.VideoCapture(index)
        try:
            row["opened"] = bool(cap.isOpened())
            if not row["opened"]:
                row["error"] = "Cannot open camera"
            else:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                frame = None
                for _ in range(warmup_frames + 1):
                    ok, frame = cap.read()
                    if not ok:
                        frame = None
                        time.sleep(0.05)
                if frame is None:
                    row["error"] = "No frame received"
                else:
                    path = output_dir / f"camera_{index}_preview.png"
                    if not cv2.imwrite(str(path), frame):
                        raise RuntimeError("cv2.imwrite returned False")
                    row.update(frame_ok=True, width=int(frame.shape[1]),
                               height=int(frame.shape[0]), preview=str(path))
        except Exception as exc:
            row["error"] = str(exc)
        finally:
            cap.release()
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False))
    with (output_dir / "camera_scan.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-index", type=int, default=4)
    parser.add_argument("--out-dir", type=Path, default=Path("results/camera_scan"))
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--warmup-frames", type=int, default=5)
    parser.add_argument("--execute", action="store_true", help="Allow actual USB camera access")
    args = parser.parse_args(argv)
    if not (0 <= args.max_index <= 20) or min(args.width, args.height) < 1 or not 0 <= args.warmup_frames <= 60:
        raise ValueError("Invalid camera scan settings")
    if not args.execute:
        print(f"Preview only: scan indices 0..{args.max_index}; output={args.out_dir}")
        return 0
    scan_cameras(max_index=args.max_index, output_dir=args.out_dir, width=args.width,
                 height=args.height, warmup_frames=args.warmup_frames)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
