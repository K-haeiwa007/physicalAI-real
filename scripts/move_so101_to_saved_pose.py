#!/usr/bin/env python3
"""Slowly move Follower toward a saved SO-101 absolute pose, with preflight limit.

Based on the interpolation workflow in the original research repository, with
additional explicit opt-in and a strict per-joint start-to-target delta gate.
This is NOT full-trajectory playback; use `lerobot-replay` for an episode.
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


def validate_target(current: dict[str, float], target: dict[str, float], max_delta: float) -> None:
    if max_delta <= 0:
        raise ValueError("--max-delta must be positive")
    if current.keys() != target.keys():
        raise ValueError("Current and target motor keys must be identical")
    exceeding = {k: round(abs(target[k] - current[k]), 3) for k in current
                 if abs(target[k] - current[k]) > max_delta}
    if exceeding:
        raise ValueError(f"Unsafe position jump. Delta exceeds {max_delta} units: {exceeding}. "
                         "Move to a nearer start pose and retry; do not blindly raise limits.")


def interpolated_actions(current: dict[str, float], target: dict[str, float], steps: int):
    if steps < 1:
        raise ValueError("Require at least one interpolation step")
    for i in range(1, steps + 1):
        alpha = i / steps
        yield {key: current[key] + (target[key] - current[key]) * alpha for key in current}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pose-path", type=Path, required=True)
    parser.add_argument("--name", help="Preset name; required for a catalog")
    parser.add_argument("--follower-port", required=True)
    parser.add_argument("--follower-id", default="so101_follower")
    parser.add_argument("--duration", type=float, default=4.0)
    parser.add_argument("--hz", type=float, default=10.0)
    parser.add_argument("--max-delta", type=float, default=12.0,
                        help="Max initial joint displacement (degrees; gripper 0-100 units)")
    parser.add_argument("--skip-motor-check", action="store_true")
    parser.add_argument("--arm-only", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--i-understand-this-will-move-robot", action="store_true")
    args = parser.parse_args(argv)
    if not all(map(math.isfinite, (args.duration, args.hz, args.max_delta))) or args.duration <= 0 or not 0 < args.hz <= 30 or not 0 < args.max_delta <= 180:
        raise ValueError("Require positive duration, hz in (0,30] and max-delta in (0,180].")
    target, entry = load_pose(args.pose_path, args.name, arm_only=args.arm_only)
    recorded_id = entry.get("recorded_robot_id")
    if recorded_id and recorded_id != args.follower_id:
        raise ValueError(f"Pose was recorded for robot id '{recorded_id}', not '{args.follower_id}'.")
    print(json.dumps({"file": str(args.pose_path), "name": args.name, "target": target,
                      "duration": args.duration, "hz": args.hz, "max_delta": args.max_delta},
                     ensure_ascii=False, indent=2))
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0
    follower = None
    try:
        follower = new_follower(args.follower_port, args.follower_id, skip_motor_check=args.skip_motor_check, arm_only=args.arm_only)
        connect_without_calibration(follower)
        current = required_positions(follower.get_observation(), arm_only=args.arm_only)
        print("Current:", json.dumps(current, ensure_ascii=False))
        validate_target(current, target, args.max_delta)
        steps = max(1, round(args.duration * args.hz),
                    math.ceil(max(abs(target[k] - current[k]) for k in target) / 2.5))
        print(f"Preflight OK. Sending {steps} interpolated waypoints; motor torque may be enabled.")
        for positions in interpolated_actions(current, target, steps):
            follower.send_action(to_action(positions))
            time.sleep(1 / args.hz)
        observed = required_positions(follower.get_observation(), arm_only=args.arm_only)
        errors = {k: round(observed[k] - target[k], 3) for k in target}
        print(json.dumps({"observed": observed, "errors": errors}, ensure_ascii=False, indent=2))
        if any(abs(e) > 3.0 for e in errors.values()):
            print("WARNING: Target pose not fully reached (some error > 3.0 units).")
    finally:
        safe_disconnect(follower)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
