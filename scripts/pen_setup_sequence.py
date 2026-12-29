#!/usr/bin/env python3
"""Move to a saved pen-loading pose, open the gripper, and wait for a camera cue.

The detector compares a fixed camera ROI with an empty-scene background image
captured at the same arm pose. Detection only reports presence; it does not
start a standing motion.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from _so101_common import (
    connect_without_calibration, load_pose, new_follower, required_positions,
    require_live_opt_in, safe_disconnect, to_action,
)


def _camera(cv2, index: int, width: int, height: int):
    camera = cv2.VideoCapture(index)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(f"Could not open camera index {index}")
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    ok, frame = camera.read()
    if not ok or frame is None:
        camera.release()
        raise RuntimeError(f"Camera {index} opened but returned no frame")
    return camera, frame


def _roi(frame, roi_text: str):
    try:
        x, y, width, height = (int(value) for value in roi_text.split(","))
    except (ValueError, TypeError) as exc:
        raise ValueError("--roi must be x,y,width,height") from exc
    frame_height, frame_width = frame.shape[:2]
    if x < 0 or y < 0 or width < 1 or height < 1 or x + width > frame_width or y + height > frame_height:
        raise ValueError(f"ROI {roi_text} is outside camera frame {frame_width}x{frame_height}")
    return frame[y:y + height, x:x + width].copy()


def capture_background(args) -> int:
    if not args.execute:
        print("Preview only: no camera will be opened or image written. Add --execute to capture.")
        return 0
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required in the LeRobot uv environment (import cv2 failed)") from exc
    camera, frame = _camera(cv2, args.camera_index, args.width, args.height)
    try:
        image = _roi(frame, args.roi)
        args.background.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(args.background), image):
            raise RuntimeError(f"Could not write background image: {args.background}")
        print(f"Saved empty-scene ROI {image.shape[1]}x{image.shape[0]} to {args.background}")
        print("Keep the arm at the loading pose with the open gripper empty when capturing this image.")
    finally:
        camera.release()
    return 0


def _interpolate(current: dict[str, float], goal: dict[str, float], max_step: float = 2.0):
    steps = max(1, math.ceil(max(abs(goal[k] - current[k]) for k in goal) / max_step))
    for index in range(1, steps + 1):
        alpha = index / steps
        yield {key: current[key] + (goal[key] - current[key]) * alpha for key in current}


def _wait_for_pen(args) -> int:
    from pen_placement_plan import load_plan, run_plan
    plan = load_plan(args.placement_plan, args.pose_path, args.follower_id) if args.placement_plan else None
    cv2 = np = background = None
    if not args.manual_confirmation:
        if not args.background.is_file():
            raise FileNotFoundError(
                f"Empty-scene background missing: {args.background}. Run pen-capture-background first."
            )
        try:
            import cv2
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("OpenCV and NumPy are required in the LeRobot uv environment") from exc
        background = cv2.imread(str(args.background), cv2.IMREAD_GRAYSCALE)
        if background is None:
            raise ValueError(f"Could not read background image: {args.background}")
    plan = load_plan(args.placement_plan, args.pose_path, args.follower_id) if args.placement_plan else None
    pose, entry = load_pose(args.pose_path, args.name, arm_only=True)
    recorded_id = entry.get("recorded_robot_id")
    if recorded_id and recorded_id != args.follower_id:
        raise ValueError(f"Pose was recorded for robot id '{recorded_id}', not '{args.follower_id}'.")
    print(json.dumps({
        "wait_pose_file": str(args.pose_path), "wait_pose_name": args.name,
        "arm_target": pose, "gripper_open_position": args.open_position,
        "camera_index": args.camera_index, "background": str(args.background),
        "roi": args.roi, "minimum_changed_fraction": args.change_fraction,
        "stable_frames": args.stable_frames,
        "detection_mode": "manual confirmation" if args.manual_confirmation else "camera background difference",\n        "after_detection": "operator-confirmed placement" if plan else "report only; no further robot motion",
    }, ensure_ascii=False, indent=2))
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0

    if not args.manual_confirmation:
        camera, frame = _camera(cv2, args.camera_index, args.width, args.height)
        try:
            roi_shape = _roi(frame, args.roi).shape[:2]
        finally:
            camera.release()
        if roi_shape != background.shape[:2]:
            raise ValueError(
                f"Background size {background.shape[1]}x{background.shape[0]} does not match "
                f"current ROI {roi_shape[1]}x{roi_shape[0]}; recapture the background."
            )
    

    follower = None
    camera = None
    try:
        follower = new_follower(args.follower_port, args.follower_id, skip_motor_check=args.skip_motor_check)
        connect_without_calibration(follower)
        current = required_positions(follower.get_observation())
        goal = dict(current)
        for joint, value in pose.items():
            goal[joint] = value
        arm_delta = {joint: abs(goal[joint] - current[joint]) for joint in pose}
        excessive = {joint: round(delta, 3) for joint, delta in arm_delta.items() if delta > args.max_arm_delta}
        if excessive:
            raise ValueError(
                f"Wait pose exceeds max arm delta {args.max_arm_delta}: {excessive}. "
                "Move the robot nearer manually and retry; do not raise the limit blindly."
            )
        print("Arm preflight OK. Moving slowly to the saved wait pose.")
        steps = max(1, math.ceil(max(arm_delta.values(), default=0.0) / 2.0),
                    round(args.duration * args.hz))
        for index in range(1, steps + 1):
            alpha = index / steps
            positions = dict(current)
            for joint in pose:
                positions[joint] = current[joint] + (pose[joint] - current[joint]) * alpha
            follower.send_action(to_action(positions))
            time.sleep(1 / args.hz)

        observed = required_positions(follower.get_observation())
        observed["gripper"] = float(args.open_position)
        if not 0 <= args.open_position <= 100:
            raise ValueError("--open-position must be in the SO-101 0..100 gripper range")
        print(f"Opening gripper to configured position {args.open_position:g} (verify the direction on your arm).")
        start = required_positions(follower.get_observation())
        for positions in _interpolate(start, observed):
            follower.send_action(to_action(positions))
            time.sleep(0.05)

        camera, frame = _camera(cv2, args.camera_index, args.width, args.height)
        roi = _roi(frame, args.roi)
        if roi.shape[:2] != background.shape[:2]:
            raise ValueError(
                f"Background size {background.shape[1]}x{background.shape[0]} does not match "
                f"current ROI {roi.shape[1]}x{roi.shape[0]}; recapture the background."
            )
        if args.manual_confirmation:
            print("Place the pen in the open gripper, remove your hands, then type PEN_READY and press Enter.")
            if input("> ").strip() != "PEN_READY":
                print("Manual confirmation cancelled; no placement stage was started.")
                return 1
            if plan is not None:
                run_plan(follower, plan, args.open_position, args.max_arm_delta, args.duration, args.hz)
                return 0
            print("Pen placement manually confirmed. No standing motion was sent; Ctrl+C stops this wait.")
            while True:
                time.sleep(1)

        print("Waiting for a stationary pen in the loading area. Ctrl+C stops this wait.")
        consecutive = 0
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                raise RuntimeError("Camera stopped returning frames")
            gray = cv2.cvtColor(_roi(frame, args.roi), cv2.COLOR_BGR2GRAY)
            difference = cv2.absdiff(background, gray)
            _, mask = cv2.threshold(difference, args.pixel_threshold, 255, cv2.THRESH_BINARY)
            changed_fraction = float(np.count_nonzero(mask)) / mask.size
            consecutive = consecutive + 1 if changed_fraction >= args.change_fraction else 0
            if consecutive == 1 or consecutive % 10 == 0:
                print(f"ROI changed pixels: {changed_fraction:.1%} ({consecutive}/{args.stable_frames} stable frames)")
            if consecutive >= args.stable_frames:
                if plan is not None:
                    run_plan(follower, plan, args.open_position, args.max_arm_delta, args.duration, args.hz)
                    return 0
                print("PEN PRESENCE DETECTED. No standing motion was sent; the robot remains at the wait pose.")
                print("Inspect the pen and loading position before stopping this command.")
                while True:
                    time.sleep(1)
            time.sleep(1 / args.camera_fps)
    finally:
        if camera is not None:
            camera.release()
        safe_disconnect(follower)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    capture = sub.add_parser("capture-background", help="Save the empty loading-area camera ROI")
    wait = sub.add_parser("wait-for-pen", help="Move to wait pose, open gripper, and wait for pen presence")
    for command in (capture, wait):
        command.add_argument("--camera-index", type=int, required=True)
        command.add_argument("--width", type=int, default=640)
        command.add_argument("--height", type=int, default=480)
        command.add_argument("--roi", required=True, help="Camera rectangle x,y,width,height")
        command.add_argument("--background", type=Path, required=True)
    capture.add_argument("--execute", action="store_true")
    capture.set_defaults(handler=capture_background)
    wait.add_argument("--placement-plan", type=Path, help="Optional JSON placement plan")\n    wait.add_argument("--manual-confirmation", action="store_true",\n                      help="Wait for operator to confirm the pen is inserted; no camera access")
    wait.add_argument("--pose-path", type=Path, required=True)
    wait.add_argument("--name", required=True)
    wait.add_argument("--follower-port", required=True)
    wait.add_argument("--follower-id", default="so101_follower")
    wait.add_argument("--open-position", type=float, required=True,
                      help="Verified open gripper target in SO-101 units (0..100)")
    wait.add_argument("--duration", type=float, default=4.0)
    wait.add_argument("--hz", type=float, default=10.0)
    wait.add_argument("--max-arm-delta", type=float, default=12.0)
    wait.add_argument("--pixel-threshold", type=int, default=25)
    wait.add_argument("--change-fraction", type=float, default=0.04)
    wait.add_argument("--stable-frames", type=int, default=10)
    wait.add_argument("--camera-fps", type=float, default=10.0)
    wait.add_argument("--skip-motor-check", action="store_true")
    wait.add_argument("--execute", action="store_true")
    wait.add_argument("--i-understand-this-will-move-robot", action="store_true")
    wait.set_defaults(handler=_wait_for_pen)
    args = parser.parse_args(argv)
    for name in ("width", "height"):
        if getattr(args, name) < 1:
            parser.error(f"--{name} must be positive")
    if args.camera_index < 0:
        parser.error("--camera-index must be >= 0")
    if args.command == "wait-for-pen":
        if not (0 <= args.open_position <= 100):
            parser.error("--open-position must be in 0..100")
        if args.duration <= 0 or not 0 < args.hz <= 30 or args.max_arm_delta <= 0:
            parser.error("duration and max-arm-delta must be positive; hz must be in (0,30]")
        if args.pixel_threshold < 1 or not 0 < args.change_fraction <= 1 or args.stable_frames < 1 or args.camera_fps <= 0:
            parser.error("Invalid detector threshold, stable frame count, or camera fps")
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
