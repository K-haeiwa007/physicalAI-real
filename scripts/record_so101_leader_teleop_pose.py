#!/usr/bin/env python3
"""Leader -> Follower teleop for N seconds, then save ONLY the final follower pose.

Independent reimplementation of the SO-101 research workflow. Unlike
`lerobot-record`, this DOES NOT store a complete time-series episode.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from _so101_common import (
    bounded_positions, connect_without_calibration, joints_for_mode, new_follower, new_leader, now_iso,
    normalize_positions, required_positions, require_live_opt_in, safe_disconnect,
    save_preset, to_action, validate_name,
)


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primitive-name", required=True)
    parser.add_argument("--leader-port", required=True)
    parser.add_argument("--follower-port", required=True)
    parser.add_argument("--leader-id", default="so101_leader")
    parser.add_argument("--follower-id", default="so101_follower")
    parser.add_argument("--record-seconds", type=float, default=3.0)
    parser.add_argument("--sample-hz", type=float, default=10.0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--skip-motor-check", action="store_true")
    parser.add_argument("--arm-only", action="store_true", help="Do not read or command gripper motor 6")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--i-understand-this-will-move-robot", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    validate_name(args.primitive_name)
    if not math.isfinite(args.record_seconds) or not math.isfinite(args.sample_hz) or args.record_seconds <= 0 or args.sample_hz <= 0 or args.sample_hz > 50:
        raise ValueError("Require positive record-seconds and sample-hz in (0, 50].")
    print(f"Leader {args.leader_port} -> Follower {args.follower_port}; "
          f"save final pose '{args.primitive_name}' to {args.output}")
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0
    # Fail before motor connect for a known name collision.
    if args.output.exists() and not args.overwrite:
        from _so101_common import load_catalog
        if args.primitive_name in load_catalog(args.output).get("presets", {}):
            raise FileExistsError("Preset name already exists; choose another name or --overwrite.")

    leader = follower = None
    try:
        leader = new_leader(args.leader_port, args.leader_id)
        follower = new_follower(args.follower_port, args.follower_id, skip_motor_check=args.skip_motor_check, arm_only=args.arm_only)
        connect_without_calibration(leader)
        connect_without_calibration(follower)
        before = required_positions(follower.get_observation(), arm_only=args.arm_only)
        start = time.monotonic()
        samples = 0
        while time.monotonic() - start < args.record_seconds:
            action = required_positions(leader.get_action(), arm_only=args.arm_only)
            # Explicit arm-only mode bypasses the 6-motor internal feedback read,
            # so impose a small per-joint increment ourselves on every sample.
            if args.arm_only:
                present = required_positions(follower.get_observation(), arm_only=True)
                action = bounded_positions(present, action, max_step=3.0)
            follower.send_action(to_action(action))
            samples += 1
            remaining = max(0, args.record_seconds - (time.monotonic() - start))
            time.sleep(min(1 / args.sample_hz, remaining))
        after = required_positions(follower.get_observation(), arm_only=args.arm_only)
    finally:
        safe_disconnect(follower)
        safe_disconnect(leader)

    entry = {
        "enabled": True,
        "source": "leader_teleop_follower_pose",
        "execution_mode": "absolute_pose",
        "record_mode": "leader_teleop_follower_pose",
        "absolute_pose_source": "follower",
        "target_state": after,
        "start_state": before,
        "end_state": after,
        "follower_start_state": before,
        "follower_end_state": after,
        "recorded_robot_id": args.follower_id,
        "joint_names": list(joints_for_mode(args.arm_only)),
        "arm_only": args.arm_only,
        "record_seconds": args.record_seconds,
        "sample_hz": args.sample_hz,
        "sample_count": samples,
        "recorded_at": now_iso(),
        "deltas": [],
        "human_note": "Final follower joint pose after leader teleoperation (not a full trajectory).",
    }
    save_preset(args.output, args.primitive_name, entry, overwrite=args.overwrite)
    print(json.dumps({"saved_to": str(args.output), "preset": args.primitive_name,
                      "target_state": after, "sent_samples": samples}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
