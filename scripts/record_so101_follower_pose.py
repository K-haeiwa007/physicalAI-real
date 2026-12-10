#!/usr/bin/env python3
"""Read and save the CURRENT Follower joint pose (no intentional motion commands)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _so101_common import (
    connect_without_calibration, joints_for_mode, new_follower, now_iso,
    required_positions, require_live_opt_in, safe_disconnect, save_preset, validate_name,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primitive-name", required=True)
    parser.add_argument("--follower-port", required=True)
    parser.add_argument("--follower-id", default="so101_follower")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--skip-motor-check", action="store_true")
    parser.add_argument("--arm-only", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--i-understand-this-will-move-robot", action="store_true")
    args = parser.parse_args(argv)
    validate_name(args.primitive_name)
    print(f"Read Follower {args.follower_port} and save '{args.primitive_name}' to {args.output}")
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0
    if args.output.exists() and not args.overwrite:
        from _so101_common import load_catalog
        if args.primitive_name in load_catalog(args.output).get("presets", {}):
            raise FileExistsError("Preset name already exists; choose another name or --overwrite.")
    follower = None
    try:
        follower = new_follower(args.follower_port, args.follower_id, skip_motor_check=args.skip_motor_check, arm_only=args.arm_only)
        connect_without_calibration(follower)
        pose = required_positions(follower.get_observation(), arm_only=args.arm_only)
    finally:
        safe_disconnect(follower)
    entry = {
        "enabled": True, "source": "follower_current_pose", "execution_mode": "absolute_pose",
        "record_mode": "follower_current_pose", "absolute_pose_source": "follower",
        "start_state": pose, "end_state": pose, "target_state": pose,
        "recorded_robot_id": args.follower_id,
        "joint_names": list(joints_for_mode(args.arm_only)), "arm_only": args.arm_only,
        "recorded_at": now_iso(), "sample_count": 1, "deltas": [],
        "human_note": "Follower present position (connect/configure may energize motors).",
    }
    save_preset(args.output, args.primitive_name, entry, overwrite=args.overwrite)
    print(json.dumps({"saved_to": str(args.output), "preset": args.primitive_name,
                      "target_state": pose}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
